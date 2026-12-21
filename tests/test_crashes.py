import csv
from itertools import groupby
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from compare import SAVED, outcomes, passing, read_report
from replay_crashes import RESULTS
from replay_interop import PATCHES, status_digest
from setup import PINS


class CrashTests(unittest.TestCase):
    def test_crash_fixes_preserve_passing_urls_and_subtests(self):
        baseline = read_report(SAVED / "full/0020.json.gz", PINS["blitz"], PINS["wpt"])
        paths = (RESULTS / "paths.txt").read_text().splitlines()
        self.assertEqual(paths, sorted(set(paths)))
        self.assertEqual(len(paths), 127)
        report = {p: baseline[p] for p in paths}
        with (RESULTS / "stages.csv").open() as stream:
            stages = list(csv.DictReader(stream))
        with (RESULTS / "changes.csv").open() as stream:
            changes = list(csv.DictReader(stream))

        self.assertEqual(status_digest(report), stages[0]["digest"])
        self.assertEqual({r["stage"] for r in changes}, {s["stage"] for s in stages[1:]})
        for stage in stages[1:]:
            self.assertTrue((PATCHES / "crashes" / stage["patch"]).is_file())
            previous = passing(report)
            rows = [r for r in changes if r["stage"] == stage["stage"]]
            if stage["stage"] == "window":
                prefix = "html/browsers/the-windowproxy-exotic-object/"
                self.assertEqual({r["test"] for r in rows}, {
                    prefix + "windowproxy-prevent-extensions.html",
                    prefix + "windowproxy-prototype-setting-same-origin.html",
                })
                self.assertEqual(report[prefix + "windowproxy-prevent-extensions.html"], ("CRASH", []))
            elif stage["stage"] != "lazy":
                self.assertEqual(len({r["test"] for r in rows}), 1)
                self.assertEqual(report[rows[0]["test"]], ("CRASH", []))
            for path, group in groupby(rows, key=lambda r: r["test"]):
                # Keep unchanged subtests in their original order, including repeated names.
                updated = dict(outcomes(path, report[path]))
                for row in group:
                    key = (path, row["subtest"], int(row["instance"]))
                    self.assertEqual(updated.get(key, ""), row["before"])
                    self.assertNotEqual(row["before"], row["after"])
                    self.assertIn(row["after"], ("PASS", "FAIL"))
                    updated[key] = row["after"]
                subs = [(name, status) for (_, name, i), status in updated.items() if i]
                report[path] = (updated[path, "", 0], subs)
                self.assertEqual(list(outcomes(path, report[path])), list(updated.items()))
            self.assertFalse(previous - passing(report))
            self.assertEqual(status_digest(report), stage["digest"])

        self.assertFalse([p for p, (status, _) in report.items() if status == "CRASH"])
        self.assertEqual(sum(status == "PASS" for status, _ in report.values()), 24)
        self.assertEqual(report["js/behaviours/SetPrototypeOf-window.html"][0], "PASS")
        image = "html/semantics/embedded-content/the-img-element/remove-element-and-scroll.html"
        self.assertEqual(report[image][0], "PASS")
