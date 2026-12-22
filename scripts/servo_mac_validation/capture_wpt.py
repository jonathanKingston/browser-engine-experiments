"""Add raw screenshot logging to an existing, unchanged pinned WPT driver."""
import argparse
import importlib
from pathlib import Path
import sys


def capture_arguments(raw):
    # The hosted Mac timed out before producing the reference PNG. Only the
    # two-page capture uses this multiplier. The 3,185 controls keep their
    # normal deadlines, including the standard Acid3 reftest.
    return ["--log-raw", str(raw), "--reftest-screenshot=always", "--timeout-multiplier=3"]


def capture_options(options, raw):
    if not options or options[-1] != "--":
        raise ValueError("Pinned driver no longer ends its runner arguments with --")
    if any(arg.startswith(("--log-raw", "--reftest-screenshot", "--timeout-multiplier")) for arg in options):
        raise ValueError("Pinned driver already specifies a capture or timeout option")
    return [*options[:-1], *capture_arguments(raw), "--"]


def main(tracker):
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--wpt", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args, _ = parser.parse_known_args()
    raw = args.report.resolve().with_suffix(".raw.jsonl")
    if raw.exists():
        raise ValueError(f"Raw log already exists at {raw}")
    sys.path.insert(0, str(Path(tracker) / "scripts"))
    from servo_score import PINS
    from setup import check_wpt
    wpt = check_wpt(args.wpt.resolve(), PINS["wpt"], full=True)
    # Preload the same product module used by servo_wpt, then wrap only its entry.
    sys.path.insert(0, str(wpt / "tools"))
    importlib.import_module("localpaths")
    sys.path.insert(0, str(wpt))
    from wptrunner import wptrunner
    original = wptrunner.main

    def with_raw_log():
        sys.argv[1:] = capture_options(sys.argv[1:], raw)
        return original()

    wptrunner.main = with_raw_log
    from servo_wpt import main as driver
    return driver()
