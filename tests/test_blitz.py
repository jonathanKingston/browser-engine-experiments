import contextlib
import io
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from compare import KNOWN, SAVED, compare, load_suite, losses
from setup import DATA, PINS, affected


class BlitzTests(unittest.TestCase):
    def test_saved_results_and_focused_selection(self):
        changed = set()
        for suite, total, expected in [("tables", 732, [347, 367, 439]),
                                       ("related", 1768, [954, 983, 1094])]:
            runs = load_suite(SAVED, suite, PINS)
            self.assertEqual(len(runs[0]), total)
            if suite == "related":
                self.assertEqual(set(runs[0]), set((DATA / "related.txt").read_text().splitlines()))
            self.assertEqual([sum(r[0] == "PASS" for r in run.values()) for run in runs], expected)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(compare(suite, runs, runs), [])
            changed.update(p for p in runs[0] if not runs[0][p] == runs[1][p] == runs[2][p])
        controls = (DATA / "controls.txt").read_text().splitlines()
        self.assertEqual(set(affected()), changed.union(controls))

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
            errors = compare("tables", [fixed] * 3, [fixed] * 3)
        self.assertEqual(len(errors), 2)
