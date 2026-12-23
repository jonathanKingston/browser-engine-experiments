import importlib.util
from pathlib import Path
import unittest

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
        changes, _ = tabs.KNOWN["database-of-ended-process", "multi"]
        expected = tabs.CASES["database-of-ended-process"][1]
        self.assertFalse(self.judge("database-of-ended-process", "single", {**expected, **changes})[0])

    def test_panics(self):
        expected = tabs.CASES["device-ids"][1]
        profiler = ("UnregisterReporter: 'system-content-12' name is unknown "
                    "(thread MemoryProfiler, at components/profile/mem.rs:100)")
        accepted, message = self.judge("device-ids", "multi", expected, [profiler])
        self.assertTrue(accepted)
        self.assertIn("known", message)
        other = "oops (thread Constellation, at components/a.rs:1)"
        self.assertFalse(self.judge("device-ids", "multi", expected, [profiler, other])[0])


if __name__ == "__main__":
    unittest.main()
