"""Inspect a fresh pair without editing recovered historical evidence."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "validation-repo/scripts"))
from compare import checks, losses, read_report
from replay_interop import status_digest

def main():
    output = ROOT / "pair-1"
    record = json.loads((output / "validation.json").read_text())
    tests = json.loads((ROOT / "expected-tests.json").read_text())
    expected_urls = (ROOT / "expected-urls.txt").read_text().splitlines()
    assert (output / "urls.txt").read_bytes() == (ROOT / "expected-urls.txt").read_bytes()
    assert record["patch_sha256"] == "fcd354c9c4d355bf9d00491d012cf093a52376cc8afd9ed69b7e2a2ce14200f1"
    assert record["test_source_sha256"] == tests["fixture_sha256"]
    assert record["baseline_tree_with_tests"] == "fbe0e9be84deb4301bebf69c98d1a927353c47d7"
    assert record["candidate_tree"] == "4804b27416a867c544d0bab35a6cbc9d80fe770e"
    reports = {}
    stats = {}
    for side in ["before", "after"]:
        rows = record["integration"][side]
        assert set(rows) == set(tests["test_names"])
        report = read_report(output / (side + "-wpt.json"),
                             "f2062883f201ee434245fd75564cfbe7f25a4a79",
                             "c154e12b61df783fb65da501f1b414c4a35db3bb")
        assert set(report) == set(expected_urls) and len(report) == 727
        reports[side] = report
        stats[side] = {
            "integration": dict(Counter(rows.values())),
            "pages": dict(Counter(row[0] for row in report.values())),
            "named_assertions": dict(Counter(status for row in report.values() for _, status in row[1])),
            "checks_including_reftest_pages": dict(Counter(status for row in report.values() for status in checks(row))),
            "digest": status_digest(report),
        }
    changes = {url: [reports["before"][url], reports["after"][url]]
               for url in expected_urls if reports["before"][url] != reports["after"][url]}
    regressions = [issue for url in expected_urls
                   for issue in losses("counter-bytes", url, reports["before"][url], reports["after"][url])]
    before_log = (output / "before-integration.log").read_text()
    failure_sections = re.findall(r"---- (counter_bytes::\S+) stdout ----\n(.*?)(?=\n---- |\n\nfailures:)", before_log, re.S)
    failures = dict(failure_sections)
    assert set(failures) == {name for name, status in record["integration"]["before"].items() if status == "FAILED"}
    (output / "baseline-failure-sections.json").write_text(json.dumps(failures, indent=2) + "\n")
    summary = {
        "status": "fresh internal pair parsed; individual failure review still required",
        "patch_sha256": record["patch_sha256"],
        "fixture_sha256": record["test_source_sha256"],
        "stats": stats, "wpt_changes": changes, "wpt_regressions": regressions,
        "baseline_failure_names": list(failures),
        "historical_evidence": "Preserved separately; no raw historical outcome imported",
        "dependency_inventory": "New independently verified complete recovered inventory",
    }
    (output / "parsed-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    assert set(record["integration"]["after"].values()) == {"ok"}
    assert not regressions

if __name__ == "__main__":
    main()
