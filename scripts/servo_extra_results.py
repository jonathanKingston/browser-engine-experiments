"""Save and compare runs of the suites outside the shared WPT inventory.

A result file has one row per page and one column per browser. Each cell lists
that browser's runs in order, as status, passed assertions and all assertions:
"OK 9/9;TIMEOUT 3/4". The first run covers every page. Later runs repeat some.
"""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import io
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from servo_score import DATA, url_status

EXTRA = DATA / "results/extra"
BAD = ("TIMEOUT", "CRASH")


def group(url):
    """The suite's own top folders, or the first two parts of a WebGPU query."""
    parts = urlsplit(url)
    if match := re.match(r"q=webgpu:([^,:]+,[^,:]+)", unquote(parts.query)):
        return match[1]
    return "/".join(parts.path.split("/")[2:4])


def read(paths):
    """Return each page's status and assertions from one run's reports."""
    rows = {}
    for path in paths:
        for row in json.loads(Path(path).read_bytes())["results"]:
            if row["test"] in rows:
                raise ValueError(f"Duplicate result for {row['test']}")
            subs = [(s["name"], s["status"]) for s in row.get("subtests", [])]
            rows[row["test"]] = url_status(row), row["status"], subs
    if not rows:
        raise ValueError("Empty run")
    return rows


def cell(row):
    _, status, subs = row
    return f"{status} {sum(s == 'PASS' for _, s in subs)}/{len(subs)}"


def parse(value):
    """Split a cell into (passed the page, status, passed, total) for each run."""
    runs = []
    for run in value.split(";") if value else []:
        status, _, counts = run.partition(" ")
        passed, total = map(int, counts.split("/"))
        # The same rule as the main score: no assertions is not a pass.
        runs.append((status == "OK" and 0 < total == passed, status, passed, total))
    return runs


def save(path, runs):
    """Write {browser: [reports of the full run, reports of a repeat, ...]}."""
    loaded = {name: [read(run) for run in repeats] for name, repeats in runs.items()}
    pages = {name: set(repeats[0]) for name, repeats in loaded.items()}
    first = next(iter(pages.values()))
    for name, repeats in loaded.items():
        if pages[name] != first:
            raise ValueError(f"{name} ran different pages")
        for repeat in repeats[1:]:
            if repeat.keys() - first:
                raise ValueError(f"A repeat of {name} has pages the full run lacks")
    out = io.StringIO()
    writer = csv.writer(out, delimiter="\t", lineterminator="\n")
    writer.writerow(["url", *loaded])
    for url in sorted(first):
        writer.writerow([url, *(";".join(cell(run[url]) for run in repeats if url in run)
                                for repeats in loaded.values())])
    Path(path).write_bytes(gzip.compress(out.getvalue().encode(), mtime=0))


def load(path):
    raw = gzip.decompress(Path(path).read_bytes()).decode()
    return list(csv.DictReader(io.StringIO(raw), delimiter="\t"))


def verdict(value):
    """pass or fail when every run agrees, otherwise mixed."""
    results = {run[0] for run in parse(value)}
    return "mixed" if len(results) > 1 else "pass" if results == {True} else "fail"


def table(rows, names):
    """Pages passed in the first run, by group, then assertions, timeouts and crashes."""
    groups = defaultdict(list)
    for row in rows:
        groups[group(row["url"])].append(row)
    lines = ["| Group | Pages | " + " | ".join(names) + " |", "|---|---:|" + "---:|" * len(names)]

    def line(label, chosen):
        cells = []
        for name in names:
            runs = [parse(row[name])[0] for row in chosen]
            bad = Counter(run[1] for run in runs)
            text = f"{sum(run[0] for run in runs):,}"
            notes = [f"{bad[key]} {word}" for key, word in zip(BAD, ("timed out", "crashed")) if bad[key]]
            cells.append(text + (f" ({', '.join(notes)})" if notes else ""))
        lines.append(f"| {label} | {len(chosen):,} | " + " | ".join(cells) + " |")

    for name in sorted(groups):
        line(f"`{name}`", groups[name])
    line("**All pages**", rows)
    totals = []
    for name in names:
        runs = [parse(row[name])[0] for row in rows]
        totals.append(f"{sum(r[2] for r in runs):,} / {sum(r[3] for r in runs):,}")
    lines.append("| **Assertions** | | " + " | ".join(totals) + " |")
    return "\n".join(lines)


def changed(rows, before, after):
    """Pages whose verdict differs, leaving out pages that gave mixed results."""
    gained, lost, mixed = [], [], []
    for row in rows:
        pair = verdict(row[before]), verdict(row[after])
        if "mixed" in pair:
            mixed.append(row["url"])
        elif pair == ("fail", "pass"):
            gained.append(row["url"])
        elif pair == ("pass", "fail"):
            lost.append(row["url"])
    return gained, lost, mixed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", help="name under servo/results/extra")
    group_ = parser.add_mutually_exclusive_group(required=True)
    group_.add_argument("--save", action="append", metavar="NAME=REPORT[,REPORT...][;REPEAT...]")
    group_.add_argument("--table", nargs="+", metavar="NAME")
    group_.add_argument("--changed", nargs=2, metavar=("BEFORE", "AFTER"))
    group_.add_argument("--failing", nargs="+", metavar="NAME",
                        help="URLs that any of these browsers failed in any run, for a repeat")
    args = parser.parse_args()
    path = EXTRA / f"{args.suite}.tsv.gz"
    if args.save:
        runs = {}
        for item in args.save:
            name, _, value = item.partition("=")
            runs[name] = [repeat.split(",") for repeat in value.split(";")]
        path.parent.mkdir(parents=True, exist_ok=True)
        save(path, runs)
        return
    rows = load(path)
    if args.table:
        print(table(rows, args.table))
    elif args.failing:
        for row in rows:
            if any(verdict(row[name]) != "pass" for name in args.failing):
                print(row["url"])
    else:
        for label, urls in zip(("gained", "lost", "mixed"), changed(rows, *args.changed)):
            for url in urls:
                print(label, url, sep="\t")


if __name__ == "__main__":
    main()
