"""Inspect a finished Servo WPT shard or focused batch without importing a score."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re

from parity import changes, same_urls
from servo_results import read
from servo_score import PINS, reference

SEVERE = {"CRASH", "TIMEOUT", "EXTERNAL-TIMEOUT", "ERROR", "INTERNAL-ERROR", "PRECONDITION_FAILED"}
PANIC = re.compile(r"panicked at|thread .* panicked|\bpanic:|fatal runtime error|"
                   r"\(thread [^,]+, at .+?:[0-9]+\)", re.I)
FIELDS = ("platform", "shard", "url", "assertion", "occurrence", "before", "after", "owner",
          "status", "suspect", "evidence", "repeats", "verification")


def selection(urls, shard):
    inventory, _ = reference()
    if urls:
        names = [line.removeprefix("/") for line in urls.read_text().splitlines()]
        if not names or len(set(names)) != len(names) or set(names) - inventory.keys():
            raise ValueError("Invalid focused inventory")
        return set(names)
    # Use the pinned wptrunner IDHashChunker partition on the entire URL.
    return {test for test in inventory
            if int(hashlib.md5(("/" + test).encode()).hexdigest(), 16) % 6 == shard - 1}


def compare(before, after, expected):
    same_urls(dict.fromkeys(expected), before)
    same_urls(before, after)
    flagged = []
    totals = {"urls": len(before), "before": 0, "after": 0, "gains": 0, "losses": 0,
              "assertion_gains": 0, "assertion_losses": 0, "missing_assertions": 0}
    for label, rows in (("before", before), ("after", after)):
        totals[label] = sum(row[0] == "PASS" for row in rows.values())
    for change in changes(before, after):
        _, _, occurrence, left, right = change
        prefix = "assertion_" if occurrence else ""
        if left == "PASS":
            totals[prefix + "losses"] += 1
        if right == "PASS":
            totals[prefix + "gains"] += 1
        if occurrence and not right:
            totals["missing_assertions"] += 1
        if left == "PASS" or not right or right in SEVERE or right in ("NOTRUN", "SKIP"):
            flagged.append(change)
    totals["net"] = totals["gains"] - totals["losses"]
    return totals, flagged


def inspect_pair(baseline, candidate, expected):
    before, platform = read([baseline[1]], baseline[0])
    after, other = read([candidate[1]], candidate[0])
    if platform != other or platform["debug"] is not False:
        raise ValueError("Expected matching release platforms")
    totals, flagged = compare(before, after, expected)
    return platform, totals, flagged


def record(directory, label, owner, suspect, baseline, candidate, expected):
    platform, totals, flagged = inspect_pair(baseline, candidate, expected)
    evidence = [str(path) for _, path in (baseline, candidate)]
    panic = []
    digests = {}
    for stage, report in (baseline, candidate):
        log = report.with_suffix(".log")
        for path in (report, log):
            digests[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
        with log.open(errors="replace") as stream:
            for line, text in enumerate(stream, 1):
                if PANIC.search(text):
                    panic.append([stage, str(log), line, text.strip()])
    directory.mkdir(parents=True, exist_ok=False)
    summary = dict(totals, platform=platform, wpt=PINS["wpt"], shard=label,
                   stages=[baseline[0], candidate[0]], hashes=digests, panics=panic)
    (directory / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    with (directory / "regressions.tsv").open("x", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(FIELDS)
        for test, name, occurrence, left, right in flagged:
            writer.writerow([platform["os"], label, "/" + test, name, occurrence, left or "MISSING",
                             right or "MISSING", owner, "open", suspect, " ".join(evidence), 0, ""])
        for stage, log, line, text in panic:
            writer.writerow([platform["os"], label, "", "panic", "", "", stage, owner,
                             "locate in log", suspect, f"{log}:{line}", 0, ""])
    urls = sorted({row[0] for row in flagged})
    (directory / "repeat.txt").write_text("".join("/" + url + "\n" for url in urls))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", nargs=2, metavar=("STAGE", "REPORT"), required=True)
    parser.add_argument("--candidate", nargs=2, metavar=("STAGE", "REPORT"), required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--urls", type=Path)
    group.add_argument("--shard", type=int, choices=range(1, 7))
    parser.add_argument("--owner", required=True)
    parser.add_argument("--suspect", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    label = args.urls.stem if args.urls else str(args.shard)
    baseline, candidate = [(name, Path(path)) for name, path in (args.baseline, args.candidate)]
    print(json.dumps(record(args.out, label, args.owner, args.suspect, baseline, candidate,
                            selection(args.urls, args.shard)), indent=2))


if __name__ == "__main__":
    main()
