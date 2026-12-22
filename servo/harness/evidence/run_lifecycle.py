"""Run the same isolated harness tests before and after the candidate patch."""
from pathlib import Path
import os
import sys

root = Path(__file__).resolve().parent / 'wpt'
os.chdir(root)
sys.path.insert(0, str(root))
from tools import localpaths
import pytest

raise SystemExit(pytest.main([
    '-c', 'tools/pytest.ini', '--rootdir=tools/wptrunner',
    '--confcutdir=tools/wptrunner/wptrunner/tests/browsers', '-p', 'no:cacheprovider', '-q',
    'tools/wptrunner/wptrunner/tests/browsers/test_servo.py',
]))
