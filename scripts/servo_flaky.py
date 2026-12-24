"""Measure how many WPT pages change their result between runs of one browser build.

--sample prints pages to run, --save keeps repeated runs of them, and --summary prints the rates.
The sample ignores results and areas. A larger one contains every page of a smaller one.

--save-peer keeps the same counts for wpt.fyi reports of one browser version. Those runs use
different WPT revisions, so --changed names a list of the files that differ, and pages beside
them are left out.
"""
import argparse
from collections import Counter
import hashlib
from itertools import combinations
import json
from math import sqrt
from pathlib import Path

from parity import same_urls
from servo_results import read
from servo_score import PINS, RESULTS, reference, source_pins, url_status

SAVED = RESULTS / "flaky"
# 42% of the pages. They only run JavaScript, so few depend on timing.
TEST262 = "third_party/test262/"
SHARED = ("resources", "support", "reference", "references")


def sample(tests, size):
    """Pick pages by the hash of their URL, so that anyone gets the same ones."""
    if not 0 < size <= len(tests):
        raise ValueError(f"Pick between 1 and {len(tests)} pages")
    return sorted(sorted(tests, key=lambda test: hashlib.sha256(test.encode()).digest())[:size])


def interval(found, size):
    """Return the 95% Wilson interval of a share, which also holds for few or no pages."""
    z = 1.96
    share = found / size
    middle = share + z * z / (2 * size)
    spread = z * sqrt(share * (1 - share) / size + z * z / (4 * size * size))
    return tuple(max(0, min(1, (middle + side * spread) / (1 + z * z / size))) for side in (-1, 1))


def compare(runs):
    """Return the statuses of each page that changes, and the pages where only an assertion does."""
    if len(runs) < 2:
        raise ValueError("Run the pages at least twice")
    for run in runs[1:]:
        same_urls(runs[0], run)
    pages, assertions = {}, []
    for test in sorted(runs[0]):
        rows = [run[test] for run in runs]
        statuses = [row[0] for row in rows]
        if len(set(statuses)) > 1:
            pages[test] = statuses
        elif any(row != rows[0] for row in rows):
            assertions.append(test)
    return pages, assertions


def counts(runs):
    pages, assertions = compare(runs)
    return {"sample": len(runs[0]), "test262": sum(test.startswith(TEST262) for test in runs[0]),
            "runs": len(runs),
            "statuses": [dict(sorted(Counter(row[0] for row in run.values()).items())) for run in runs],
            "pages": pages, "assertions": assertions}


def record(stage, runs, platform, tests):
    if set(runs[0]) != set(sample(tests, len(runs[0]))):
        raise ValueError("The reports don't hold the pages that --sample prints")
    return {"build": stage, "sources": source_pins()[stage], "wpt": PINS["wpt"], "platform": platform,
            **counts(runs)}


def read_peer(path):
    """Read a wpt.fyi report. Its assertions are only compared, so keep a digest of them."""
    report = json.loads(path.read_bytes())
    rows = {}
    for row in report["results"]:
        subs = repr([(sub["name"], sub["status"]) for sub in row.get("subtests", [])])
        rows[row["test"].removeprefix("/")] = [url_status(row), hashlib.sha256(subs.encode()).digest()]
    info = report["run_info"]
    return rows, info["revision"], {key: info[key] for key in ("product", "browser_version", "os", "os_version")}


def affected(changed):
    """Return the directories whose pages a change to WPT can reach directly."""
    found = set()
    for name in changed:
        parts = name.split("/")[:-1]
        found.add("/".join(parts))
        for index, part in enumerate(parts):
            if part in SHARED:
                found.add("/".join(parts[:index]))
                break
    return found


def record_peer(runs, revisions, browser, changed):
    """Compare the pages that every run has, except those beside a changed file."""
    skip = affected(changed)
    common = set.intersection(*map(set, runs))
    kept = {test for test in common if test.split("?")[0].rpartition("/")[0] not in skip}
    return {"build": f"{browser['product']} {browser['browser_version']}", "browser": browser,
            "revisions": revisions, "skipped": len(common) - len(kept),
            **counts([{test: run[test] for test in kept} for run in runs])}


def rates(data):
    """Count pages that ever changed, and the average number that differ between two runs."""
    pairs = list(combinations(range(data["runs"]), 2))
    apart = sum(statuses[a] != statuses[b] for statuses in data["pages"].values() for a, b in pairs)
    return len(data["pages"]), apart / len(pairs)


def load(directory=SAVED):
    return [json.loads(path.read_text()) for path in sorted(directory.glob("*.json"))]


def store(name, data):
    SAVED.mkdir(exist_ok=True)
    with (SAVED / f"{name}.json").open("x") as stream:
        stream.write(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    print(summary([data]))


def summary(saved):
    lines = ["| Build | Pages | Runs | Changed | 95% interval | Without test262 | Two runs differ | "
             "Passed in some runs | Only an assertion changed |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for data in saved:
        size = data["sample"]
        changed, apart = rates(data)
        low, high = interval(changed, size)
        others = sum(not test.startswith(TEST262) for test in data["pages"])
        passed = sum("PASS" in statuses for statuses in data["pages"].values())
        lines.append(f"| `{data['build']}` | {size:,} | {data['runs']} | {changed} ({changed / size:.3%}) | "
                     f"{low:.3%}–{high:.3%} | {others} of {size - data['test262']:,} "
                     f"({others / (size - data['test262']):.3%}) | {apart / size:.3%} | {passed} | {len(data['assertions'])} |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--sample", type=int, metavar="PAGES")
    group.add_argument("--save", metavar="STAGE")
    group.add_argument("--save-peer", metavar="NAME", help="save wpt.fyi reports of one browser version")
    group.add_argument("--summary", action="store_true")
    group.add_argument("--changes", action="store_true", help="print each page that changed, with its statuses")
    parser.add_argument("--changed", type=Path, help="files that differ between the WPT revisions of --save-peer")
    parser.add_argument("reports", nargs="*", type=Path, help="one report for each run")
    args = parser.parse_args()
    if bool(args.save or args.save_peer) != bool(args.reports):
        parser.error("Pass reports with --save or --save-peer")
    if bool(args.save_peer) != bool(args.changed):
        parser.error("--save-peer and --changed go together")
    if args.sample:
        print(*("/" + test for test in sample(reference()[0], args.sample)), sep="\n")
    elif args.save:
        found = [read([path], args.save) for path in args.reports]
        if any(platform != found[0][1] for _, platform in found):
            raise ValueError("Different platforms between the runs")
        store(args.save, record(args.save, [rows for rows, _ in found], found[0][1], reference()[0]))
    elif args.save_peer:
        runs, revisions, browsers = zip(*map(read_peer, args.reports))
        if any(browser != browsers[0] for browser in browsers):
            raise ValueError("Different browsers or platforms between the runs")
        changed = args.changed.read_text().splitlines()
        store(args.save_peer, record_peer(runs, list(revisions), browsers[0], changed))
    elif args.summary:
        print(summary(load()))
    else:
        for data in load():
            for test, statuses in data["pages"].items():
                print(data["build"], "/" + test, *statuses)


if __name__ == "__main__":
    main()
