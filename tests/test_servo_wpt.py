import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from replay_servo import LIBWEBRTC_STAGE, binary_name, default_webrtc
from servo_score import MULTIPROCESS_STAGE, PINS
from servo_wpt import WPT_PREFS, browser_processes, dual_stack, panics, stage_prefs


# The runner changes directory, environment and sys.path, so start it in its own process.
START = """
import sys
sys.path.insert(0, sys.argv.pop(1))
import replay_servo_harness
import setup
setup.check_wpt = lambda wpt, revision, full: wpt
replay_servo_harness.check_harness = lambda wpt, revision, name: wpt
import servo_wpt
ipv6 = sys.argv.pop(1) == "ipv6"
servo_wpt.dual_stack = lambda: ipv6
running = int(sys.argv.pop(1))
observed = sys.argv.pop(1)
servo_wpt.browser_processes = lambda binary: ({tuple(observed.split())}, running)
sys.exit(servo_wpt.main())
"""
WPTRUNNER = """
import json
import sys
import time
from webtransport.h3 import webtransport_h3_server
from . import wpttest


def main():
    if "--log-raw" in sys.argv:
        open(sys.argv[sys.argv.index("--log-raw") + 1], "w").close()
    info = wpttest.get_run_info("metadata", product="servo")
    if "process_mode" in info or info.get("multiprocess"):
        with open(sys.argv[sys.argv.index("--log-wptreport") + 1], "w") as report:
            json.dump({"run_info": info}, report)
        time.sleep(0.4)
    print(json.dumps([info, webtransport_h3_server._connect_to_server.__name__, sys.argv[1:]]))
"""


class ServoWptTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.engine = self.out / "servo"
        (self.engine / "resources").mkdir(parents=True)
        self.git("init", "-q")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.engine, text=True).strip()

    def stage(self, text):
        (self.engine / WPT_PREFS).write_text(text)
        self.git("add", ".")
        return self.git("write-tree")

    def test_each_stage_reads_its_own_preferences(self):
        first = self.stage("{}")
        second = self.stage('{"dom_new_enabled": true}')
        # Another repository in the environment must not change where Git looks.
        with patch.dict(os.environ, GIT_DIR=str(self.out), GIT_WORK_TREE=str(self.out)):
            self.assertEqual(stage_prefs(self.out, "first", first).read_text(), "{}")
            self.assertEqual(stage_prefs(self.out, "second", second).read_text(),
                             '{"dom_new_enabled": true}')

    def test_an_unknown_tree_uses_the_checkout(self):
        self.stage("{}")
        self.assertEqual(stage_prefs(self.out, "archived", "0" * 40), self.engine / WPT_PREFS)
        with self.assertRaisesRegex(ValueError, "Missing WPT preferences"):
            stage_prefs(self.out, "base", "0" * 40, required=True)


class RunInfoTest(unittest.TestCase):
    def start(self, *extra, stage="base", binary="base", built="", ipv6=True, running=0, error=None,
              script="", observed="--multiprocess"):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            files = {
                f"out/servo/target/release/{binary}": f"#!/bin/sh\n# {built}\n{script}\n", "urls.txt": "/a.html\n",
                "wpt/tools/localpaths.py": "", "wpt/wptrunner/__init__.py": "",
                "wpt/tools/webtransport/h3/webtransport_h3_server.py":
                    "async def _connect_to_server(host, port):\n    pass\n",
                "wpt/wptrunner/browsers/__init__.py": "",
                "wpt/wptrunner/browsers/servo.py": "class ServoBrowser:\n    pass\n",
                "wpt/wptrunner/wptrunner.py": WPTRUNNER,
                "wpt/wptrunner/wpttest.py":
                    "def get_run_info(metadata, product):\n"
                    "    return {'product': product, 'revision': 'servo'}\n",
            }
            for name, text in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
            built = root / "out/servo/target/release" / binary
            built.chmod(0o755)
            shutil.copy(built, built.with_name("base-asan"))
            selection = [] if "--shard" in extra else ["--urls", root / "urls.txt"]
            done = subprocess.run(
                [sys.executable, "-c", START, ROOT / "scripts", "ipv6" if ipv6 else "ipv4",
                 str(running), observed,
                 "--out", root / "out", "--wpt", root / "wpt",
                 "--stage", stage, *selection, "--report", root / "report.json", *extra],
                capture_output=True, text=True)
            if error:
                self.assertNotEqual(done.returncode, 0)
                self.assertIn(error, done.stderr)
                if "--process-mode" in extra:
                    self.assertFalse((root / "report.json").exists())
                return None
            self.assertEqual(done.returncode, 0, done.stderr)
            if "--process-mode" in extra:
                self.assertTrue((root / "report.json").is_file())
            return json.loads(done.stdout)

    def test_reports_record_the_wpt_pin_and_harness(self):
        expected = {"product": "servo", "revision": PINS["wpt"], "isolated": False, "multiprocess": False}
        self.assertEqual(self.start()[0], expected)
        self.assertEqual(self.start("--shard", "1")[0], expected)
        for harness in ("h2flow", "reftestactions"):
            self.assertEqual(self.start("--harness", harness)[0], {**expected, "harness": harness})

    def test_a_refreshed_series_supplies_its_own_preferences(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "pins.json"
            pins = {"wpt": "wrong", "servo": "0" * 40, "stylo": "1" * 40, "patches": []}
            path.write_text(json.dumps(pins))
            self.start("--series", directory, error="Wrong WPT pin")
            pins["wpt"] = PINS["wpt"]
            path.write_text(json.dumps(pins))
            self.start("--series", directory, error="Missing WPT preferences for base at " + pins["servo"])

    def test_a_libwebrtc_build_is_kept_apart(self):
        info, _, options = self.start("--webrtc", "libwebrtc", binary="base-libwebrtc", built="WebRTC-Bwe-")
        self.assertEqual(info["webrtc"], "libwebrtc")
        self.assertTrue(options[options.index("--binary") + 1].endswith("/base-libwebrtc"))
        self.assertEqual(options[options.index("--browser-version") + 1], "base")

    def test_a_gstreamer_build_is_kept_apart(self):
        info, _, options = self.start("--media-stack", "gstreamer", binary="base-gstreamer", built="libgstreamer-1.0")
        self.assertEqual(info["media"], "gstreamer")
        self.assertTrue(options[options.index("--binary") + 1].endswith("/base-gstreamer"))
        self.assertNotIn("media", self.start()[0])
        self.start(built="libgstreamer-1.0", error="base has gstreamer media, not dummy")

    def test_a_run_names_its_process_mode_if_the_build_can_change_it(self):
        self.assertNotIn("--binary-arg=--single-process", self.start()[2])
        options = self.start(script="echo --single-process")[2]
        self.assertIn("--binary-arg=--single-process", options)
        options = self.start("--multiprocess", running=2, script="echo --single-process")[2]
        self.assertIn("--binary-arg=--multiprocess", options)
        self.assertNotIn("--binary-arg=--single-process", options)

    def test_explicit_modes_keep_the_effective_flag_and_restart_for_repeats(self):
        old = "echo '  -M, --multiprocess    Use content processes'"
        current = dict(stage=MULTIPROCESS_STAGE, binary=MULTIPROCESS_STAGE,
                       built="WebRTC-Bwe-", script=old + "\necho '    --single-process'")
        for build, single in [({"script": old}, None), (current, "--single-process")]:
            for mode, flag in [("single-process", single), ("process-per-site", "--multiprocess")]:
                for args in [("--shard", "1"), ("--isolate",)]:
                    info, _, options = self.start("--process-mode", mode, *args, **build,
                                                  observed=flag or "", running=int(mode == "process-per-site"))
                    self.assertEqual((info["process_mode"], info["process_flag"]), (mode, flag))
                    self.assertEqual(info.get("multiprocess", False), mode == "process-per-site")
                    self.assertEqual(info.get("isolated", False), "--isolate" in args)
                    self.assertEqual("--fully-parallel" in options, "--isolate" in args)
                    flags = [arg for arg in options if arg in ("--binary-arg=--single-process", "--binary-arg=--multiprocess")]
                    self.assertEqual(flags, [f"--binary-arg={flag}"] if flag else [])

    def test_explicit_modes_reject_bad_builds_flags_and_observations(self):
        mode = ("--process-mode", "process-per-site")
        self.start(*mode, "--multiprocess", error="not allowed")
        self.start(*mode, "--isolate", "--shard", "1", error="--isolate needs --urls")
        self.start(*mode, script="echo --multiprocess-other", error="does not support")
        self.start("--process-mode", "single-process", stage=MULTIPROCESS_STAGE, binary=MULTIPROCESS_STAGE,
                   built="WebRTC-Bwe-", script="echo --multiprocess", error="does not support")
        self.start(*mode, script="echo --multiprocess", running=1, observed="--single-process",
                   error="Expected Servo process flags")
        self.start(*mode, script="echo --multiprocess", error="No content process ran")
        self.start("--process-mode", "single-process", script="echo --multiprocess", running=1, observed="",
                   error="Content processes ran")

    def test_libwebrtc_is_the_default_from_its_last_stage(self):
        names = [item["name"] for item in PINS["patches"]]
        before = names[names.index(LIBWEBRTC_STAGE) - 1]
        for stage, default, other in (("base", "rtc", "libwebrtc"), (before, "rtc", "libwebrtc"),
                                      (LIBWEBRTC_STAGE, "libwebrtc", "rtc"), (names[-1], "libwebrtc", "rtc")):
            self.assertEqual(default_webrtc(stage), default)
            self.assertEqual(binary_name(stage), stage)
            self.assertEqual(binary_name(stage, default, optimized=True), f"{stage}-optimized")
            self.assertEqual(binary_name(stage, other, optimized=True), f"{stage}-{other}-optimized")
        self.assertEqual(binary_name(names[-1], sanitizer="asan"), f"{names[-1]}-asan")
        self.assertEqual(default_webrtc(names[-1], sanitizer="asan"), "rtc")
        # An archived or refreshed series can lack the backend.
        self.assertEqual(default_webrtc("selectors", {"patches": [{"name": "selectors"}]}), "rtc")

    def test_reports_name_the_backend_of_the_build(self):
        last = PINS["patches"][-1]["name"]
        self.assertEqual(self.start(stage=last, binary=last, built="WebRTC-Bwe-")[0]["webrtc"], "libwebrtc")
        self.assertNotIn("webrtc", self.start("--webrtc", "rtc", stage=last, binary=f"{last}-rtc")[0])
        self.start(stage=last, binary=last, error=f"{last} has rtc, not libwebrtc")
        self.start(built="WebRTC-Bwe-", error="base has libwebrtc, not rtc")

    def test_a_multiprocess_run_needs_content_processes(self):
        self.assertTrue(self.start("--multiprocess", running=2)[0]["multiprocess"])
        self.start("--multiprocess", error="No content process ran")

    def test_the_http3_check_only_changes_without_ipv6(self):
        self.assertEqual(self.start()[1], "_connect_to_server")
        self.assertEqual(self.start(ipv6=False)[1], "connect_over_ipv4")

    def test_the_raw_log_is_kept_only_on_request(self):
        self.assertNotIn("--log-raw", self.start()[2])
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory).resolve() / "raw.log"
            options = self.start("--raw-log", raw)[2]
            self.assertEqual(options[options.index("--log-raw") + 1], str(raw))
            # A multiprocess run keeps its own log as well.
            both = self.start("--multiprocess", "--raw-log", raw.with_name("both.log"), running=2)[2]
            self.assertEqual(both.count("--log-raw"), 2)

    def test_a_sanitizer_run_uses_its_own_build_and_says_so(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory).resolve() / "raw.log"
            info, _, options = self.start("--sanitizer", "asan", "--raw-log", raw)
            self.assertEqual(info["sanitizer"], "asan")
            self.assertTrue(options[options.index("--binary") + 1].endswith("/base-asan"))
            self.assertEqual(options[options.index("--timeout-multiplier") + 1], "4")
            options = self.start("--sanitizer", "asan", "--timeout-multiplier", "1", "--raw-log", raw.with_name("two.log"))[2]
            self.assertEqual(options[options.index("--timeout-multiplier") + 1], "1.0")
        self.assertNotIn("sanitizer", self.start()[0])
        self.assertNotIn("--timeout-multiplier", self.start()[2])

    def test_only_content_processes_of_our_browser_count(self):
        shown = (f"10 {os.getpid()} /out/base --multiprocess --webdriver=1\n"
                 "11 10 /out/base --content-process /tmp/token\n"
                 "12 10 /out/other --content-process /tmp/token\n"
                 "13 1 /out/base --single-process --webdriver=2\n"
                 "14 13 /out/base --content-process /tmp/token\n")
        with patch("subprocess.check_output", return_value=shown):
            self.assertEqual(browser_processes("/out/base"), ({("--multiprocess",)}, 1))

    def test_panics_in_the_browser_output_are_counted(self):
        panic = "called `Option::unwrap()` on a `None` value (thread Script#1, at a/b.rs:12)"
        entries = [("process_output", panic), ("process_output", "a warning"),
                   ("process_output", panic), ("log", panic)]
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / "report.log"
            log.write_text("".join(json.dumps({"action": action, "data": data}) + "\n"
                                   for action, data in entries))
            self.assertEqual(panics(log), {panic: 2})

    def test_a_kernel_without_ipv6_is_not_dual_stack(self):
        with patch("socket.socket", side_effect=OSError(97, "Address family not supported")):
            self.assertFalse(dual_stack())


if __name__ == "__main__":
    unittest.main()
