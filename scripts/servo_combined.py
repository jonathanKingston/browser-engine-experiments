"""Save and check one full comparison of the series with every pending entry applied together."""
import argparse
import hashlib
import json
import lzma
from pathlib import Path

from parity import changes, same_urls
from replay_interop import status_digest
from servo_pending import PENDING
from servo_results import HEADER, encode, read, summary
from servo_score import DATA, PINS, RESULTS, check_inventory, local_runs, reference, targets

COMBINED = RESULTS / "combined"
REPORT, INDEX = "pending.json.xz", "pending.json"
STAGE = "pendingall"


def digest(directory):
    """Pin an entry's patches, so a later edit is not credited with this run."""
    found = hashlib.sha256()
    for path in sorted(directory.glob("*.patch")):
        found.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
    return found.hexdigest()


def delta(old, new):
    same_urls(old, new)
    return {test: row for test, row in new.items() if old[test] != row}


def passes(rows):
    return {test for test, row in rows.items() if row[0] == "PASS"}


def pair(paths, stages):
    before, platform = read(paths[0], stages[0])
    after, other = read(paths[1], stages[1])
    if platform != other:
        raise ValueError("Different platforms in the combined comparison")
    same_urls(before, after)
    return before, after, platform


def save(before, after, build, repeats, directory=COMBINED):
    """Store both runs against the last full run, which already holds most of the rows."""
    source = json.loads(build.read_text())
    # The series can grow while the run is going, so the baseline need not be its last stage.
    trees = {stage["name"]: stage["trees"] for stage in PINS["patches"]}[source["base"]]
    stages = [source["base"], STAGE]
    left, right, platform = pair((before, after), stages)
    check_inventory(left)
    entry, rows = [(entry, rows) for entry, _, rows in local_runs()][-1]
    again = []
    for paths in repeats:
        first, second, host = pair([[path] for path in paths], stages)
        if host != platform or first.keys() - left.keys():
            raise ValueError("Repeat with another platform or inventory")
        again.append({"before": first, "changed": delta(first, second)})
    raw = encode({
        "wpt": PINS["wpt"], "platform": platform, "stages": stages, "parent": entry,
        "trees": {"before": trees, "after": source["trees"]},
        "before": delta(rows, left), "changed": delta(left, right),
        "sha256": [status_digest(left), status_digest(right)], "repeats": again,
    })
    directory.mkdir(exist_ok=True)
    (directory / REPORT).write_bytes(lzma.compress(raw, preset=6))
    (directory / INDEX).write_text(json.dumps({
        "sha256": hashlib.sha256(raw).hexdigest(), "main": source["main"],
        "entries": {item["name"]: digest(DATA / PENDING / item["name"]) for item in source["applied"]},
    }, indent=2) + "\n")


def load(directory=COMBINED, runs=None):
    """Return the index, the report and both complete runs, or None before the first one."""
    if not (directory / INDEX).exists():
        return None
    index = json.loads((directory / INDEX).read_text())
    raw = lzma.decompress((directory / REPORT).read_bytes())
    if hashlib.sha256(raw).hexdigest() != index["sha256"]:
        raise ValueError("Unexpected combined report hash")
    data = json.loads(raw)
    if data["wpt"] != PINS["wpt"]:
        raise ValueError("Unexpected WPT revision in the combined report")
    for entry, _, rows in runs or local_runs():
        if entry == data["parent"]:
            break
    else:
        raise ValueError("The combined report starts from an unknown full run")
    before = {**rows, **data["before"]}
    after = {**before, **data["changed"]}
    check_inventory(before)
    if [status_digest(before), status_digest(after)] != data["sha256"]:
        raise ValueError("Unexpected combined results")
    return index, data, before, after


def repeated(data, before, after):
    """URLs whose pass changed in the full pair and in the same direction in every repeat."""
    gained, lost = passes(after) - passes(before), passes(before) - passes(after)
    for repeat in data["repeats"]:
        left = passes(repeat["before"])
        right = passes({**repeat["before"], **repeat["changed"]})
        gained &= right - left
        lost &= left - right
    return gained, lost


def coverage(index):
    """List the landed stages and pending entries this run measured, and the entries it did not.

    A recorded entry that is neither pending nor landed was dropped, so its
    effect cannot be separated from the rest and the run no longer applies.
    The index can name the landed stage that made a dropped entry redundant.
    Landing moves a patch onto new context, so landed stages match by name.
    """
    waiting = {path.name: path for path in (DATA / PENDING).glob("*/")}
    landed = {stage["name"] for stage in PINS["patches"]} & index["entries"].keys()
    replaced = {name for name, stage in index.get("replaced", {}).items() if stage in landed}
    if index["entries"].keys() - waiting.keys() - landed - replaced:
        return None
    measured = {name for name, path in waiting.items() if index["entries"].get(name) == digest(path)}
    return landed, measured, waiting.keys() - measured


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--save", type=Path, metavar="BUILD", help="JSON with the main commit, base stage, trees and entries")
    group.add_argument("--check", action="store_true")
    group.add_argument("--summary", action="store_true")
    group.add_argument("--changes", action="store_true")
    parser.add_argument("--before", nargs="+", type=Path, help="reports of the series")
    parser.add_argument("--after", nargs="+", type=Path, help="reports with the pending entries")
    parser.add_argument("--repeat", nargs=2, type=Path, action="append", default=[],
                        metavar=("BEFORE", "AFTER"))
    args = parser.parse_args()
    if args.save:
        if not args.before or not args.after:
            parser.error("Pass both runs with --before and --after")
        save(args.before, args.after, args.save, args.repeat)
        return
    found = load()
    if not found:
        raise SystemExit("No combined run is saved")
    index, data, before, after = found
    if args.summary:
        priority, _ = targets(reference()[1])
        gained, lost = repeated(data, before, after)
        print(*HEADER, sep="\n")
        print(summary(f"{len(index['entries'])} patches", before, after, priority))
        print(f"\nEvery repeat reproduced {len(gained):,} gained and {len(lost):,} lost URLs.")
    elif args.changes:
        for change in changes(before, after):
            print(json.dumps(change, ensure_ascii=False))


if __name__ == "__main__":
    main()
