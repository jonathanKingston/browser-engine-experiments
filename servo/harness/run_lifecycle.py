"""Run the pinned WPT browser unit tests without unrelated global fixtures."""
import argparse
import os
from pathlib import Path
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("wpt", type=Path)
args = parser.parse_args()
root = args.wpt.resolve()
os.chdir(root)
sys.path.insert(0, str(root))
from tools import localpaths  # noqa: E402, F401
import pytest  # noqa: E402

raise SystemExit(pytest.main([
    "-c", "tools/pytest.ini", "--rootdir=tools/wptrunner",
    "--confcutdir=tools/wptrunner/wptrunner/tests/browsers",
    "-p", "no:cacheprovider", "-q",
    "tools/wptrunner/wptrunner/tests/browsers/test_servo.py",
]))
