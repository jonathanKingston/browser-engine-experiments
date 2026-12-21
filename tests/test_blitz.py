import contextlib
import csv
import io
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from compare import KNOWN, SAVED, STAGES, checks, compare, load_suite, losses
from setup import DATA, PINS, affected


class BlitzTests(unittest.TestCase):
    def test_saved_results_and_focused_selection(self):
        changed = set()
        for suite, total, expected, passed_checks in [
            ("tables", 732,
             [347, 367, 439, 465, 610, 618, 622, 630, 636, 639, 641],
             [883, 1024, 1097, 1205, 1371, 1417, 1421, 1429, 1435, 1438, 1440]),
            ("related", 1768,
             [954, 983, 1094, 1110, 1199, 1200, 1200, 1229, 1229, 1229, 1229],
             [1577, 1605, 1718, 1738, 1865, 1866, 1866, 1895, 1895, 1895, 1895]),
        ]:
            runs = load_suite(SAVED, suite, PINS)
            self.assertEqual(len(runs[0]), total)
            if suite == "related":
                self.assertEqual(set(runs[0]), set((DATA / "related.txt").read_text().splitlines()))
            self.assertEqual([sum(r[0] == "PASS" for r in run.values()) for run in runs], expected)
            self.assertEqual([sum(checks(r).count("PASS") for r in run.values()) for run in runs],
                             passed_checks)
            with contextlib.redirect_stdout(io.StringIO()):
                issues = compare(suite, runs, runs)
            # The live comparison must keep reporting the three related regressions.
            multicol = "anonymous: css/css-multicol/table/balance-table-with-fractional-height-row.html"
            self.assertEqual(issues, [] if suite == "tables" else [
                "anonymous: css/css-break/table/break-before-second-row.html PASS -> FAIL",
                multicol + " PASS -> FAIL",
                multicol + " [If we have room for the line, we have room for all we need #1] PASS -> FAIL",
                "anonymous: css/css-text/wrap-inside/wrap-inside-avoid-inline-table-child.html PASS -> FAIL",
            ])
            changed.update(p for p in runs[0] if any(run[p] != runs[0][p] for run in runs[1:]))
        controls = (DATA / "controls.txt").read_text().splitlines()
        self.assertEqual(set(affected()), changed.union(controls))

    def test_anonymous_table_controls(self):
        runs = load_suite(SAVED, "tables", PINS)
        before, after = runs[STAGES.index("rows")], runs[STAGES.index("anonymous")]
        cases = [p for p in before if p.startswith("css/CSS2/tables/table-anonymous-objects-")]
        self.assertEqual(len(cases), 162)
        self.assertEqual(sum(before[p][0] == "PASS" for p in cases), 43)
        self.assertTrue(all(after[p][0] == "PASS" for p in cases))
        with (SAVED / "anonymous-images.csv").open() as stream:
            images = list(csv.DictReader(stream))
        self.assertEqual(len({r["Path"] for r in images}), 545)
        for r in images:
            self.assertEqual(before[r["Path"]][0], r["Rows"])
            self.assertEqual(after[r["Path"]][0], r["Full patch"])
            self.assertEqual(r["Width fix only"], r["Rows"])
        wins = [r for r in images if r["Rows"] == "FAIL" and r["Full patch"] == "PASS"]
        self.assertEqual(len(wins), 143)
        self.assertTrue(all(r["Bit-identical after"] == "True" for r in wins))
        self.assertEqual(sum(r["Without width fix"] == "PASS" for r in wins), 53)
        self.assertEqual(sum(r["Reference PNG changed"] == "True" for r in wins), 90)

    def test_track_and_cell_changes(self):
        with (SAVED / "track-images.csv").open() as stream:
            images = list(csv.DictReader(stream))
        self.assertEqual(len(images), 57)
        for suite, count in [("tables", 27), ("related", 30)]:
            runs = load_suite(SAVED, suite, PINS)
            before, after = runs[STAGES.index("anonymous")], runs[STAGES.index("rowspan")]
            wins = set()
            for path, row in before.items():
                self.assertEqual(list(losses("rowspan", path, row, after[path])), [])
                if row == ("FAIL", []) and after[path] == ("PASS", []):
                    wins.add(path)
            self.assertEqual(len(wins), count)
            self.assertEqual({r["Path"] for r in images if r["Suite"] == suite}, wins)
        for r in images:
            self.assertNotEqual(r["Test before"], r["Test after"])
            self.assertEqual(r["Test after"], r["Reference after"])
            self.assertEqual(r["Reference before"], r["Reference after"])

    def test_subtest_loss_in_failing_file_with_duplicate_names(self):
        before = ("FAIL", [("a", "FAIL"), ("a", "PASS")])
        after = ("FAIL", [("a", "PASS"), ("a", "FAIL")])
        issues = list(losses("columns", "test", before, after))
        self.assertEqual(issues, ["test [a #2] PASS -> FAIL"])

    def test_known_loss_is_specific_to_one_patch_and_one_assertion(self):
        _, path, name, _ = KNOWN
        left = ("FAIL", [(name, "PASS")])
        right = ("FAIL", [(name, "FAIL")])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(list(losses("columns", path, left, right)))
        self.assertTrue(list(losses("borders", path, left, right)))
        self.assertTrue(list(losses("columns", path, left, ("TIMEOUT", right[1]))))

    def test_missing_coverage_and_timeouts(self):
        with self.assertRaises(ValueError):
            list(losses("columns", "test", ("FAIL", [("a", "FAIL")]), ("FAIL", [])))
        with self.assertRaises(ValueError):
            compare("tables", [{"a": ("FAIL", [])}, {}, {}], [])
        self.assertTrue(list(losses("columns", "test", ("FAIL", []), ("TIMEOUT", []))))

    def test_redundant_patches_are_flagged(self):
        fixed = {"test": ("PASS", [])}
        with contextlib.redirect_stdout(io.StringIO()):
            errors = compare("tables", [fixed] * len(STAGES), [fixed] * len(STAGES))
        self.assertEqual(len(errors), len(STAGES) - 1)
