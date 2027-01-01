"""Save complete Servo WPT shards and inspect individual changes between local runs."""
import argparse
import hashlib
import json
import lzma
from pathlib import Path
import subprocess

from parity import changes, same_urls
from servo_results import HEADER, PROCESS_MODES, encode, read, summary
from servo_score import (
    FULL, PINS, ROOT, SETUP, check_inventory, check_processes, follows, full_sources, local_runs, machine,
    reference, run_name, targets,
)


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
    current, host = read(paths, stage)
    # Full history traditionally omits the default settings. Normalize only
    # after checking all six shard reports against each other.
    for key in ("isolated", "multiprocess"):
        if host.get(key) is False:
            del host[key]
    check_inventory(current)
    entry = {"stage": stage}
    if history:
        # A repeat of a stage with another setup shows what the setup changes, on the same patches.
        new = [key if host[key] is True else host[key] for key in SETUP if key in host and host[key] != platform.get(key)]
        if stage == history[-1]["stage"] and new:
            entry["build"] = "-".join(new)
        if not follows(list(sources), entry, host, history[-1], platform):
            raise ValueError(f"Out-of-order full run {stage}")
        check_processes(list(sources), entry, host, history[-1], platform)
        if machine(platform) != machine(host):
            raise ValueError("Different platforms in full runs")
        same_urls(previous, current)
    delta = {test: row for test, row in current.items() if previous.get(test) != row}
    raw = encode({
        "wpt": PINS["wpt"], "platform": host, "stage": stage, "sources": sources[stage],
        "parent": history[-1] if history else None, "rows": delta,
    })
    history.append({**entry, "sha256": hashlib.sha256(raw).hexdigest()})
    directory.mkdir(exist_ok=True)
    with (directory / (run_name(entry) + ".json.xz")).open("xb") as stream:
        stream.write(lzma.compress(raw, preset=3))
    index.write_text(json.dumps(history, indent=2) + "\n")


def since(old, new=PINS):
    """Return the last stage of an earlier series that the current one still has, and the newest."""
    names = {stage["name"] for stage in new["patches"]}
    kept = [stage["name"] for stage in old["patches"] if stage["name"] in names]
    return kept[-1] if kept else "base", new["patches"][-1]["name"]


def losses(before, after):
    """Yield lost passes, and pages that now crash, time out or stop with an error."""
    for change in changes(before, after):
        _, _, occurrence, old, new = change
        if old == "PASS" or not occurrence and new in ("CRASH", "TIMEOUT", "ERROR"):
            yield change


def shards(paths, stages, process_mode=None, *, isolated=False):
    """Read the same shards of two builds."""
    before, platform = read(paths[0], stages[0], process_mode, isolated=isolated)
    after, other = read(paths[1], stages[1], process_mode, isolated=isolated)
    if platform != other:
        raise ValueError("Different platforms in a full comparison")
    same_urls(before, after)
    return before, after, platform


def compare(stages, directory, process_mode=None):
    """Compare two builds on every page, and check each loss against the repeats of its page."""
    reports = [sorted(directory.glob(f"{s}-[1-6].json")) for s in stages]
    before, after, platform = shards(reports, stages, process_mode)
    check_inventory(before)
    again = [sorted(directory.glob(f"{s}-[1-6]-again.json")) for s in stages]
    repeated = set()
    pages = set()
    if any(again):
        first, second, host = shards(again, stages, process_mode, isolated=bool(process_mode))
        # The two repeats must match each other, but deliberately restart per URL.
        if process_mode:
            host.pop("isolated")
            platform.pop("isolated", None)
        if host != platform:
            raise ValueError("Repeats on another platform")
        pages = set(first)
        repeated = {change[:3] for change in losses(first, second)}
    found = list(losses(before, after))
    if {change[0] for change in found} != pages:
        raise ValueError("The repeats don't hold the pages with losses")
    return before, after, [(*change, change[:3] in repeated) for change in found]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--save", metavar="STAGE")
    group.add_argument("--changes", metavar="STAGE")
    group.add_argument("--summary", action="store_true")
    group.add_argument("--since", metavar="REVISION",
                       help="print the last stage at an earlier commit and the newest one")
    group.add_argument("--lost", nargs=2, metavar=("BEFORE", "AFTER"),
                       help="print the pages to repeat, from a report of one shard for each stage")
    group.add_argument("--compare", nargs=2, metavar=("BEFORE", "AFTER"),
                       help="compare STAGE-N.json and STAGE-N-again.json in a folder, without saving")
    parser.add_argument("--process-mode", choices=PROCESS_MODES,
                        help="require this mode and the matching Servo flag on every report")
    parser.add_argument("reports", nargs="*", type=Path)
    args = parser.parse_args()
    if args.process_mode and not (args.lost or args.compare):
        parser.error("--process-mode needs --lost or --compare")
    if args.since:
        shown = subprocess.check_output(["git", "show", f"{args.since}:servo/pins.json"], cwd=ROOT)
        print(*since(json.loads(shown)))
        return
    if args.lost:
        if len(args.reports) != 2:
            parser.error("Pass one report for each stage")
        before, after, _ = shards([[path] for path in args.reports], args.lost, args.process_mode)
        for test in sorted({change[0] for change in losses(before, after)}):
            print("/" + test)
        return
    if args.compare:
        if len(args.reports) != 1:
            parser.error("Pass the folder that holds the reports")
        before, after, found = compare(args.compare, args.reports[0], args.process_mode)
        priority, _ = targets(reference()[1])
        print(*HEADER, sep="\n")
        label = " to ".join(args.compare)
        if args.process_mode:
            label += f" ({args.process_mode})"
        print(summary(label, before, after, priority))
        for change in found:
            print(json.dumps(change, ensure_ascii=False))
        return
    if args.save:
        record(args.save, args.reports)
        return
    if args.reports:
        parser.error("Pass reports with --save, --lost or --compare")
    if args.summary:
        priority, _ = targets(reference()[1])
        print(*HEADER, sep="\n")
    previous = None
    for entry, _, rows in local_runs():
        stage = run_name(entry)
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
