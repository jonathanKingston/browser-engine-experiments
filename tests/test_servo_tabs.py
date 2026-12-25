import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

PATH = Path(__file__).resolve().parents[1] / "servo/bench/webdriver-tabs.py"
SPEC = importlib.util.spec_from_file_location("webdriver_tabs", PATH)
tabs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tabs)


class JudgeTest(unittest.TestCase):
    def judge(self, name, mode, result, panics=()):
        return tabs.judge(name, mode, {"result": result, "panics": list(panics)})

    def test_expected(self):
        expected = tabs.CASES["device-ids"][1]
        self.assertEqual(self.judge("device-ids", "multi", expected), (True, None))

    def test_new_failure(self):
        expected = tabs.CASES["device-ids"][1]
        accepted, _ = self.judge("device-ids", "multi", {**expected, "same in another tab": False})
        self.assertFalse(accepted)
        self.assertFalse(self.judge("device-ids", "multi", "TimeoutError: timed out")[0])

    def test_known_failures(self):
        for (name, mode), (changes, reason) in tabs.KNOWN.items():
            with self.subTest(name=name, mode=mode):
                expected = tabs.CASES[name][1]
                self.assertLessEqual(changes.keys(), expected.keys())
                accepted, message = self.judge(name, mode, {**expected, **changes})
                self.assertTrue(accepted)
                self.assertIn(reason, message)
                # Passing, or failing in another way as well, needs attention.
                self.assertFalse(self.judge(name, mode, expected)[0])
                other = next(key for key in expected if key not in changes)
                self.assertFalse(self.judge(name, mode, {**expected, **changes, other: "new"})[0])

    def test_known_failure_in_one_mode(self):
        known = {("device-ids", "multi"): ({"same in another tab": False}, "a reason")}
        result = {**tabs.CASES["device-ids"][1], "same in another tab": False}
        with patch.object(tabs, "KNOWN", known):
            self.assertTrue(self.judge("device-ids", "multi", result)[0])
            self.assertFalse(self.judge("device-ids", "single", result)[0])

    def test_any_panic_is_wrong(self):
        expected = tabs.CASES["device-ids"][1]
        panic = "oops (thread Constellation, at components/a.rs:1)"
        self.assertFalse(self.judge("device-ids", "multi", expected, [panic])[0])


if __name__ == "__main__":
    unittest.main()
