import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from servo_score import PINS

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


class ServoWptTests(unittest.TestCase):
    def run_info(self, *extra):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            files = {
                "out/servo/target/release/base": "", "urls.txt": "/a.html\n",
                "wpt/tools/localpaths.py": "", "wpt/wptrunner/__init__.py": "",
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
                [sys.executable, "-c", START, SCRIPTS, "--out", root / "out", "--wpt", root / "wpt",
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
