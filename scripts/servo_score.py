"""Compare Servo and Ladybird on the same WPT URLs, including every skip."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import io
import json
import lzma
from pathlib import Path

from parity import browser_pass, same_urls, score, table, work_queue
from setup import ROOT

DATA = ROOT / "servo"
RESULTS = DATA / "results"
PINS = json.loads((DATA / "pins.json").read_text())
BROWSERS = json.loads((RESULTS / "browsers.json").read_text())
REFERENCE = RESULTS / "reference.tsv.gz"
FULL = RESULTS / "full"
PRODUCTS = ("chrome", "safari", "firefox", "ladybird")


def url_status(row):
    if browser_pass(row):
        return "PASS"
    # A PASS with failing or incomplete subtests cannot earn a URL pass.
    return "FAIL" if row["status"] == "PASS" else row["status"]


def check_inventory(tests):
    urls = "".join("/" + test + "\n" for test in sorted(tests))
    if hashlib.sha256(urls.encode()).hexdigest() != PINS["inventory_sha256"]:
        raise ValueError("URL inventory differs from the pinned wptrunner manifest")


def report_rows(path, product):
    run = BROWSERS[product]
    raw = path.read_bytes()
    if raw.startswith(b"\x1f\x8b"):
        raw = gzip.decompress(raw)
    if hashlib.sha256(raw).hexdigest() != run["report_sha256"]:
        raise ValueError(f"Unexpected {product} report hash")
    report = json.loads(raw)
    info = report["run_info"]
    if (info["product"], info["browser_version"], info["revision"]) != (
            product, run["browser_version"], PINS["wpt"]):
        raise ValueError(f"Wrong engine or WPT revision in {path}")
    return report["results"]


def statuses(rows):
    result = {}
    for row in rows:
        test = row["test"].removeprefix("/")
        if test in result:
            raise ValueError(f"Duplicate result for {test}")
        result[test] = url_status(row)
    return result


def build_reference(directory):
    """Retain all Servo URLs. Chrome and Firefox also run extra variants."""
    servo = statuses(report_rows(directory / "servo.json", "servo"))
    check_inventory(servo)
    browsers = {}
    for product in PRODUCTS:
        rows = statuses(report_rows(directory / (product + ".json"), product))
        if product == "ladybird":
            same_urls(servo, rows)
        missing = servo.keys() - rows.keys()
        if missing:
            raise ValueError(f"Missing {len(missing)} {product} URLs")
        browsers[product] = {t for t in servo if rows[t] == "PASS"}

    out = io.StringIO()
    writer = csv.writer(out, delimiter="\t", lineterminator="\n")
    writer.writerow(["url", "servo", *PRODUCTS])
    for test in sorted(servo):
        writer.writerow([test, servo[test], *(int(test in browsers[p]) for p in PRODUCTS)])
    return out.getvalue().encode()


def reference():
    raw = gzip.decompress(REFERENCE.read_bytes())
    if hashlib.sha256(raw).hexdigest() != PINS["reference_sha256"]:
        raise ValueError("Reference results changed")
    reader = csv.reader(io.StringIO(raw.decode()), delimiter="\t")
    if next(reader) != ["url", "servo", *PRODUCTS]:
        raise ValueError("Unexpected reference columns")
    servo = {}
    browsers = {product: set() for product in PRODUCTS}
    for test, status, *passes in reader:
        if test in servo:
            raise ValueError(f"Duplicate URL {test}")
        servo[test] = status
        if len(passes) != len(PRODUCTS):
            raise ValueError(f"Missing or extra browser at {test}")
        for product, passed in zip(PRODUCTS, passes):
            if passed == "1":
                browsers[product].add(test)
            elif passed != "0":
                raise ValueError(f"Invalid pass flag for {test}")
    check_inventory(servo)
    return servo, browsers


def source_pins():
    return {"base": {repo: PINS[repo] for repo in ("servo", "stylo")},
            **{stage["name"]: stage["trees"] for stage in PINS["patches"]}}


def local_runs(directory=FULL):
    """Rebuild full runs in patch order. Only changed rows are stored after base."""
    sources = source_pins()
    stages = list(sources)
    previous = {}
    parent = None
    platform = None
    entries = json.loads((directory / "runs.json").read_text())
    if not entries:
        raise ValueError("Missing local base run")
    for entry in entries:
        name = entry["stage"]
        if name not in sources or (parent is None and name != "base"):
            raise ValueError(f"Invalid full run stage {name}")
        if parent and stages.index(name) <= stages.index(parent["stage"]):
            raise ValueError(f"Out-of-order full run {name}")
        raw = lzma.decompress((directory / (name + ".json.xz")).read_bytes())
        if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
            raise ValueError(f"Unexpected full report hash for {name}")
        data = json.loads(raw)
        del raw
        if (data["wpt"], data["stage"], data["sources"], data["parent"]) != (
                PINS["wpt"], name, sources[name], parent):
            raise ValueError(f"Unexpected revision, sources or parent for {name}")
        if parent and data["platform"] != platform:
            raise ValueError("Different platforms in full runs")
        platform = data["platform"]
        rows = data["rows"]
        if parent:
            if rows.keys() - previous.keys():
                raise ValueError(f"New URLs in full run {name}")
            rows = {**previous, **rows}
        else:
            check_inventory(rows)
        yield entry, platform, rows
        previous = rows
        parent = entry


def full_scores(nightly):
    runs = [("Servo nightly", nightly)]
    for entry, _, rows in local_runs():
        name = entry["stage"]
        runs.append((f"Local [{name}](full/{name}.json.xz)", {t: row[0] for t, row in rows.items()}))
    return runs


def targets(browsers):
    chrome = browsers["chrome"]
    safari = browsers["safari"]
    return chrome & safari, chrome | safari | browsers["firefox"]


def passing(results):
    return {test for test, status in results.items() if status == "PASS"}


def render(runs, browsers):
    priority, broader = targets(browsers)
    ladybird = browsers["ladybird"]
    tests = set(runs[0][1])
    lines = [
        "# Servo WPT support", "",
        f"Every full run uses the same {len(tests):,} URLs at "
        f"[WPT {PINS['wpt'][:10]}](https://github.com/web-platform-tests/wpt/tree/{PINS['wpt']}). "
        "Priority covers URLs that Chrome Stable and Safari Stable both pass. "
        "The broader target includes every URL passed by Chrome, Safari or Firefox Stable.", "",
        "| Full run | Priority | Broader target | All URLs | Gap to Ladybird | Timeouts | Crashes | Skips |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
        f"| Ladybird | {score(priority, ladybird)} | {score(broader, ladybird)} | "
        f"{score(tests, ladybird)} | — | — | — | — |",
    ]
    for name, results in runs:
        same_urls(runs[0][1], results)
        passed = passing(results)
        counts = Counter(results.values())
        lines.append(f"| {name} | {score(priority, passed)} | {score(broader, passed)} | "
                     f"{score(tests, passed)} | {len(passed)-len(ladybird):+,} | "
                     f"{counts['TIMEOUT']:,} | {counts['CRASH']:,} | {counts['SKIP']:,} |")

    gap = len(ladybird) - len(passed)
    lead = (f"Servo needs **{gap + 1:,}** more net passes to lead." if gap >= 0
            else f"Servo leads by **{-gap:,}** URLs.")
    lines += [
        "", f"## {name}", "",
        f"Servo passes {len(passed - ladybird):,} URLs that Ladybird misses. "
        f"Ladybird passes {len(ladybird - passed):,} that Servo misses. "
        f"{lead}", "",
        f"Of the {len(priority - passed):,} priority gaps, "
        f"{len((priority - passed) & ladybird):,} also pass in Ladybird. "
        "See [scores by area](areas.csv) and [reproduction instructions](../README.md).", "",
        "## Local runs", "",
        "Local runs use macOS arm64 with Servo’s experimental WPT options and dummy media. "
        "Base is the unpatched local build. Compare local stages to that build. The public runs use "
        "different platforms and builds. The [run index](full/runs.json) pins each compressed report "
        "by its uncompressed SHA-256. Each report preserves assertion names, order and duplicates.", "",
        "## Public runs", "",
        "The public Servo result and Ladybird comparison come from wpt.fyi. "
        "The [report pins](browsers.json) include the OS, download URL and uncompressed SHA-256 for each browser.", "",
    ]
    for product, run in BROWSERS.items():
        lines.append(f"- [{product} {run['browser_version']}](https://wpt.fyi/results/?run_id={run['id']}) "
                     f"on {run['os_name']} {run['os_version']}")
    areas = io.StringIO()
    writer = csv.writer(areas, lineterminator="\n")
    writer.writerow(["area", "urls", "servo", "servo_pct", "ladybird", "ladybird_pct", "gap",
                     "servo_only", "ladybird_only", "priority", "priority_pass", "priority_pct",
                     "priority_gaps", "broader", "broader_pass", "broader_ladybird"])
    writer.writerows(table(tests, passed, ladybird, priority, broader))
    return {"progress.md": "\n".join(lines) + "\n", "areas.csv": areas.getvalue()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--import-reports", type=Path, metavar="DIR")
    group.add_argument("--check", action="store_true")
    group.add_argument("--queue", action="store_true", help="print an include-file in priority order")
    args = parser.parse_args()
    if args.import_reports:
        raw = build_reference(args.import_reports)
        if hashlib.sha256(raw).hexdigest() != PINS["reference_sha256"]:
            raise ValueError("Unexpected reference results")
        REFERENCE.write_bytes(gzip.compress(raw, mtime=0))
    servo, browsers = reference()
    runs = full_scores(servo)
    if args.queue:
        current = runs[-1][1]
        for test in work_queue(current, passing(current), browsers):
            print("/" + test)
        return
    for filename, contents in render(runs, browsers).items():
        path = RESULTS / filename
        if args.check:
            if path.read_text() != contents:
                raise ValueError(f"Stale {path}")
        else:
            path.write_text(contents)


if __name__ == "__main__":
    main()
