import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from servo_score import PINS
from servo_wpt import WPT_PREFS, stage_prefs


# The runner changes directory, environment and sys.path, so start it in its own process.
START = """
import sys
sys.path.insert(0, sys.argv.pop(1))
import replay_servo_harness
import setup
setup.check_wpt = lambda wpt, revision, full: wpt
replay_servo_harness.check_harness = lambda wpt, revision, name: wpt
import servo_wpt
sys.exit(servo_wpt.main())
"""
WPTRUNNER = """
import json
from . import wpttest


def main():
    print(json.dumps(wpttest.get_run_info("metadata", product="servo")))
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


class RunInfoTest(unittest.TestCase):
    def run_info(self, *extra):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            files = {
                "out/servo/target/release/base": "", "urls.txt": "/a.html\n",
                "wpt/tools/localpaths.py": "", "wpt/wptrunner/__init__.py": "",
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
            done = subprocess.run(
                [sys.executable, "-c", START, ROOT / "scripts", "--out", root / "out", "--wpt", root / "wpt",
                 "--stage", "base", "--urls", root / "urls.txt", "--report", root / "report.json", *extra],
                capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            return json.loads(done.stdout)

    def test_reports_record_the_wpt_pin_and_harness(self):
        expected = {"product": "servo", "revision": PINS["wpt"]}
        self.assertEqual(self.run_info(), expected)
        self.assertEqual(self.run_info("--harness", "h2flow"), {**expected, "harness": "h2flow"})


if __name__ == "__main__":
    unittest.main()
