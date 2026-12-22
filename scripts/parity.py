"""Track Blitz on a fixed WPT inventory and rank gaps by stable browser support."""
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
BROWSERS = json.loads((RESULTS / "browsers.json").read_text())
BASE = SAVED / "full/0020.json.gz"
COVERAGE = SAVED / "coverage/full.json.gz"
OMITTED = SAVED / "full/omitted.txt"


def blitz(path):
    return read_report(path, PINS["blitz"], PINS["wpt"])


def same_urls(before, after):
    if before.keys() != after.keys():
        raise ValueError(f"URL inventory changed. Missing {len(before.keys() - after.keys())}, "
                         f"added {len(after.keys() - before.keys())}")


def browser_pass(row):
    subs = row.get("subtests", [])
    if row["status"] == "PASS":
        return not subs
    return row["status"] == "OK" and bool(subs) and all(s["status"] == "PASS" for s in subs)


def import_reference(product, path, inventory):
    run = BROWSERS[product]
    raw = path.read_bytes()
    # Cloud Storage may have already decompressed the response.
    if raw.startswith(b"\x1f\x8b"):
        raw = gzip.decompress(raw)
    if hashlib.sha256(raw).hexdigest() != run["report_sha256"]:
        raise ValueError(f"Unexpected {product} report hash")
    report = json.loads(raw)
    info = report["run_info"]
    if (info["product"], info["browser_version"], info["revision"]) != (
            product, run["browser_version"], PINS["wpt"]):
        raise ValueError("Wrong engine or WPT revision")
    results = {}
    for row in report["results"]:
        test = row["test"].removeprefix("/")
        if test in inventory:
            if test in results:
                raise ValueError(f"Duplicate {product} result for {test}")
            results[test] = browser_pass(row)
    if results.keys() != inventory:
        raise ValueError(f"Missing {len(inventory - results.keys())} {product} URLs")
    passed = "".join(p + "\n" for p in sorted(results) if results[p])
    if hashlib.sha256(passed.encode()).hexdigest() != run["passes_sha256"]:
        raise ValueError(f"Unexpected {product} results")
    (RESULTS / f"{product}.txt.gz").write_bytes(gzip.compress(passed.encode(), mtime=0))


def load_reference(product):
    raw = gzip.decompress((RESULTS / f"{product}.txt.gz").read_bytes())
    if hashlib.sha256(raw).hexdigest() != BROWSERS[product]["passes_sha256"]:
        raise ValueError(f"Unexpected {product} pass list")
    return set(raw.decode().splitlines())


def work_queue(tests, passed, browsers):
    """Prefer Chrome and Safari together, then pairs with Firefox, then one engine."""
    chrome = browsers["chrome"]
    safari = browsers["safari"]
    firefox = browsers["firefox"]
    missing = set(tests) - passed
    for group in (chrome & safari & firefox, chrome & safari, (chrome | safari) & firefox,
                  chrome | safari | firefox):
        yield from sorted(missing & group)
        missing -= group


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


def batches():
    """Patch batches in replay order. Those in pending.csv have only focused runs."""
    for manifest in ("runs.csv", "pending.csv"):
        with (RESULTS / manifest).open() as stream:
            yield from (row for row in csv.DictReader(stream) if row["stage"] != "fixes")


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


def table(current, passed, browsers, common, eligible):
    groups = defaultdict(set)
    for test in current:
        groups[area(test)].add(test)
    for name, tests in sorted(groups.items()):
        shared = tests & common
        targets = tests & eligible
        hits = len(shared & passed)
        engine = len(tests & passed)
        yield [name, len(tests), engine, f"{engine/len(tests):.2%}", len(shared), hits,
               f"{hits/len(shared):.2%}" if shared else "", len(shared) - hits,
               len(targets), len(targets & passed), *(len(tests & b) for b in browsers.values())]


def score(subset, engine):
    hits = len(subset & engine)
    return f"{hits:,} / {len(subset):,} ({hits/len(subset):.2%})"


def share(subset, engine):
    hits = len(subset & engine)
    return f"{hits:,} ({hits/len(subset):.2%})"


def samples(name, rows, passed, browsers):
    """Show the engine beside every reference browser on the same URLs."""
    lines = [f"| Sample | URLs | {name} | " + " | ".join(p.capitalize() for p in browsers) + " |",
             "|---|---:|" + "---:|" * (len(browsers) + 1)]
    for label, subset in rows:
        cells = [share(subset, engine) for engine in (passed, *browsers.values())]
        lines.append(f"| {label} | {len(subset):,} | " + " | ".join(cells) + " |")
    return lines


def render(browsers, omitted, queue=None):
    common = browsers["chrome"] & browsers["safari"]
    eligible = browsers["chrome"] | browsers["safari"] | browsers["firefox"]
    history = ["# Blitz WPT support", "",
               "The priority column counts URLs both Chrome Stable and Safari Stable pass. "
               "The broader target includes every URL that at least one of Chrome, Safari or Firefox passes. "
               "Each percentage is the fraction of that set Blitz passes.", "",
               "| Full run | Priority | Broader target | All reported | Gained | Lost | "
               "Timeouts | Crashes | Skips |",
               "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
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
        history.append(f"| {stage} | {score(tests & common, passes)} | {score(tests & eligible, passes)} | "
                       f"{score(tests, passes)} | {gained:,} | {lost:,} | "
                       f"{status['TIMEOUT']:,} | {status['CRASH']:,} | {status['SKIP']:,} |")
    if tests & omitted or any(p - (tests | omitted) for p in browsers.values()):
        raise ValueError("Inconsistent URL inventory")
    if queue:
        queue.write_text("".join(t + "\n" for t in work_queue(tests, passes, browsers)))
    areas = list(table(current, passes, browsers, common, eligible))
    history.extend(["", f"## Latest full run ({stage})", "",
                    "Each column counts that engine’s passes on the same URLs. "
                    f"The [{len(areas)} areas](areas.csv) include the same browser counts.", "",
                    *samples("Blitz", [
                        ("Chrome and Safari", tests & common),
                        ("All three stable browsers", tests & common & browsers["firefox"]),
                        ("Any stable browser", tests & eligible),
                        ("All selected", tests | omitted), ("All reported", tests),
                        ("CSS and SVG", {t for t in tests if t.startswith(("css/", "svg/"))}),
                        ("Tables", {t for t in tests if t.startswith(("css/css-tables/", "css/CSS2/tables/"))}),
                        *[(group, {t for t in tests if t.startswith(group + "/")}) for group in
                          ("css", "svg", "html", "html/canvas")],
                    ], passes, browsers)])
    history.extend(["", "Gains and losses are relative to the previous full run. "
                    "[Individual losses](losses.csv) include named assertions and new skips, crashes and timeouts. "
                    "See the [method and replay instructions](README.md).", ""])
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["area", "urls", "blitz", "blitz_pct", "priority", "priority_blitz", "priority_pct",
                     "priority_remaining", "eligible", "eligible_blitz", *browsers])
    writer.writerows(areas)
    return {"progress.md": "\n".join(history), "areas.csv": output.getvalue(),
            "losses.csv": regressions.getvalue()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--import-browser", nargs=2, metavar=("PRODUCT", "REPORT"))
    parser.add_argument("--queue", type=Path, help="write eligible failing URLs in priority order")
    options.add_argument("--add", nargs=3, metavar=("STAGE", "TREE", "REPORT"))
    options.add_argument("--check", action="store_true", help="compare with the saved tables")
    args = parser.parse_args()
    omitted = set(OMITTED.read_text().splitlines())
    if args.import_browser:
        product, path = args.import_browser
        if product not in BROWSERS:
            parser.error(f"Unknown product {product}")
        import_reference(product, Path(path), blitz(BASE).keys() | omitted)
    if args.add:
        _, previous = deque(runs(), maxlen=1).pop()
        save_run(*args.add, previous)
    browsers = {name: load_reference(name) for name in BROWSERS}
    for name, output in render(browsers, omitted, args.queue).items():
        path = RESULTS / name
        if args.check:
            if path.read_text() != output:
                raise ValueError(f"Stale {path}")
        else:
            path.write_text(output)
    print((RESULTS / "progress.md").read_text())


if __name__ == "__main__":
    main()
