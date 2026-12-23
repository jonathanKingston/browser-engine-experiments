"""Rank the shared WPT pages outside css/ that Servo is expected to fail by when each test was first added.

The dates come from the names and statuses in WPT's history up to the pin. Fetch it without file contents:

    git init .runs/wpt && cd .runs/wpt
    git fetch --filter=blob:none https://github.com/web-platform-tests/wpt.git PIN

With --save, write the date of every shared page for the dashboard instead. Do that when the WPT pin moves.
"""
import argparse
from collections import Counter, defaultdict
import lzma
from pathlib import Path
import re
import subprocess
import time

import servo_dashboard
from servo_score import PINS, reference, targets

GENERIC = {"basic", "constructor", "historical", "index"}
SCRIPT = re.compile(r"(\.(?:any|window|worker|extension))\..*")


def expected_failures():
    """Collect the pages behind the dashboard's list of what Servo still misses."""
    found, original = [], servo_dashboard.priority_changes

    def collect(priority, latest, ahead):
        found.extend(priority - ahead)
        return original(priority, latest, ahead)

    servo_dashboard.priority_changes = collect
    try:
        servo_dashboard.build()
    finally:
        servo_dashboard.priority_changes = original
    return sorted(test for test in found if not test.startswith("css/"))


def source(test, files):
    """Name the file that a page is served or generated from."""
    path = re.split(r"[?#]", test)[0]
    generated = [SCRIPT.sub(r"\1.js", path), re.sub(r"\.test262(-module|\.strict)?\.html$", ".js", path),
                 re.sub(r"(\.https?)?\.html$", ".js", path)]
    return next((name for name in (path, *generated) if name in files), None)


def stem(path):
    return path.rsplit("/", 1)[-1].split(".")[0]


def history(wpt, revision):
    """Yield each commit's time and its added, deleted and renamed files, newest first."""
    log = subprocess.run(
        ["git", "log", revision, "--no-merges", "--diff-filter=ARD", "--name-status", "-M100%", "-l0",
         "--format=@%at %ct"], cwd=wpt, capture_output=True, text=True, errors="replace", check=True)
    when = None
    changes = []
    for line in log.stdout.splitlines():
        if line.startswith("@"):
            if when is not None:
                yield when, changes
            # Imports keep an old author date. Rebases keep an old commit date.
            when, changes = min(map(int, line[1:].split())), []
        elif line:
            changes.append(line.split("\t"))
    yield when, changes


def first_added(paths, log):
    """Follow each file back through exact renames, and through a move that also edited it."""
    current = defaultdict(set)
    for path in paths:
        current[path].add(path)
    dates, how = {}, defaultdict(set)
    for when, changes in log:
        deleted = defaultdict(list)
        for kind, *names in changes:
            if kind == "D":
                deleted[stem(names[0])].append(names[0])
        moved = []
        for kind, *names in changes:
            if kind[0] not in "AR" or names[-1] not in current:
                continue
            old = names[0] if kind[0] == "R" else None
            step = "renamed"
            if not old:
                name = stem(names[0])
                # The history has no contents to compare. One deleted file with the same distinctive
                # name in the same commit is almost always the earlier copy.
                if len(deleted[name]) == 1 and len(name) > 4 and name not in GENERIC:
                    old, step = deleted[name][0], "edited move"
            for path in current[names[-1]]:
                dates[path] = when
                if old:
                    how[path].add(step)
            if old:
                moved.append((old, current.pop(names[-1])))
        for old, followed in moved:
            current[old] |= followed
    return dates, how


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--wpt", type=Path, required=True, help="WPT clone with the history of the pin")
    parser.add_argument("--save", action="store_true", help="save every shared page's date for the dashboard")
    args = parser.parse_args()
    listing = subprocess.run(["git", "ls-tree", "-r", "--name-only", PINS["wpt"]], cwd=args.wpt,
                             capture_output=True, text=True, check=True)
    files = set(listing.stdout.splitlines())
    pages = targets(reference()[1])[0] if args.save else expected_failures()
    tests = {test: source(test, files) for test in pages}
    dates, how = first_added({path for path in tests.values() if path}, history(args.wpt, PINS["wpt"]))

    def day(path):
        return time.strftime("%Y-%m-%d", time.gmtime(dates[path]))

    if args.save:
        lines = [f"{test}\t{day(path) if path in dates else 'unknown'}\n" for test, path in sorted(tests.items())]
        servo_dashboard.FIRST_ADDED.write_bytes(lzma.compress("".join(lines).encode(), preset=9))
        return
    firefox = reference()[1]["firefox"]
    imports = Counter(dates.values())

    def row(test):
        path = tests[test]
        if path not in dates:
            return "unknown", test not in firefox, test, "no source"
        notes = sorted(how[path])
        if test.startswith("third_party/"):
            notes.append("import date")
        elif imports[dates[path]] >= 25:
            notes.append("bulk commit")
        return day(path), test not in firefox, test, ", ".join(notes)

    print("first added\tfirefox\tpage\tdate notes")
    # Pages that Firefox passes come first within a year.
    for date, missed, test, notes in sorted(map(row, tests), key=lambda r: (r[0][:4], r[1], r[0], r[2])):
        print(date, "no" if missed else "yes", test, notes, sep="\t")


if __name__ == "__main__":
    main()
