"""Run the pinned WPT server's HTTP/2 flow control tests."""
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
    "-c", "tools/pytest.ini", "--rootdir=tools/wptserve",
    "-p", "no:cacheprovider", "-q", "-k", "TestFlowControlH2",
    "tools/wptserve/tests/functional/test_server.py",
]))
