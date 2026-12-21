"""Compare full Blitz runs on the same URLs with one pinned Ladybird run."""
import argparse
from collections import Counter, defaultdict, deque
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from compare import SAVED, outcomes, read_report
from replay_interop import status_digest
from setup import PINS

RESULTS = SAVED / "parity"
VERSION = "1.0-37be42b5a8c"
DOWNLOAD = "7eb83ae9fc71f2ff5c587b1ed3b9f8da3f11d6d411c4dc317cf5c9c6cbf8e004"
BASE = SAVED / "full/0020.json.gz"
COVERAGE = SAVED / "coverage/full.json.gz"
OMITTED = SAVED / "full/omitted.txt"
REFERENCE = RESULTS / "ladybird.txt.gz"


def blitz(path):
    return read_report(path, PINS["blitz"], PINS["wpt"])


def same_urls(before, after):
    if before.keys() != after.keys():
        raise ValueError(f"URL inventory changed. Missing {len(before.keys() - after.keys())}, "
                         f"added {len(after.keys() - before.keys())}")


def ladybird_pass(row):
    subs = row.get("subtests", [])
    if row["status"] == "PASS":
        return not subs
    return row["status"] == "OK" and bool(subs) and all(s["status"] == "PASS" for s in subs)


def import_reference(path, inventory):
    if hashlib.sha256(path.read_bytes()).hexdigest() != DOWNLOAD:
        raise ValueError("Unexpected Ladybird report hash")
    with gzip.open(path, "rb") as stream:
        report = json.load(stream)
    info = report["run_info"]
    if (info["product"], info["browser_version"], info["revision"]) != (
            "ladybird", VERSION, PINS["wpt"]):
        raise ValueError("Wrong engine or WPT revision")
    results = {}
    for row in report["results"]:
        test = row["test"].removeprefix("/")
        if test in inventory:
            if test in results:
                raise ValueError(f"Duplicate Ladybird result for {test}")
            results[test] = ladybird_pass(row)
    if results.keys() != inventory:
        raise ValueError(f"Missing {len(inventory - results.keys())} Ladybird URLs")
    passed = "".join(p + "\n" for p in sorted(results) if results[p])
    REFERENCE.write_bytes(gzip.compress(passed.encode(), mtime=0))


def save_run(name, tree, path, previous):
    """Keep changed rows in full, including duplicate subtests and their order."""
    if not re.fullmatch("[a-z][a-z0-9-]*", name) or not re.fullmatch("[a-f0-9]{40}", tree):
        raise ValueError("Expected a stage name and a Git tree")
    current = blitz(Path(path))
    same_urls(previous, current)
    delta = {p: row for p, row in current.items() if row != previous[p]}
    if name in ("coverage", "base"):
        raise ValueError(f"Reserved stage name {name}")
    target = RESULTS / (name + ".json.gz")
    with target.open("xb") as stream:
        stream.write(gzip.compress(json.dumps(delta, sort_keys=True, separators=(",", ":")).encode(),
                                   mtime=0))
    with (RESULTS / "runs.csv").open("a", newline="") as stream:
        csv.writer(stream, lineterminator="\n").writerow([name, tree, status_digest(current)])


def runs():
    previous = blitz(BASE)
    yield "0020", previous
    current = blitz(COVERAGE)
    same_urls(previous, current)
    yield "coverage", current
    with (RESULTS / "runs.csv").open() as stream:
        for row in csv.DictReader(stream):
            name = row["stage"]
            with gzip.open(RESULTS / (name + ".json.gz"), "rb") as compressed:
                delta = json.load(compressed)
            if delta.keys() - current.keys():
                raise ValueError(f"New URLs at {name}")
            current = current.copy()
            for test, (status, subs) in delta.items():
                current[test] = (status, [tuple(s) for s in subs])
            if status_digest(current) != row["digest"]:
                raise ValueError(f"Results changed at {name}")
            yield name, current


def changes(previous, current):
    same_urls(previous, current)
    for test in sorted(current):
        if previous[test] != current[test]:
            left = dict(outcomes(test, previous[test]))
            right = dict(outcomes(test, current[test]))
            for key in sorted(left.keys() | right.keys()):
                if left.get(key) != right.get(key):
                    yield (*key, left.get(key, ""), right.get(key, ""))


def area(test):
    directory = urlsplit(test).path.rpartition("/")[0]
    return "/".join(directory.split("/")[:2])


def counts(tests, passes, reference):
    left = tests & passes
    right = tests & reference
    return (len(tests), len(left), f"{len(left)/len(tests):.2%}", len(right),
            f"{len(right)/len(tests):.2%}", len(left) - len(right), len(left - right), len(right - left))


def table(current, passed, reference):
    groups = defaultdict(set)
    for test in current:
        groups[area(test)].add(test)
    for name, tests in sorted(groups.items()):
        yield [name, *counts(tests, passed, reference)]


def render(reference, omitted):
    history = ["# Blitz and Ladybird on the same WPT URLs", "",
               "| Full run | Pass | Blitz | Ladybird | Gap | Gained | Lost | Timeouts | Crashes | Skips |",
               "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    previous = None
    regressions = io.StringIO()
    writer = csv.writer(regressions, lineterminator="\n")
    writer.writerow(["stage", "test", "subtest", "instance", "before", "after"])
    for stage, current in runs():
        status = Counter(row[0] for row in current.values())
        gained = lost = 0
        if previous is not None:
            for test, sub, instance, left, right in changes(previous, current):
                if not instance:
                    gained += right == "PASS"
                    lost += left == "PASS"
                if left == "PASS" or (not instance and right in ("CRASH", "TIMEOUT", "SKIP")):
                    writer.writerow([stage, test, sub, instance, left, right])
        previous = current
        tests = current.keys()
        passes = {p for p, r in current.items() if r[0] == "PASS"}
        n, b, bp, _, lp, gap, _, _ = counts(tests, passes, reference)
        history.append(f"| {stage} | {b:,} / {n:,} | {bp} | {lp} | {gap:+,} | {gained:,} | {lost:,} | "
                       f"{status['TIMEOUT']:,} | {status['CRASH']:,} | {status['SKIP']:,} |")
    if tests & omitted or reference - (tests | omitted):
        raise ValueError("Inconsistent URL inventory")
    areas = list(table(current, passes, reference))
    ahead = sum(row[6] > 0 for row in areas)
    tied = sum(row[6] == 0 and row[2] > 0 for row in areas)
    zero = sum(row[2] == row[4] == 0 for row in areas)
    history.extend(["", f"## Latest full run ({stage})", "",
                    f"Blitz leads in {ahead} of [the {len(areas)} areas](areas.csv) and trails in "
                    f"{len(areas) - ahead - tied - zero}. Both engines have the same positive score in "
                    f"{tied} and neither passes a URL in {zero}.", "",
                    "| Sample | URLs | Blitz | Ladybird | Gap | Only Blitz | Only Ladybird |",
                    "|---|---:|---:|---:|---:|---:|---:|"])
    for label, subset in [
        ("All selected", tests | omitted), ("All reported", tests),
        ("CSS and SVG", {t for t in tests if t.startswith(("css/", "svg/"))}),
        ("Tables", {t for t in tests if t.startswith(("css/css-tables/", "css/CSS2/tables/"))}),
        *[(group, {t for t in tests if t.startswith(group + "/")}) for group in
          ("css", "svg", "html", "html/canvas")],
    ]:
        n, b, bp, l, lp, gap, bo, lo = counts(subset, passes, reference)
        history.append(f"| {label} | {n:,} | {b:,} ({bp}) | {l:,} ({lp}) | {gap:+,} | {bo:,} | {lo:,} |")
    history.extend(["", "Gains and losses are relative to the previous full run. "
                    "[Individual losses](losses.csv) include named assertions and new skips, crashes and timeouts. "
                    "See the [method and replay instructions](README.md).", ""])
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["area", "urls", "blitz", "blitz_pct", "ladybird", "ladybird_pct", "gap",
                     "blitz_only", "ladybird_only"])
    writer.writerows(areas)
    return {"progress.md": "\n".join(history), "areas.csv": output.getvalue(),
            "losses.csv": regressions.getvalue()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--import-ladybird", type=Path, help="compressed wpt.fyi report")
    options.add_argument("--add", nargs=3, metavar=("STAGE", "TREE", "REPORT"))
    options.add_argument("--check", action="store_true", help="compare with the saved tables")
    args = parser.parse_args()
    omitted = set(OMITTED.read_text().splitlines())
    if args.import_ladybird:
        import_reference(args.import_ladybird, blitz(BASE).keys() | omitted)
    if args.add:
        _, previous = deque(runs(), maxlen=1).pop()
        save_run(*args.add, previous)
    raw = gzip.decompress(REFERENCE.read_bytes())
    if hashlib.sha256(raw).hexdigest() != "d8eefc6380b2e0cfdd9e218322cc7f7658b77bf3d4c0dca21c04c12154487e7b":
        raise ValueError("Unexpected Ladybird pass list")
    reference = set(raw.decode().splitlines())
    for name, output in render(reference, omitted).items():
        path = RESULTS / name
        if args.check:
            if path.read_text() != output:
                raise ValueError(f"Stale {path}")
        else:
            path.write_text(output)
    print((RESULTS / "progress.md").read_text())


if __name__ == "__main__":
    main()
