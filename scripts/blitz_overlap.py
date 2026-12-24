"""Track the original Blitz passes shared by both Chrome and Safari that Servo missed."""
import argparse
from collections import defaultdict
import csv
import gzip
import json

from parity import COVERAGE, area, blitz, same_urls, score
from replay_interop import status_digest
from servo_results import comparisons, load_pair
from servo_score import FULL, PINS, RESULTS, focused_stages, local_runs, passing, reference, targets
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


def observations(urls, nightly, through=None):
    """Use complete runs through the selected build, then only newer focused pairs."""
    stages = {"base": 0, **{step["name"]: i for i, step in enumerate(PINS["patches"], 1)}}
    start = stages[STAGE]
    end = stages[through] if through else len(PINS["patches"])
    # A full run supersedes any earlier estimates, including focused results
    # from that same build. Keep completed runs as comparable checkpoints.
    for entry, _, rows in local_runs():
        name = entry["stage"]
        if stages[name] > end:
            break
        if stages[name] > start:
            yield name, {url: rows[url][0] for url in urls}
            start = stages[name]
        if start == end:
            return
    for previous, group in comparisons(focused_stages()):
        step = group[-1]
        if start < stages[step["name"]] <= end:
            _, rows = load_pair(previous, step, nightly)
            touched = urls & rows.keys()
            if touched:
                yield step["name"], {url: rows[url][0] for url in touched}


def progress(results, nightly, through=None):
    """Track gains and losses against the preceding observation of each URL."""
    current = results.copy()
    history = []
    urls = set(current)
    for name, measured in observations(urls, nightly, through):
        old = passing(current)
        current.update(measured)
        new = passing(current)
        history.append((name, len(measured), len(new - old), len(old - new), score(urls, new)))
    return current, history


def report_through():
    """Return the newest full run. The saved report ends there, so the next full run makes it stale."""
    return json.loads((FULL / "runs.json").read_text())[-1]["stage"]


def render(gaps, before, results, browsers, nightly, through=None):
    current, history = progress(results, nightly, through)
    old = passing(before)
    verified = passing(results)
    new = passing(current)
    urls = set(results)
    complete, complete_score = STAGE, score(urls, verified)
    for name, tested, _, _, measured in history:
        if tested == len(urls):
            complete, complete_score = name, measured
    areas = defaultdict(set)
    for url in urls:
        areas[area(url)].add(url)
    lines = [
        "# Servo progress on shared Blitz passes", "",
        f"The [Blitz coverage run](coverage/full.json.gz) passed {gaps:,} URLs that "
        f"[Servo nightly](../../servo/results/reference.tsv.gz) missed on WPT `{PINS['wpt'][:10]}`. "
        f"Chrome Stable and Safari Stable both passed {len(urls):,} of these. "
        "Each query variant counts separately. This selection favors Blitz by design.", "",
        f"Servo passed **{complete_score}** at `{complete}`, the latest build to test the whole selection. "
        "The [run history](../../servo/README.md#blitz-overlap) "
        "covers changes to the Servo revision, workers and test order. "
        "See [full-suite scores](../../servo/results/progress.md) for overall support.", "",
        "## Complete runs and subsequent focused tests", "",
        "The [original comparison](../../servo/results/blitz-overlap.csv) is the starting point. "
        "Each complete run replaces earlier focused estimates. "
        "Gains and losses count changes in full URL passes. A row testing fewer than "
        f"{len(urls):,} URLs combines builds, so its total is provisional.", "",
        "| Build | Tested | Gained | Lost | Passing in selection |",
        "|---|---:|---:|---:|---:|",
        f"| `{STAGE}` | {len(urls):,} | — | — | {score(urls, verified)} |",
    ]
    for stage, tested, gained, lost, total in history:
        lines.append(f"| `{stage}` | {tested:,} | {gained:,} | {lost:,} | {total} |")
    lines += [
        "", "## Remaining by area", "",
        f"The last observation of each URL leaves **{len(urls - new):,} remaining**. "
        "The last column counts those where Firefox Stable also passes.", "",
        f"| Area | `{BASE}` | `{STAGE}` | Last observed | Remaining | Also Firefox |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    ordered = sorted(areas.items(), key=lambda item: (-len(item[1] - new), item[0]))
    for name, tests in [("All", urls), *ordered]:
        pending = tests - new
        lines.append(f"| {name} | {score(tests, old)} | {score(tests, verified)} | {score(tests, new)} | "
                     f"{len(pending):,} | "
                     f"{len(pending & browsers['firefox']):,} |")
    lines += ["", "## Reproduce", "",
              "Run `python3 scripts/blitz_overlap.py --check` to verify this table against the "
              f"[paired results](../../servo/results/batches/{BASE}-{STAGE}.json.gz), "
              "[complete runs](../../servo/results/full) and [focused runs](../../servo/results/focused). "
              f"Use `--urls` for the complete selection or `--queue` for gaps at `{STAGE}`. "
              "Add `--area css/css-text` to narrow either list.", "",
              "Use `--latest` to print the table with newer full runs and subsequent verified focused pairs. "
              "Use `--queue --latest` for the corresponding URLs.", ""]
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
    if args.latest and (args.check or args.urls):
        parser.error("--latest cannot be combined with --check or --urls")
    if args.area and not (args.urls or args.queue):
        parser.error("--area requires --urls or --queue")
    gaps, before, results, browsers, nightly = snapshot()
    if args.urls or args.queue:
        if args.latest:
            results, _ = progress(results, nightly)
        for url in sorted(results):
            if (args.urls or results[url] != "PASS") and (not args.area or area(url) == args.area):
                print("/" + url)
        return
    if args.latest:
        print(render(gaps, before, results, browsers, nightly, through=None), end="")
        return
    contents = render(gaps, before, results, browsers, nightly, report_through())
    if args.check:
        if REPORT.read_text() != contents:
            raise ValueError(f"Stale {REPORT}")
    else:
        REPORT.write_text(contents)


if __name__ == "__main__":
    main()
