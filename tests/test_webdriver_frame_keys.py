"""Reject missing or misdirected frame input without launching a browser."""
import os
from pathlib import Path
import runpy
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "servo/bench/webdriver-frame-keys.py"
delivered = runpy.run_path(str(SCRIPT))["delivered"]


class FrameKeysTests(unittest.TestCase):
    def test_optimized_python_stops_before_launch(self):
        for flags, optimize in [(["-O"], ""), (["-OO"], ""), ([], "1")]:
            with self.subTest(flags=flags, optimize=optimize):
                result = subprocess.run(
                    [sys.executable, *flags, SCRIPT, "--help"],
                    env={**os.environ, "PYTHONOPTIMIZE": optimize},
                    capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Enable assertions", result.stderr)

    def test_new_and_existing_focus(self):
        child = [[name, "input"] for name in ("keydown", "input", "keyup")]
        row = dict(active=False, prefocus=False, value="a", focused=True, parent=[], child=child)
        self.assertTrue(delivered(row))
        self.assertTrue(delivered(dict(row, active=True, prefocus=True)))
        for update in [dict(active=True), dict(focused=False), dict(value=""),
                       dict(child=child[::-1]), dict(parent=[["keydown", "body"]])]:
            with self.subTest(update=update):
                self.assertFalse(delivered({**row, **update}))

    def test_parent_received_first_key(self):
        for target in ("iframe", "body"):
            row = dict(active=False, prefocus=False, value="", focused=True,
                       child=[["keyup", "input"]], parent=[["keydown", target]])
            self.assertFalse(delivered(row))

    def test_redirected_focus(self):
        events = [[name, "other"] for name in ("keydown", "input", "keyup")]
        row = dict(redirected=True, first="", second="a", focus="other", events=events)
        self.assertTrue(delivered(row))
        for update in [dict(first="a"), dict(focus="x"), dict(events=events[-1:])]:
            self.assertFalse(delivered({**row, **update}))


if __name__ == "__main__":
    unittest.main()
