import csv
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from parity import RESULTS, area, changes, counts, ladybird_pass, same_urls


class ParityTests(unittest.TestCase):
    def test_harness_completion_is_not_a_pass(self):
        self.assertTrue(ladybird_pass({"status": "PASS"}))
        for status, subs, expected in [
            ("OK", [], False), ("OK", ["PASS", "PASS"], True), ("OK", ["PASS", "FAIL"], False),
            ("TIMEOUT", ["PASS"], False), ("PASS", ["NOTRUN"], False), ("SKIP", [], False),
        ]:
            with self.subTest(status=status, subs=subs):
                row = {"status": status, "subtests": [{"status": s} for s in subs]}
                self.assertEqual(ladybird_pass(row), expected)

    def test_repeated_and_missing_assertions(self):
        before = {"page": ("FAIL", [("x", "PASS"), ("x", "PASS"), ("", "FAIL")])}
        after = {"page": ("FAIL", [("x", "PASS"), ("", "PASS")])}
        self.assertEqual(list(changes(before, after)), [
            ("page", "", 1, "FAIL", "PASS"), ("page", "x", 2, "PASS", "")])

    def test_variants_are_distinct(self):
        with self.assertRaises(ValueError):
            same_urls({"a?x": 1}, {"a?y": 1})
        self.assertEqual(area("a/b/c/d.html?f=/z"), "a/b")
        self.assertEqual(counts({"a?x", "a?y"}, {"a?x"}, {"a?y"}),
                         (2, 1, "50.00%", 1, "50.00%", 0, 1, 1))

    def test_every_reported_url_counted_once(self):
        with (RESULTS / "areas.csv").open() as stream:
            areas = list(csv.DictReader(stream))
        self.assertEqual(len({row["area"] for row in areas}), 789)
        self.assertEqual(sum(int(row["urls"]) for row in areas), 68026)
        self.assertEqual(sum(int(row["ladybird"]) for row in areas), 48099)
        for row in areas:
            self.assertEqual(int(row["blitz"]) - int(row["ladybird"]), int(row["gap"]))
            self.assertEqual(int(row["blitz_only"]) - int(row["ladybird_only"]), int(row["gap"]))
