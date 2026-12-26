"""Exercise startup ownership with real, isolated Python process groups; no browser is run."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
PATH = Path(os.environ.get("SERVO_TABS_STARTUP_HELPER", ROOT / "servo/bench/webdriver-tabs.py"))
SPEC = importlib.util.spec_from_file_location("webdriver_tabs_startup", PATH)
tabs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tabs)
PANIC = "AddrInUse: owned startup probe (thread WebDriver, at components/test.rs:1)"


class StartupTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.engine = self.root / "servo"
        self.engine.mkdir()
        self.binary = self.engine / "target/release/probe"
        self.processes = []
        self.profiles = []
        self.logs = []
        self.commands = []
        self.failure = "session"
        self.close_error = False
        self.close_patches = []

    def tearDown(self):
        # Before-fix runs deliberately demonstrate the leak; always clean only our own groups.
        for closer in self.close_patches:
            closer.stop()
        for process in self.processes:
            tabs.stop_process_group(process)
        for log in self.logs:
            if not log.closed:
                log.close()
        self.temporary.cleanup()

    def profile(self):
        path = tempfile.mkdtemp(dir=self.root)
        self.profiles.append(Path(path))
        return path

    def spawn(self, command, **options):
        self.logs.append(options["stdout"])
        if self.failure == "spawn":
            raise OSError("owned spawn failure")
        marker = self.root / ("ready-" + str(len(self.processes)))
        script = ("import pathlib, subprocess, sys, time\n"
                  "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
                  f"print({PANIC!r}, flush=True)\n"
                  f"pathlib.Path({str(marker)!r}).write_text(str(child.pid))\n"
                  "time.sleep(60)\n")
        process = subprocess.Popen([sys.executable, "-u", "-c", script], **options)
        self.processes.append(process)
        deadline = time.monotonic() + 5
        while not marker.exists():
            if process.poll() is not None or time.monotonic() >= deadline:
                self.fail("owned startup probe did not become ready")
            time.sleep(0.01)
        return process

    def command(self, browser, method, path, body=None):
        self.commands.append((method, path))
        if path == "/status":
            if self.failure == "status":
                raise RuntimeError("owned status failure")
            if self.failure == "status-exhausted":
                raise ConnectionRefusedError("owned refused status")
            if self.failure == "interrupt":
                raise KeyboardInterrupt()
            return {}
        if path == "/session":
            if self.failure == "session":
                if self.close_error:
                    closer = patch.object(browser.log, "close", side_effect=OSError("owned log close failed"))
                    closer.start()
                    self.close_patches.append(closer)
                raise ConnectionRefusedError("owned session failure")
            return {"sessionId": "probe"}
        if method == "GET" and path.endswith("/window"):
            if self.failure == "window":
                raise RuntimeError("owned first-window failure")
            return "first"
        return {}

    def patches(self):
        from contextlib import ExitStack
        stack = ExitStack()
        stack.enter_context(patch.object(tabs, "free_port", return_value=12345))
        stack.enter_context(patch.object(tabs, "process_flags", return_value=["--single-process"]))
        stack.enter_context(patch.object(tabs, "tempfile", SimpleNamespace(mkdtemp=self.profile)))
        stack.enter_context(patch.object(tabs, "subprocess", SimpleNamespace(
            Popen=self.spawn, check_output=subprocess.check_output)))
        stack.enter_context(patch.object(tabs.Browser, "command",
            lambda browser, method, path, body=None: self.command(browser, method, path, body)))
        # Preserve the production attempt count while bounding the exhaustion test.
        stack.enter_context(patch.object(tabs, "time", SimpleNamespace(sleep=lambda seconds: None)))
        return stack

    def assert_stopped(self):
        for process in self.processes:
            self.assertIsNotNone(process.poll(), "startup failure left its owned leader alive")
            shown = subprocess.check_output(["ps", "-ax", "-o", "pgid=,stat="], text=True)
            members = [state for group, state in map(str.split, shown.splitlines())
                       if int(group) == process.pid]
            self.assertFalse(any(not state.startswith("Z") for state in members),
                             "startup failure left a live owned descendant")
        self.assertTrue(all(log.closed for log in self.logs))
        self.assertTrue(all(not path.exists() for path in self.profiles))

    def failed_start(self, failure, phase):
        self.failure = failure
        with self.patches(), self.assertRaises(Exception) as caught:
            tabs.Browser(self.binary, "single", 8000)
        self.assert_stopped()
        self.assertIn(phase, str(caught.exception))
        self.assertIn(PANIC, str(caught.exception))

    def test_status_failure_stops_owned_group(self):
        self.failed_start("status", "WebDriver status")

    def test_session_failure_stops_owned_group(self):
        self.failed_start("session", "WebDriver session")

    def test_first_window_failure_stops_owned_group(self):
        self.failed_start("window", "initial window")

    def test_status_exhaustion_has_no_extra_attempt_or_session(self):
        self.failed_start("status-exhausted", "WebDriver status")
        self.assertEqual(self.commands, [("GET", "/status")] * 100)

    def test_spawn_failure_closes_log_and_profile(self):
        self.failure = "spawn"
        with self.patches(), self.assertRaises(Exception) as caught:
            tabs.Browser(self.binary, "single", 8000)
        self.assert_stopped()
        self.assertIn("process launch", str(caught.exception))
        self.assertIn("owned spawn failure", str(caught.exception))

    def test_interrupt_still_cleans_up(self):
        self.failure = "interrupt"
        with self.patches(), self.assertRaises(KeyboardInterrupt):
            tabs.Browser(self.binary, "single", 8000)
        self.assert_stopped()

    def test_case_records_startup_panic(self):
        with self.patches():
            result = tabs.run_case(self.binary, "single", 8000, "device-ids", ())
        self.assert_stopped()
        self.assertEqual(result["panics"], [PANIC])
        self.assertIn("WebDriver session", result["result"])
        self.assertFalse(tabs.judge("device-ids", "single", result)[0])

    def check_cleanup_failure(self):
        with self.patches(), patch.object(tabs, "stop_process_group",
                                         side_effect=PermissionError("owned cleanup denied")):
            with self.assertRaises(Exception) as caught:
                tabs.run_case(self.binary, "single", 8000, "device-ids", ())
        self.assertIn("WebDriver session", str(caught.exception))
        self.assertIn("owned cleanup denied", str(caught.exception))
        self.assertIn(str(self.profiles[0]), str(caught.exception))
        self.assertIn(PANIC, str(caught.exception))
        if self.close_error:
            self.assertIn("owned log close failed", str(caught.exception))
        self.assertIsNone(self.processes[0].poll())
        self.assertTrue(self.profiles[0].is_dir())

    def test_cleanup_failure_is_not_suppressed(self):
        self.check_cleanup_failure()

    def test_log_close_failure_does_not_mask_failed_process_cleanup(self):
        self.close_error = True
        self.check_cleanup_failure()

    def test_success_keeps_browser_until_explicit_close(self):
        self.failure = None
        with self.patches():
            browser = tabs.Browser(self.binary, "single", 8000)
            self.assertIsNone(browser.process.poll())
            self.assertEqual(browser.first, "first")
            self.assertEqual(browser.close(), [PANIC])
        self.assert_stopped()


if __name__ == "__main__":
    unittest.main()
