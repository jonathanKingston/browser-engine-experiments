"""Compare Servo WPT runs in one process with runs of the same pages under --multiprocess.

Pass at least two reports for each mode. A result counts as a difference only if no run of one
mode agrees with any run of the other, so pages that vary by themselves are listed apart.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from servo_score import url_status


def read(path, multiprocess):
    """Map each page, and each occurrence of an assertion on it, to its status."""
    report = json.loads(path.read_bytes())
    info = report["run_info"]
    if info.get("multiprocess", False) != multiprocess:
        raise ValueError(f"{path} was {'not ' if multiprocess else ''}a multiprocess run")
    found = {}
    for row in report["results"]:
        if (row["test"], None, 0) in found:
            raise ValueError(f"Duplicate result for {row['test']}")
        found[row["test"], None, 0] = url_status(row)
        seen = Counter()
        for sub in row.get("subtests", []):
            seen[sub["name"]] += 1
            found[row["test"], sub["name"], seen[sub["name"]]] = sub["status"]
    build = {key: info.get(key) for key in ("browser_version", "revision", "harness", "os", "debug")}
    return found, build


def compare(single, multi):
    """Split the keys that don't always have the same status into differences and unstable ones."""
    pages = [{key[0] for key in run} for run in [*single, *multi]]
    if any(other != pages[0] for other in pages):
        raise ValueError("The runs have different pages")
    different, unstable = [], []
    for key in sorted(set().union(*single, *multi), key=lambda key: (key[0], key[1] or "", key[2])):
        left, right = ([run.get(key) for run in runs] for runs in (single, multi))
        if len({*left, *right}) == 1:
            continue
        (unstable if {*left} & {*right} else different).append((*key, left, right))
    return different, unstable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--single", type=Path, nargs="+", required=True, help="reports from one process")
    parser.add_argument("--multi", type=Path, nargs="+", required=True, help="multiprocess reports")
    args = parser.parse_args()
    if min(len(args.single), len(args.multi)) < 2:
        print("With one run of a mode, a page that varies can look like a difference.", file=sys.stderr)
    runs = {mode: [read(path, mode == "multi") for path in getattr(args, mode)]
            for mode in ("single", "multi")}
    builds = [build for group in runs.values() for _, build in group]
    if any(build != builds[0] for build in builds):
        raise ValueError("The reports are from different builds, WPT checkouts or machines")
    single, multi = ([found for found, _ in group] for group in runs.values())
    different, unstable = compare(single, multi)
    print(f"{len({key[0] for key in single[0]})} pages, {len(single[0])} results. "
          f"{len(different)} differ between the modes and {len(unstable)} vary within one.")
    for label, rows in (("differs", different), ("varies", unstable)):
        for row in rows:
            print(label, json.dumps(row, ensure_ascii=False))
    return bool(different)


if __name__ == "__main__":
    sys.exit(main())
