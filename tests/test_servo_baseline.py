from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_baseline import calibration, combine, count, failing, level, load, shared_pages, supporters
from servo_score import reference


def feature(low=None, high=None, support=None, keys=()):
    status = {"baseline": "high" if high else "low" if low else False, "support": support or {}}
    status.update({name: date for name, date in (("baseline_low_date", low), ("baseline_high_date", high)) if date})
    return {"kind": "feature", "status": status, "compat_features": list(keys)}


def row(level, tests, supported=("chrome", "firefox", "safari"), mapped=None, javascript=False):
    return {"level": level, "supported": list(supported), "tests": tests, "javascript": javascript,
            "mapped": len(tests) if mapped is None else mapped}


class BaselineTests(unittest.TestCase):
    rows = {"all": row("high", ["a", "b"]), "half": row("high", ["c", "d"]), "none": row("high", ["e"]),
            "manual": row("high", [], mapped=3), "language": row("high", [], javascript=True),
            "new": row("low", ["a", "c", "d"]), "limited": row(None, ["f"], supported=("chrome",))}
    passed = {"servo": {"a", "b", "c"}, "chrome": {"a", "b", "c", "e", "f"}, "firefox": {"a", "c", "e"},
              "safari": {"a", "c", "d", "e"}}

    def test_the_level_follows_the_date(self):
        old = feature("≤2020-03-24", "≤2022-09-24")
        self.assertEqual([level(old, date) for date in ("2020-03-23", "2020-03-24", "2022-09-24")],
                         [None, "low", "high"])
        self.assertIsNone(level(feature("2026-12-14"), "2026-12-13"))
        self.assertIsNone(level(feature(), "2026-12-13"))

    def test_support_needs_the_version_of_the_saved_run(self):
        self.assertEqual(supporters(feature(support={"chrome": "≤37", "firefox": "9999", "safari": "15.4"})),
                         ["chrome", "safari"])

    def test_pages_follow_a_renamed_feature_and_stay_in_the_inventory(self):
        features = {"old": {"kind": "moved", "redirect_target": "new"}, "new": feature("2025-01-01"),
                    "script": feature("2025-01-01", keys=["javascript.builtins.Map"]), "limited": feature()}
        rows, unknown = combine({"old": {"a", "x-manual"}, "new": {"b"}, "gone": {"c"}, "limited": {"x-manual"}},
                                features, {"a", "b", "c"}, "2026-12-13")
        self.assertEqual(unknown, ["gone"])
        self.assertEqual(list(rows), ["new", "script"])
        self.assertEqual((rows["new"]["tests"], rows["new"]["mapped"]), (["a", "b"], 3))
        self.assertTrue(rows["script"]["javascript"])

    def test_features_without_a_result_are_counted_apart(self):
        counted = count(self.rows, self.passed)
        self.assertEqual(counted["high"], {
            "features": 5, "countable": 3, "unmapped": 1, "not_run": 1, "javascript": 1,
            "pass": {"servo": 2, "chrome": 3, "firefox": 3, "safari": 3}})
        self.assertEqual(counted["low"]["pass"], {"servo": 1, "chrome": 1, "firefox": 1, "safari": 1})
        self.assertEqual(count(self.rows, self.passed, 100)["high"]["pass"],
                         {"servo": 1, "chrome": 2, "firefox": 1, "safari": 2})

    def test_the_shared_rule_asks_only_for_pages_that_all_three_pass(self):
        self.assertEqual(shared_pages(self.rows, self.passed)["high"],
                         {"countable": 3, "pass": {"servo": 2, "chrome": 3, "firefox": 3, "safari": 3}})

    def test_calibration_splits_features_by_support(self):
        self.assertEqual(calibration(self.rows, self.passed, 50), [1.0, 0.0])

    def test_failing_features_show_every_share(self):
        self.assertEqual(failing(self.rows, self.passed), [("none", "high", 1, 0, 100, 100, 100)])

    def test_saved_pages_have_a_result(self):
        inventory = reference()[0].keys()
        for name, saved in load()["features"].items():
            self.assertLessEqual(set(saved["tests"]), inventory, name)
            self.assertTrue(saved["level"] or saved["tests"], name)


if __name__ == "__main__":
    unittest.main()
