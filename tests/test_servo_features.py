from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_features import GROUPS, count, print_reftests
from servo_score import reference


class FeatureTests(unittest.TestCase):
    browsers = {"chrome": {"a/1", "a/2"}, "firefox": {"a/1"}, "safari": set(), "ladybird": {"b/1"}}

    def test_counts_the_pages_under_each_prefix(self):
        rows = count({"A": ("a/",), "Both": ("a/2", "b/")}, {"a/1": "PASS", "a/2": "OK", "b/1": "PASS"}, self.browsers)
        self.assertEqual(rows, [
            {"name": "A", "urls": 2, "servo": 1, "chrome": 2, "firefox": 1, "safari": 0, "ladybird": 0},
            {"name": "Both", "urls": 2, "servo": 1, "chrome": 1, "firefox": 0, "safari": 0, "ladybird": 1}])

    def test_a_group_needs_a_test(self):
        with self.assertRaisesRegex(ValueError, "No tests for A"):
            count({"A": ("missing/",)}, {"a/1": "PASS"}, self.browsers)

    def test_every_group_has_pinned_tests(self):
        inventory, browsers = reference()
        self.assertEqual([row["name"] for row in count(GROUPS, inventory, browsers)], list(GROUPS))

    def test_print_reftests_are_the_extra_rows_besides_aamtests(self):
        rows = {"shared": "PASS", "x/aamtests/a.py": "PASS", "a-print.html": "PASS", "print/b.html": "FAIL"}
        reports = {"chrome": rows, "firefox": {**rows, "print/b.html": "PASS"}}
        self.assertEqual(print_reftests(reports, {"shared": "PASS"}.keys()),
                         {"urls": 2, "chrome": 1, "firefox": 2, "all": 1})
        with self.assertRaisesRegex(ValueError, "Not a print test: other"):
            print_reftests({"chrome": {"other": "PASS"}}, set())
        with self.assertRaisesRegex(ValueError, "different print tests"):
            print_reftests({"chrome": rows, "firefox": {"a-print.html": "PASS"}}, {"shared"})


if __name__ == "__main__":
    unittest.main()
