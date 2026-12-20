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
        upstream = {}
        for suite, total, expected in [("tables", 732, [347, 367, 439]),
                                       ("related", 1768, [954, 983, 1094])]:
            runs = load_suite(SAVED, suite, PINS)
            upstream.update(runs[0])
            self.assertEqual(len(runs[0]), total)
            if suite == "related":
                self.assertEqual(set(runs[0]), set((DATA / "related.txt").read_text().splitlines()))
            self.assertEqual([sum(r[0] == "PASS" for r in run.values()) for run in runs], expected)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(compare(suite, runs, runs), [])
            changed.update(p for p in runs[0] if not runs[0][p] == runs[1][p] == runs[2][p])
        controls = (DATA / "controls.txt").read_text().splitlines()
        self.assertEqual(len(controls), 67)
        self.assertEqual(len(set(controls)), len(controls))
        self.assertTrue(changed.isdisjoint(controls))
        self.assertEqual(sum(upstream[p][0] == "PASS" for p in controls), 65)
        self.assertEqual(set(affected()), changed.union(controls))
        self.assertEqual(len(affected()), 310)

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

    def test_new_wins_cannot_replace_saved_wins_or_move_them_to_a_later_patch(self):
        fail, passed = ("FAIL", []), ("PASS", [])
        base = dict.fromkeys(["first", "second", "extra", "last"], fail)
        columns = dict(base, first=passed)
        saved = [base, columns, dict(columns, second=passed)]
        runs = [base, dict(base, extra=passed), dict(columns, extra=passed, last=passed)]
        with contextlib.redirect_stdout(io.StringIO()):
            errors = compare("affected", runs, saved)
        self.assertEqual(errors, ["columns: missing saved gain for first",
                                  "borders: missing saved gain for second"])

    def test_saved_subtest_gains_are_checked_by_occurrence(self):
        base = {"test": ("FAIL", [("a", "FAIL"), ("a", "FAIL")])}
        saved = {"test": ("FAIL", [("a", "FAIL"), ("a", "PASS")])}
        other = {"test": ("FAIL", [("a", "PASS"), ("a", "FAIL")])}
        with contextlib.redirect_stdout(io.StringIO()):
            errors = compare("related", [base, other, other], [base, saved, saved])
        self.assertEqual(errors, ["columns: missing saved gain for test [a #2]"])

    def test_upstream_coverage_is_reported_and_missing_tests_need_review(self):
        base = {"fixed": ("FAIL", []), "gone": ("FAIL", [])}
        saved = dict.fromkeys(base, ("PASS", []))
        runs = [{"fixed": ("PASS", [])}] * 3
        with contextlib.redirect_stdout(io.StringIO()) as output:
            errors = compare("related", runs, [base, saved, saved])
        self.assertIn("Already passing upstream: fixed", output.getvalue())
        self.assertEqual(errors, ["columns: missing saved gain for gone"])

    def test_redundant_patches_are_flagged(self):
        fixed = {"test": ("PASS", [])}
        with contextlib.redirect_stdout(io.StringIO()):
            errors = compare("tables", [fixed] * 3, [fixed] * 3)
        self.assertEqual(len(errors), 2)
