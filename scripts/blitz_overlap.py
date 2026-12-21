"""Track the original Blitz passes shared by both Chrome and Safari that Servo missed."""
import argparse
from collections import defaultdict
import csv
import gzip
import json

from parity import COVERAGE, area, blitz, same_urls, score
from replay_interop import status_digest
from servo_results import comparisons, load_pair
from servo_score import FULL, PINS, RESULTS, local_runs, passing, reference, targets
from setup import DATA, PINS as BLITZ_PINS

REPORT = DATA / "results/servo.md"
OVERLAP = RESULTS / "blitz-overlap.csv"
BASE = "tryorder"
STAGE = "sanitizerdeclarative"


def select(report, nightly, browsers):
    if report.keys() - nightly.keys():
        raise ValueError("Blitz URLs missing from the Servo reference")
    gaps = {url for url, (status, subs) in report.items()
            if status == "PASS" and all(s == "PASS" for _, s in subs) and nightly[url] != "PASS"}
    priority, _ = targets(browsers)
    return gaps, gaps & priority


def read_overlap(rows, urls, browsers, before, after):
    if next(rows, None) != ["url", BASE, STAGE, "firefox_pass", "ladybird_pass"]:
        raise ValueError("Unexpected overlap columns")
    results = {}
    for url, left, right, firefox, ladybird in rows:
        if url in results:
            raise ValueError(f"Duplicate overlap URL {url}")
        if url not in urls:
            raise ValueError(f"Unexpected overlap URL {url}")
        flags = tuple(str(int(url in browsers[p])) for p in ("firefox", "ladybird"))
        if (left, right) != (before[url][0], after[url][0]) or (firefox, ladybird) != flags:
            raise ValueError(f"Inconsistent overlap results for {url}")
        results[url] = right
    same_urls(before, results)
    return results


def snapshot():
    if BLITZ_PINS["wpt"] != PINS["wpt"]:
        raise ValueError("Blitz and Servo use different WPT revisions")
    nightly, browsers = reference()
    gaps, urls = select(blitz(COVERAGE), nightly, browsers)
    path = RESULTS / "batches" / f"{BASE}-{STAGE}.json.gz"
    with gzip.open(path) as stream:
        data = json.load(stream)
    if data["wpt"] != PINS["wpt"] or data["stages"] != [BASE, STAGE]:
        raise ValueError("Unexpected WPT revision or overlap stages")
    before = data["before"]
    after = {**before, **data["changed"]}
    same_urls(before, after)
    if before.keys() != urls or status_digest(after) != data["after_sha256"]:
        raise ValueError("Overlap selection or results changed")
    with OVERLAP.open(newline="") as stream:
        results = read_overlap(csv.reader(stream), urls, browsers, before, after)
    return len(gaps), {url: row[0] for url, row in before.items()}, results, browsers, nightly


def latest(results, nightly):
    """Start from the newest complete measurement, then use later verified pairs."""
    stages = {"base": 0, **{step["name"]: i for i, step in enumerate(PINS["patches"], 1)}}
    start = stages[STAGE]
    current = results.copy()
    # Most focused checks need no decompression of the full suite.
    last = json.loads((FULL / "runs.json").read_text())[-1]["stage"]
    if stages[last] > start:
        for entry, _, rows in local_runs():
            if entry["stage"] == last:
                current = {url: rows[url][0] for url in current}
        start = stages[last]
    for previous, group in comparisons(PINS["patches"]):
        end = group[-1]
        if stages[end["name"]] > start:
            _, rows = load_pair(previous, end, nightly)
            for url in current.keys() & rows.keys():
                current[url] = rows[url][0]
    return current


def render(gaps, before, results, browsers):
    old = passing(before)
    new = passing(results)
    urls = set(results)
    areas = defaultdict(set)
    for url in urls:
        areas[area(url)].add(url)
    lines = [
        "# Servo progress on shared Blitz passes", "",
        f"The [Blitz coverage run](coverage/full.json.gz) passed {gaps:,} URLs that "
        f"[Servo nightly](../../servo/results/reference.tsv.gz) missed on WPT `{PINS['wpt'][:10]}`. "
        f"Chrome Stable and Safari Stable both passed {len(urls):,} of these. "
        "Each query variant counts separately. This selection favors Blitz by design.", "",
        f"Servo passed **{score(urls, new)}** on the [complete selection](../../servo/results/blitz-overlap.csv). "
        f"**{len(urls - new):,} remain**. The [run history](../../servo/README.md#blitz-overlap) "
        "covers changes to the Servo revision, workers and test order. "
        "See [full-suite scores](../../servo/results/progress.md) for overall support.", "",
        "Gains and losses compare the earlier full run and the focused rerun. "
        "The last column counts remaining URLs where Firefox Stable also passes.", "",
        f"| Area | `{BASE}` | `{STAGE}` | Gained | Lost | Remaining | Also Firefox |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    ordered = sorted(areas.items(), key=lambda item: (-len(item[1] - new), item[0]))
    for name, tests in [("All", urls), *ordered]:
        pending = tests - new
        lines.append(f"| {name} | {score(tests, old)} | {score(tests, new)} | "
                     f"{len((tests & new) - old):,} | {len((tests & old) - new):,} | "
                     f"{len(pending):,} | {len(pending & browsers['firefox']):,} |")
    lines += ["", "## Reproduce", "",
              "Run `python3 scripts/blitz_overlap.py --check` to verify this table against the "
              f"[paired results](../../servo/results/batches/{BASE}-{STAGE}.json.gz). "
              "Use `--urls` for the complete selection or `--queue` for remaining URLs. "
              "Add `--area css/css-text` to narrow either list.", "",
              "Use `--queue --latest` to include newer full runs and subsequent verified focused pairs. "
              "That list combines builds and remains provisional until a complete rerun.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--urls", action="store_true")
    mode.add_argument("--queue", action="store_true")
    parser.add_argument("--latest", action="store_true")
    parser.add_argument("--area")
    args = parser.parse_args()
    if args.latest and not args.queue:
        parser.error("--latest requires --queue")
    if args.area and not (args.urls or args.queue):
        parser.error("--area requires --urls or --queue")
    gaps, before, results, browsers, nightly = snapshot()
    if args.urls or args.queue:
        if args.latest:
            results = latest(results, nightly)
        for url in sorted(results):
            if (args.urls or results[url] != "PASS") and (not args.area or area(url) == args.area):
                print("/" + url)
        return
    contents = render(gaps, before, results, browsers)
    if args.check:
        if REPORT.read_text() != contents:
            raise ValueError(f"Stale {REPORT}")
    else:
        REPORT.write_text(contents)


if __name__ == "__main__":
    main()
