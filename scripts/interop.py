"""Find Blitz WPT gaps that at least two other browsers pass in full."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from compare import SAVED, outcomes, read_report
from setup import CACHE, PINS, check_wpt

DATA = SAVED / "interop"
BROWSERS = ("chrome", "firefox", "servo", "ladybird")
HTML5LIB = "html/syntax/parsing/html5lib_"


def full_pass(row):
    subs = row.get("subtests", [])
    if row["status"] == "PASS":
        return not subs
    return row["status"] == "OK" and bool(subs) and all(s["status"] == "PASS" for s in subs)


def named_keys(subtests):
    # Use the same repeated-name convention as compare.py, within one URL.
    return {(name, i) for (_, name, i), _ in outcomes("", ("", subtests)) if i}


def browser_passes(folder, run, inventory):
    browser = run["browser_name"]
    path = folder / (browser + ".raw.gz")
    if hashlib.sha256(path.read_bytes()).hexdigest() != run["sha256"]:
        raise ValueError(f"Wrong download for {browser}")
    with gzip.open(path, "rb") as stream:
        report = json.load(stream)
    info = report["run_info"]
    if (info["product"], info["browser_version"], info["revision"]) != (
            browser, run["browser_version"], PINS["wpt"]):
        raise ValueError(f"Wrong product, build or WPT revision in {path}")
    seen = set()
    passed = {}
    for row in report["results"]:
        test = row["test"].removeprefix("/")
        if test not in inventory:
            continue
        if test in seen:
            raise ValueError(f"Duplicate {browser} result for {test}")
        seen.add(test)
        if full_pass(row):
            subs = [(s["name"], s["status"]) for s in row.get("subtests", [])]
            passed[test] = named_keys(subs)
    if len(seen) != len(inventory):
        raise ValueError(f"Incomplete {browser} report, missing {len(inventory) - len(seen)} URLs")
    return passed


def shared_results(reports, test):
    voters = [browser for browser in BROWSERS if test in reports[browser]]
    counts = Counter(key for browser in voters for key in reports[browser][test])
    return voters, {key for key, n in counts.items() if n >= 2}


def blitz_results():
    baseline = read_report(SAVED / "wpt/borders.json.gz", PINS["blitz"], PINS["wpt"])
    final = {test: {(name, i): status for (_, name, i), status in outcomes(test, row)}
             for test, row in baseline.items()}
    with (SAVED / "candidates/stages.csv").open() as stream:
        stages = set()
        for row in csv.DictReader(stream):
            stages.add(row["stage"])
            if row["patch"] == "0015-srcset-descriptors.patch":
                break
        else:
            raise ValueError("Missing candidate stage 0015")
    with (SAVED / "candidates/changes.csv").open() as stream:
        for row in csv.DictReader(stream):
            test = row["test"]
            if test not in baseline or row["stage"] not in stages:
                continue
            key = row["subtest"], int(row["instance"])
            if final[test][key] != row["before"]:
                raise ValueError(f"Unexpected candidate transition for {test} {key}")
            final[test][key] = row["after"]
    return baseline, final


def utilities(test, source, messages):
    # A dependency is a lead. Multiple utilities can reach the same test.
    if not test.startswith(("css/", "svg/")):
        if test.startswith("html/canvas/"):
            yield "canvas"
            if ("_assertPixel(" in source and "ctx.fillRect(" in source
                    and set(re.findall(r"\bctx\.(\w+)", source))
                    <= {"fillRect", "fillStyle", "clearRect", "save", "restore", "globalAlpha"}):
                yield "canvas-pixels"
        if test.startswith(HTML5LIB):
            yield "html5lib"
        if test.startswith("mathml/"):
            yield "mathml"
        if "getSelection(" in source or "createRange(" in source or "new Range(" in source:
            yield "ranges"
        for name, token in [
            ("offscreen", "new OffscreenCanvas("), ("canvas-context", "getContext("),
            ("edit-commands", "execCommand("), ("custom-elements", "customElements."),
            ("dom-parser", "new DOMParser("), ("document-write", "document.write("),
            ("test-driver", "test_driver."), ("workers", "new Worker("),
        ]:
            if token in source:
                yield name
    if test.startswith(("css/css-break/", "css/css-multicol/")) and re.search(
            r"\bcolumn(?:s|-count|-width)\s*:", source):
        yield "columns"
    if (test.startswith("css/css-typed-om/the-stylepropertymap/properties/")
            and "resources/testsuite.js" in source):
        yield "typed-om"
    if test.startswith("css/css-inline/text-box-trim/"):
        yield "text-box"
    if test.startswith("css/css-shapes/shape-outside/values/"):
        yield "shape-values"
    if test.startswith("css/CSS2/selectors/first-letter-punctuation"):
        yield "first-letter"
    if ".contentWindow" in source or ".contentDocument" in source:
        yield "frames"
    if "smil_async_test(" in source and "SVGAnimationTestCase-testharness.js" in source:
        yield "smil"
    if ":has(" in source.lower():
        yield "has"
    for name, token in [
        ("shadow", ".attachShadow("), ("view-transitions", "startViewTransition("),
        ("size-queries", "assert_implements_size_container_queries"),
        ("scroll-queries", "assert_implements_scroll_state_container_queries"),
        ("style-queries", "assert_implements_style_container_queries"),
        ("svg-values", ".animVal"), ("constructed-sheets", "new CSSStyleSheet("),
        ("font-face", "new FontFace("), ("shapes", "shape-outside:"),
    ]:
        if token in source:
            yield name
    if "Web Animations should be supported" in messages:
        yield "web-animations"
    if "Failed to insert rule" in messages:
        yield "insert-rule"


def samples(test, source, messages):
    if (test.startswith(("css/css-conditional/container-queries/", "css/css-inline/text-box-trim/",
                         "css/cssom/")) or "parsing-testcommon.js" in source
            or "Failed to insert rule" in messages):
        yield "css"
    if test.startswith("svg/"):
        yield "svg"
    if test.startswith("css/selectors/") or ":has(" in source.lower():
        yield "selectors"
    if test.startswith(("css/CSS2/selectors/", "css/css-pseudo/")) or ":first-letter" in source.lower():
        yield "letters"


def load_browsers(folder, inventory):
    runs = json.loads((DATA / "runs.json").read_text())
    if sorted(run["browser_name"] for run in runs) != sorted(BROWSERS):
        raise ValueError("Expected one run per browser")
    return {run["browser_name"]: browser_passes(folder, run, inventory) for run in runs}


def other_results(folder):
    # The full 0015 run stopped before writing JSON. Preserve only observed outcomes.
    tests = {p for p in (folder / "selection.txt").read_text().splitlines()
             if "/" in p and not p.startswith(("css/", "svg/"))}
    results = {}
    for log in ("0015.log", "remaining.log"):
        for line in (folder / log).read_text(errors="replace").splitlines():
            if "Ordered Results" in line:
                break
            if not line.startswith("["):
                continue
            line = re.sub(r"\x1b\[[;0-9]+m", "", line)
            match = re.match(r"^\[\d+/\d+\] (\w+) \(\d+/\d+\) (.+) \(\d+ms\) (\w+)", line)
            if not match:
                continue
            status, test, kind = match.groups()
            if test in tests:
                if test in results:
                    raise ValueError(f"Duplicate Blitz result for {test}")
                results[test] = status, kind
    return tests, results


def rebuild_other(folder, wpt, index):
    tests, results = other_results(folder)
    reports = load_browsers(folder, tests)
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["test", "candidates", "passers", "shared", "kind", "utilities", "samples"])
    for test in sorted(tests):
        voters, shared = shared_results(reports, test)
        if len(voters) < 2:
            continue
        status, kind = results.get(test, ("UNREPORTED", ""))
        source = test_source(wpt, test)
        tags = utilities(test, source, "") if status == "FAIL" else []
        scripts = test.startswith(HTML5LIB) or (test.startswith(("html/", "dom/"))
                                               and "document.currentScript" in source)
        writer.writerow([test, status, " ".join(voters), len(shared), kind, " ".join(tags),
                         "scripts" if scripts else ""])
    index.write_bytes(gzip.compress(output.getvalue().encode(), mtime=0))


def test_source(wpt, test):
    path = wpt / urlsplit(test).path
    return path.read_text(errors="replace") if path.is_file() else ""


def rebuild(folder, wpt, index):
    baseline, final = blitz_results()
    reports = load_browsers(folder, baseline)
    with gzip.open(SAVED / "wpt/borders.json.gz", "rb") as stream:
        messages = {r["test"]: "\n".join(s.get("message") or "" for s in r.get("subtests", []))
                    for r in json.load(stream)["results"]}
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["test", "borders", "candidates", "passers",
                     "shared", "failed", "missing", "utilities", "samples"])
    for test in sorted(baseline):
        voters, shared = shared_results(reports, test)
        if len(voters) < 2:
            continue
        local = final[test]
        before, after = baseline[test][0], local["", 0]
        source = test_source(wpt, test)
        tags = utilities(test, source, messages[test]) if before == after == "FAIL" else []
        selection = samples(test, source, messages[test]) if after in ("PASS", "FAIL") else []
        writer.writerow([test, before, after, " ".join(voters), len(shared),
                         sum(local.get(key) == "FAIL" for key in shared), len(shared - local.keys()),
                         " ".join(tags), " ".join(selection)])
    index.write_bytes(gzip.compress(output.getvalue().encode(), mtime=0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path)
    parser.add_argument("--other", action="store_true", help="use full runs outside CSS and SVG")
    parser.add_argument("--rebuild", type=Path, metavar="RAW_REPORT_DIR")
    parser.add_argument("--wpt-dir", type=Path, default=CACHE / ("wpt-full-" + PINS["wpt"]))
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--paths", metavar="UTILITY", help="print just the matching gaps")
    group.add_argument("--sample", choices=["css", "svg", "selectors", "letters", "scripts"],
                       help="include passing controls")
    args = parser.parse_args()
    if args.sample == "scripts":
        args.other = True
    elif args.other and args.sample:
        parser.error("The scripts sample is the only one outside CSS and SVG.")
    index = args.index or DATA / ("other.csv.gz" if args.other else "urls.csv.gz")
    if args.rebuild:
        check_wpt(args.wpt_dir, PINS["wpt"], full=True)
        build = rebuild_other if args.other else rebuild
        build(args.rebuild, args.wpt_dir, index)
    totals = defaultdict(Counter)
    found = False
    with gzip.open(index, "rt", newline="") as stream:
        for row in csv.DictReader(stream):
            gap = row["candidates"] == "FAIL" and (args.other or row["borders"] == "FAIL")
            tags = ["all", *row["utilities"].split()] if gap else []
            if args.paths or args.sample:
                if args.paths in tags or args.sample in row["samples"].split():
                    print(row["test"])
                    found = True
            else:
                for tag in tags:
                    totals[tag]["urls"] += 1
                    if not args.other:
                        totals[tag].update(failed=int(row["failed"]), missing=int(row["missing"]))
    if (args.paths or args.sample) and not found:
        parser.error("Empty selection. Run without arguments to see available utility names.")
    if totals:
        print("utility,urls" if args.other else "utility,urls,failed,missing")
        for tag, n in sorted(totals.items(), key=lambda item: -item[1]["urls"]):
            counts = "" if args.other else f",{n['failed']},{n['missing']}"
            print(f"{tag},{n['urls']}{counts}")


if __name__ == "__main__":
    main()
