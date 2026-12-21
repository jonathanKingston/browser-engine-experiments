import csv
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from compare import SAVED, outcomes, read_report
from replay_crashes import RESULTS
from replay_interop import PATCHES, status_digest
from setup import PINS


class CrashTests(unittest.TestCase):
    def test_each_patch_only_changes_its_crashing_url(self):
        baseline = read_report(SAVED / "full/0020.json.gz", PINS["blitz"], PINS["wpt"])
        paths = (RESULTS / "paths.txt").read_text().splitlines()
        self.assertEqual(paths, sorted(set(paths)))
        self.assertEqual(len(paths), 126)
        report = {p: baseline[p] for p in paths}
        with (RESULTS / "stages.csv").open() as stream:
            stages = list(csv.DictReader(stream))
        with (RESULTS / "changes.csv").open() as stream:
            changes = list(csv.DictReader(stream))

        self.assertEqual(status_digest(report), stages[0]["digest"])
        self.assertEqual({r["stage"] for r in changes}, {s["stage"] for s in stages[1:]})
        for stage in stages[1:]:
            self.assertTrue((PATCHES / "crashes" / stage["patch"]).is_file())
            rows = [r for r in changes if r["stage"] == stage["stage"]]
            url, *subtests = rows
            path = url["test"]
            self.assertEqual(report[path], ("CRASH", []))
            self.assertEqual(url["before"], "CRASH")
            self.assertIn(url["after"], ("PASS", "FAIL"))
            report[path] = (url["after"], [(r["subtest"], r["after"]) for r in subtests])
            self.assertEqual(list(outcomes(path, report[path])), [
                ((r["test"], r["subtest"], int(r["instance"])), r["after"]) for r in rows
            ])
            self.assertEqual(status_digest(report), stage["digest"])
