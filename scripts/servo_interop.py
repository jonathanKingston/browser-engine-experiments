"""Count the Interop project's tests that Servo is expected to fail, for each focus area.

The areas and the tests with each label come from a saved copy. Refresh it from these two files:

    https://raw.githubusercontent.com/web-platform-tests/wpt.fyi/main/webapp/static/interop-data.json
    https://wpt.fyi/api/metadata?includeTestLevel=true&products=chrome,safari,firefox

    python3 scripts/servo_interop.py --save interop-data.json metadata.json

Name the branches of open pull requests to mark the pages that their entries already gain.
"""
import argparse
from collections import Counter, defaultdict
import gzip
import json
import lzma
from pathlib import Path
import subprocess

import servo_dashboard
from servo_age import source
from servo_pending import FOCUSED, PENDING, URLS
from servo_score import DATA, PINS, RESULTS, reference, targets
from setup import ROOT

SAVED = RESULTS / "interop.json.xz"


def save(areas, metadata):
    """Keep only the areas of each year and the tests that carry their labels."""
    years = {}
    for year in areas["valid_years"]:
        years[year] = {key: [area["description"], area["labels"], area["countsTowardScore"]]
                       for key, area in areas[year]["focus_areas"].items()}
    used = {label for year in years.values() for _, labels, _ in year.values() for label in labels}
    tests = defaultdict(set)
    for test, links in metadata.items():
        for link in links:
            if link.get("label") in used:
                tests[link["label"]].add(test.removeprefix("/"))
    if missing := used - tests.keys():
        raise ValueError(f"No tests for {', '.join(sorted(missing))}")
    data = {"years": years, "labels": {label: sorted(found) for label, found in sorted(tests.items())}}
    SAVED.write_bytes(lzma.compress(json.dumps(data, separators=(",", ":")).encode(), preset=9))


def load():
    return json.loads(lzma.decompress(SAVED.read_bytes()))


def focus_areas(data):
    """Merge the years. An area whose tests are all part of a later, wider one has no row of its own."""
    found = {}
    for year, areas in data["years"].items():
        for name, labels, scored in areas.values():
            key = frozenset(labels)
            years = found.get(key, (None, []))[1]
            found[key] = name, years + [int(year)] * scored
    return [(name, years, set().union(*(data["labels"][label] for label in key)))
            for key, (name, years) in found.items() if not any(key < other for other in found)]


def expected_passes():
    """Collect the passes behind the dashboard's estimate, with this checkout's pending entries."""
    found, original = [], servo_dashboard.priority_changes

    def collect(priority, latest, ahead):
        found.append(ahead)
        return original(priority, latest, ahead)

    servo_dashboard.priority_changes = collect
    try:
        servo_dashboard.build()
    finally:
        servo_dashboard.priority_changes = original
    return found[0]


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout


def claims(ref):
    """Collect what a branch gains with entries and stages that this checkout doesn't have.

    Rebasing an entry can drop its comparison, so fall back to the last one in the branch's history.
    An entry that never saved one claims only the pages in its list.
    """
    here = {stage["name"] for stage in PINS["patches"]}
    here |= {path.name for path in (DATA / PENDING).glob("*/")}
    listing = git("ls-tree", "-r", "--name-only", ref, "servo/pending", "servo/results/focused")
    files = set(listing.decode().split())
    names = {path.split("/")[2] for path in files if path.startswith("servo/pending/")} - here
    pairs = {f"servo/results/focused/{stage['name']}.json.gz": ref
             for stage in json.loads(git("show", f"{ref}:servo/pins.json"))["patches"]
             if stage["name"] not in here}
    pairs = {path: ref for path in pairs if path in files}
    log = git("log", "--diff-filter=AM", "--name-only", "--format=@%H", f"HEAD..{ref}", "--",
              f"servo/pending/*/{FOCUSED}").decode().split()
    commit = ref
    for line in log:
        if line.startswith("@"):
            commit = line[1:]
        elif line.split("/")[2] in names:
            pairs.setdefault(line, commit)
    pairs.update({path: ref for path in files if path.split("/")[2] in names and path.endswith("/" + FOCUSED)})
    gained = set()
    for path, revision in pairs.items():
        pair = json.loads(gzip.decompress(git("show", f"{revision}:{path}")))
        gained |= {test for test, row in pair["changed"].items()
                   if row[0] == "PASS" and pair["before"][test][0] != "PASS"}
    for name in names:
        path = f"servo/pending/{name}/"
        if path + URLS in files and path + FOCUSED not in pairs:
            lines = git("show", f"{ref}:{path}{URLS}").decode().splitlines()
            gained |= {line[1:].strip().removeprefix("/") for line in lines if line.startswith("+")}
    return gained


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--save", nargs=2, type=Path, metavar=("AREAS", "METADATA"),
                        help="rewrite the saved areas and labels")
    parser.add_argument("--wpt", type=Path, help="WPT clone with the pin, to explain tests without a result")
    parser.add_argument("--pages", action="store_true", help="list the pages left instead of the areas")
    parser.add_argument("claimed", nargs="*", metavar="BRANCH", help="branch of an open pull request")
    args = parser.parse_args()
    if args.save:
        save(*(json.loads(path.read_text()) for path in args.save))
        return
    inventory, browsers = reference()
    priority = targets(browsers)[0]
    ahead = expected_passes()
    owners = defaultdict(list)
    for ref in args.claimed:
        for test in claims(ref):
            owners[test].append(ref.removeprefix("origin/"))
    areas = focus_areas(load())
    files = None
    if args.wpt:
        files = set(git("-C", str(args.wpt.resolve()), "ls-tree", "-r", "--name-only", PINS["wpt"]).decode().split("\n"))

    if args.pages:
        of = defaultdict(list)
        for name, years, tests in areas:
            for test in tests & inventory.keys() - ahead:
                of[test].append(f"{name} {years[-1]}")
        print("page\tchrome\tsafari\tfirefox\tclaimed by\tareas")
        for test in sorted(of):
            passes = ("yes" if test in browsers[product] else "no" for product in ("chrome", "safari", "firefox"))
            print(test, *passes, ", ".join(owners[test]), "; ".join(of[test]), sep="\t")
        return

    def row(name, years, tests):
        known = tests & inventory.keys()
        left = known - ahead
        shared = left & priority
        gone = len(tests - known)
        absent = sum(not source(test, files) for test in tests - known) if files else "?"
        return (name, years, len(tests), f"{gone} ({absent})", len(known & ahead), len(left),
                len(shared), len(left - shared), len(left & owners.keys()), len(left - owners.keys()))

    print("| Focus area | Scored | Tests | No result (not at the pin) | Servo passes | Left | On the priority list | "
          "Not on it | Claimed | Unclaimed |", "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|", sep="\n")
    rows = [row(name, f"{years[0]}–{years[-1]}" if len(years) > 1 else str(years[0]), tests)
            for name, years, tests in areas]
    rows.sort(key=lambda cells: (-int(cells[1][-4:]), -cells[-1], cells[0]))
    for label, years in (("**Every area**", {2021, 2022, 2023, 2024, 2025, 2026}), ("**Interop 2026**", {2026})):
        rows.append(row(label, "", set().union(*(tests for _, scored, tests in areas if years & set(scored)))))
    for cells in rows:
        print("| " + " | ".join(f"{cell:,}" if isinstance(cell, int) else cell for cell in cells) + " |")


if __name__ == "__main__":
    main()
