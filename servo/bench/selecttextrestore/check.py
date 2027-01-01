"""Run frozen select restoration fixtures against an existing recorded binary."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
from servo_browser import Browser


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-record", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--minimal-only", action="store_true")
    args = parser.parse_args()
    record = json.loads(args.build_record.read_text())
    assert record["exit_code"] == 0 and record["source_postcheck"] == "pass"
    binary = Path(record["binary"])
    binary_hash = sha256(binary)
    assert binary_hash == record["binary_sha256"], "Binary differs from successful build record"
    fixtures = Path(__file__).with_name("fixtures")
    files = sorted(fixtures.iterdir()) + [Path(__file__)]
    result = {
        "build_record": str(args.build_record.resolve()),
        "build_record_sha256": sha256(args.build_record),
        "binary": str(binary), "binary_sha256": binary_hash,
        "source_trees": record.get("source_trees", record.get("materialized_source_trees")),
        "fixture_sha256": {path.name: sha256(path) for path in files},
        "minimal_only": args.minimal_only,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with Browser(binary, log=args.output.with_suffix(".log")) as browser:
        html = (fixtures / "dropdown.html").read_text()
        browser.call("POST", "/url", {"url": "data:text/html;charset=utf-8," + quote(html)})
        result["minimal"] = browser.run("""
          const wrapper = document.getElementById('wrapper');
          const select = document.getElementById('select');
          return {expected: 'A\\nB', wrapper: wrapper.innerText, select: select.innerText,
                  pass: wrapper.innerText === 'A\\nB' && select.innerText === 'A\\nB'};
        """)
        if not args.minimal_only:
            for filename, function in [("selecttext.js", "runSelectTextChecks"),
                                       ("tabletext.js", "runTableTextChecks")]:
                browser.call("POST", "/url", {"url": "about:blank"})
                result[filename] = browser.run((fixtures / filename).read_text() +
                                               f"\nreturn {function}();", timeout=90)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"minimal": result["minimal"], **{
        name: {key: result[name][key] for key in ("passed", "total")}
        for name in ("selecttext.js", "tabletext.js") if name in result}}, indent=2))
    return 0 if result["minimal"]["pass"] and all(
        result[name]["passed"] == result[name]["total"]
        for name in ("selecttext.js", "tabletext.js") if name in result) else 1


if __name__ == "__main__":
    raise SystemExit(main())
