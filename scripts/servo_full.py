"""Save complete Servo WPT shards and inspect individual changes between local runs."""
import argparse
import hashlib
import json
import lzma
from pathlib import Path

from parity import changes, same_urls
from servo_results import HEADER, encode, read, summary
from servo_score import FULL, PINS, check_inventory, full_sources, local_runs, machine, reference, targets


def record(stage, paths, directory=FULL):
    sources = full_sources()
    if stage not in sources:
        raise ValueError(f"Unknown stage {stage}")
    if len(paths) != 6:
        raise ValueError("Expected six full shards")
    index = directory / "runs.json"
    history = []
    previous = {}
    platform = None
    if index.exists():
        for entry, platform, previous in local_runs(directory):
            history.append(entry)
    if not history and stage != "base":
        raise ValueError("Record the base run first")
    if history and list(sources).index(stage) <= list(sources).index(history[-1]["stage"]):
        raise ValueError(f"Out-of-order full run {stage}")

    current, host = read(paths, stage)
    check_inventory(current)
    if history:
        if machine(platform) != machine(host):
            raise ValueError("Different platforms in full runs")
        same_urls(previous, current)
    delta = {test: row for test, row in current.items() if previous.get(test) != row}
    raw = encode({
        "wpt": PINS["wpt"], "platform": host, "stage": stage, "sources": sources[stage],
        "parent": history[-1] if history else None, "rows": delta,
    })
    history.append({"stage": stage, "sha256": hashlib.sha256(raw).hexdigest()})
    directory.mkdir(exist_ok=True)
    with (directory / (stage + ".json.xz")).open("xb") as stream:
        stream.write(lzma.compress(raw, preset=3))
    index.write_text(json.dumps(history, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--save", metavar="STAGE")
    group.add_argument("--changes", metavar="STAGE")
    group.add_argument("--summary", action="store_true")
    parser.add_argument("reports", nargs="*", type=Path)
    args = parser.parse_args()
    if args.save:
        record(args.save, args.reports)
        return
    if args.reports:
        parser.error("Pass reports with --save")
    if args.summary:
        priority, _ = targets(reference()[1])
        print(*HEADER, sep="\n")
    previous = None
    for entry, _, rows in local_runs():
        stage = entry["stage"]
        if previous is not None:
            if args.summary:
                print(summary(stage, previous, rows, priority))
            elif args.changes == stage:
                for change in changes(previous, rows):
                    print(json.dumps(change, ensure_ascii=False))
                return
        previous = rows
    if args.changes:
        parser.error(f"No local comparison for {args.changes}")


if __name__ == "__main__":
    main()
