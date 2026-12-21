import csv
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from compare import SAVED, affected_reference, outcomes, read_report
from replay_coverage import RESULTS, regressions
from replay_interop import PATCHES, status_digest
from setup import PINS, ROOT, WPT_STAGES, affected


def rows(name):
    with (RESULTS / name).open() as stream:
        return list(csv.DictReader(stream))


def statuses(report, paths):
    return {key: result for path in paths for key, result in outcomes(path, report[path])}


class CoverageTests(unittest.TestCase):
    def test_five_regressions(self):
        lost = set(regressions())
        self.assertEqual(len(lost), 5)
        self.assertTrue(lost.issubset((ROOT / "blitz/controls.txt").read_text().splitlines()))
        expected = {path: ("PASS", []) for path in lost}
        for name in WPT_STAGES:
            saved = read_report(RESULTS / "default" / (name + ".json"), PINS["blitz"], PINS["wpt"])
            self.assertEqual(saved, expected)
        for run in affected_reference():
            self.assertEqual({p: run[p] for p in lost}, expected)

        fixes = rows("fixes.csv")
        self.assertEqual(fixes[-1]["digest"], status_digest(expected))
        for fix in fixes:
            self.assertTrue((PATCHES / fix["patch"]).is_file())
            if fix["stylo_patch"]:
                self.assertTrue((ROOT / "stylo/patches" / fix["stylo_patch"]).is_file())
        trials = rows("repeats.csv")
        stages = {"0020", "ordinal", fixes[-1]["stage"]}
        self.assertEqual(len(trials), len(stages) * len(lost))
        self.assertEqual({(t["test"], t["stage"]) for t in trials},
                         {(path, stage) for path in lost for stage in stages})
        for trial in trials:
            failed = trial["stage"] == "ordinal"
            self.assertEqual(int(trial["runs"]), 10)
            self.assertEqual(int(trial["fail"]), 10 if failed else 0)
            self.assertEqual(int(trial["pass"]), 0 if failed else 10)
            self.assertEqual(trial["test_png_sha256"] == trial["reference_png_sha256"], not failed)

    def test_replay_and_full_report(self):
        meta = json.loads((RESULTS / "run.json").read_text())
        for pin in ("blitz", "wpt"):
            self.assertEqual(meta[pin], PINS[pin])
        before = read_report(SAVED / "full/0020.json.gz", meta["blitz"], meta["wpt"])
        after = read_report(RESULTS / "full.json.gz", meta["blitz"], meta["wpt"])
        self.assertEqual(before.keys(), after.keys())
        self.assertEqual(status_digest(after), meta["digest"])

        paths = (RESULTS / "paths.txt").read_text().splitlines()
        self.assertEqual(paths, sorted(set(paths)))
        # The survey predates the extra table stages. Its original controls
        # and gains must remain covered in both the survey and the live run.
        baseline = set((RESULTS / "default/paths.txt").read_text().splitlines())
        self.assertEqual(len(baseline), 325)
        self.assertTrue(baseline.issubset(affected()))
        self.assertTrue(baseline.issubset(set(paths) | set(regressions())))
        survey = rows("survey.csv")
        self.assertEqual(len({item["test"] for item in survey}), 674)
        controls = {item["test"] for item in survey if item["role"] == "control"}
        self.assertEqual(len(controls), 10)
        self.assertTrue(controls.issubset(affected()))
        images = {row["test"]: row for row in rows("images.csv")}
        for path in controls:
            self.assertEqual(images[path]["matches_current_reference"], "1", path)
        squares = images["css/CSS2/generated-content/content-counter-004.xht"]
        self.assertEqual((squares["test_changed"], squares["reference_changed"]), ("1", "1"))
        for item in survey:
            path = item["test"]
            self.assertIn(path, paths)
            self.assertEqual(before[path][0], item["before"], path)
            self.assertEqual(after[path][0], item["after"], path)
            self.assertEqual(after[path][0], "PASS", path)

        def apply(status, delta):
            key = delta["test"], delta["subtest"], int(delta["instance"])
            self.assertEqual(status.get(key, ""), delta["before"], key)
            self.assertNotEqual(delta["before"], delta["after"])
            if delta["after"]:
                status[key] = delta["after"]
            else:
                del status[key]

        focused = statuses(before, paths)
        changes = rows("replay.csv")
        for stage in rows("stages.csv"):
            name = stage["stage"]
            self.assertEqual(meta["trees"][name], stage["tree"])
            for key, directory in [("patch", PATCHES), ("stylo_patch", ROOT / "stylo/patches")]:
                if stage[key]:
                    self.assertTrue((directory / stage[key]).is_file())
            delta = [item for item in changes if item["stage"] == name]
            for item in delta:
                apply(focused, item)
            url_changes = [item for item in delta if item["instance"] == "0"]
            for field, side in [("gained", "after"), ("lost", "before")]:
                self.assertEqual(int(stage[field]), sum(d[side] == "PASS" for d in url_changes))
            self.assertEqual(int(stage["passed"]), sum(focused[p, "", 0] == "PASS" for p in paths))
        self.assertEqual(focused, statuses(after, paths))

        changed = {p for p in after if before[p] != after[p]}
        actual = statuses(before, changed)
        for item in rows("changes.csv"):
            apply(actual, item)
        self.assertEqual(actual, statuses(after, changed))
