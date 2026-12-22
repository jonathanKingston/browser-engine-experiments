"""Run the existing Acid3 pair and retain its exact raw WPT screenshot bytes."""
import argparse
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from urllib.parse import urlsplit

from capture_wpt import capture_arguments

VISUAL = "/acid/acid3/test.html"
REFERENCE = "/acid/acid3/reference.sub.html"


def screenshots(raw):
    endings = [json.loads(line) for line in raw.splitlines() if line.strip()]
    endings = [row for row in endings if row.get("action") == "test_end"
               and row.get("test") == VISUAL]
    if len(endings) != 1:
        raise ValueError("Expected one completed visual reftest in the raw log")
    captures = endings[0]["extra"]["reftest_screenshots"]
    if len(captures) != 3 or captures[1] != "==":
        raise ValueError("Expected one exact visual/reference comparison")
    output = {}
    for capture in (captures[0], captures[2]):
        url = urlsplit(capture["url"]).path
        png = base64.b64decode(capture["screenshot"], validate=True)
        if not png.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("Screenshot is not a PNG")
        if hashlib.sha1(png).hexdigest() != capture["hash"]:
            raise ValueError("Raw screenshot SHA-1 disagrees with its recorded hash")
        if url in output:
            raise ValueError("Duplicate screenshot URL")
        output[url] = png
    if set(output) != {VISUAL, REFERENCE}:
        raise ValueError("Unexpected screenshot URLs")
    return output


def load_visual(path):
    spec = importlib.util.spec_from_file_location("acid3_visual", path / "acid3_visual.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def resources(engine):
    root = engine / "resources"
    files = {path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
             for path in sorted(root.rglob("*")) if path.is_file()}
    if not files or "wpt-prefs.json" not in files:
        raise ValueError("Missing Servo runtime resources or WPT preferences")
    return files


def run(args):
    tracker = args.tracker.resolve()
    sys.path.insert(0, str(tracker / "scripts"))
    import servo_acid3 as acid
    from servo_score import source_pins
    if args.stage not in source_pins():
        raise ValueError("Stage is absent from this tracker")
    visual = load_visual(args.visual_kit.resolve())
    evidence = args.evidence.resolve()
    helper = Path(__file__).resolve().parent
    runtime_resources = resources(args.out.resolve() / "servo")
    original_check = acid.check_sources

    def checked_sources(out, stage, wpt):
        original_check(out, stage, wpt)
        if resources(out / "servo") != runtime_resources:
            raise ValueError("Servo runtime resources changed during the pair")

    score_failure = None
    # The original runner resolves its driver through ROOT. A disposable bridge
    # changes only that driver entry, leaving tracker and WPT files untouched.
    with tempfile.TemporaryDirectory(prefix="acid3-capture-") as directory:
        bridge = Path(directory)
        (bridge / "scripts").mkdir()
        (bridge / "scripts/servo_wpt.py").write_text(
            "import sys\n"
            f"sys.path.insert(0, {str(helper)!r})\n"
            "from capture_wpt import main\n"
            f"if __name__ == '__main__':\n    raise SystemExit(main({str(tracker)!r}))\n")
        original_root = acid.ROOT
        acid.ROOT = bridge
        acid.check_sources = checked_sources
        try:
            acid.run(args.out.resolve(), args.stage, args.wpt.resolve(), evidence)
        except SystemExit as exc:
            if exc.code != "Numbered tests did not all pass twice":
                raise
            score_failure = str(exc)
        finally:
            acid.ROOT = original_root
            acid.check_sources = original_check
    summary = visual.check_pair(evidence)
    capture = {"binary_sha256": summary["binary_sha256"], "runs": {},
               "driver_sha256": acid.sha256(tracker / "scripts/servo_wpt.py"),
               "acid3_runner_sha256": acid.sha256(tracker / "scripts/servo_acid3.py"),
               "resources_sha256": runtime_resources,
               "extra_wpt_options": capture_arguments("<run>.raw.jsonl")}
    for label in ("first", "second"):
        raw = evidence / (label + ".raw.jsonl")
        pngs = screenshots(raw.read_bytes())
        actual = evidence / (label + "-test.png")
        reference = evidence / (label + "-reference.png")
        for url, target in ((VISUAL, actual), (REFERENCE, reference)):
            with target.open("xb") as output:
                output.write(pngs[url])
        checked = visual.verify(evidence, actual, reference,
                                binary_sha256=summary["binary_sha256"], run=label,
                                pins=tracker / "servo/pins.json")
        capture["runs"][label] = {"raw_sha256": acid.sha256(raw), **checked}
    (evidence / "capture.json").write_text(json.dumps(capture, indent=2) + "\n")
    print(json.dumps({"numbered_confirmed": summary["numbered_confirmed"],
                      "visual": {label: row["comparison"] for label, row in capture["runs"].items()}},
                     indent=2))
    if score_failure and not args.baseline:
        raise SystemExit(score_failure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("tracker", "out", "wpt", "evidence", "visual-kit"):
        parser.add_argument("--" + option, type=Path, required=True)
    parser.add_argument("--stage", required=True)
    parser.add_argument("--baseline", action="store_true",
                        help="Record a complete baseline even when numbered failures remain")
    args = parser.parse_args()
    try:
        run(args)
    except (KeyError, TypeError, ValueError, OSError) as exc:
        parser.exit(1, f"Unverified Acid3 capture. {exc}\n")


if __name__ == "__main__":
    main()
