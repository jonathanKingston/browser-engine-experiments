"""Measure rendering work on the local comparison pages, in milliseconds.

    python3 scripts/servo_render.py --stage STAGE --rounds 5 --out FILE \\
        --browser series=PATH/STAGE-optimized --browser trial=PATH/TRIAL-optimized \\
        --pref trial=KEY=true --browser chrome=PATH/chrome --browser firefox=PATH/firefox --browser safari=webkit
    python3 scripts/servo_render.py --summary FILE --against chrome

The same page runs in all browsers before moving on to the next page. Use --only
to select pages by name. The file keeps the individual rounds, including failures
and times below the resolution of the clock. Lower is better.
"""
import argparse
from datetime import date
import json
import math
from pathlib import Path
import re
import statistics
from urllib.parse import urlencode

from servo_benchmarks import (
    browser_prefs, browser_version, browsers, build_names, machine, perfrun, pref_args, wait_until_idle,
)
from servo_pageload import METRICS
from servo_score import RESULTS

TRIALS = RESULTS / "trials"
# The same repetition count in every browser. Even getImageData can take less than one timer tick.
REPEATS = {"computed_style_all": 16, "remove_all": 16, "path_stroke_500": 8, "getImageData_full": 16,
           "putImageData_full": 16, "relayout_break_all": 8, "text_change_first": 4, "padding_change_one": 4,
           "flex_one_child_change": 4, "grid_one_child_change": 4, "table_one_child_change": 4,
           "relabel": 4}
# Each row names an operation on a comparison page and the issue or PR that motivated it.
# Exclude no-ops, timer calibration and frame callback intervals (browsers pace those differently).
TESTS = {
    "mb-blocks-8000": {
        "build": ("Build 8,000 blocks", 612),
        "relayout_width": ("Resize 8,000 blocks", 612),
        "restyle_root_class": ("Change a class above 8,000 blocks", 612),
        "append_one": ("Append one block", 139),
        "text_change_first": ("Edit text in the first block", 139),
        "padding_change_one": ("Change padding in one block", 139),
    },
    "mb-flexgrid": {
        "flex_relayout": ("Resize a flex container", 607),
        "grid_relayout": ("Resize a grid", 607),
        "table_relayout": ("Resize a table", 607),
        "flex_one_child_change": ("Edit one flex item", 607),
        "grid_one_child_change": ("Edit one grid item", 607),
        "table_one_child_change": ("Edit one table cell", 607),
    },
    "mb-text": {
        "build_break_all": ("Lay out text with break-all", 615),
        "relayout_break_all": ("Rewrap text with break-all", 615),
        "relayout_long_paragraph": ("Rewrap 30,000 words", 615),
        "relayout_inline_spans": ("Rewrap 6,000 inline spans", 615),
    },
    "mb-lists": {
        "insert_first_li": ("Insert a list item at the start", 134),
        "set_start": ("Renumber 2,000 list items", 134),
    },
    "mb-container": {
        "resize_same_breakpoints": ("Resize within a container query range", 132),
        "resize_cross_breakpoints": ("Resize across a container query boundary", 132),
    },
    "mb-contentvis-auto": {
        "relayout_width": ("Resize 1,000 sections with content-visibility auto", 107),
    },
    "mb-style": {
        "computed_style_all": ("Read 3,000 computed colors", 611),
        "cssom_insertRule_200": ("Insert 200 CSS rules", 135),
        "insert_sheet_3k_rules": ("Apply 3,000 CSS rules", 135),
    },
    "mb-dom": {
        "create_append_5k": ("Create and append 5,000 nodes", 610),
        "innerHTML_parse_4k": ("Parse 4,000 rows with innerHTML", 610),
        "clone_deep": ("Clone 4,000 rows", 610),
        "remove_all": ("Remove 4,000 rows", 610),
    },
    "mb-canvas": {
        "fillRect_5k": ("Fill 5,000 rectangles", 608),
        "arcs_2k": ("Fill 2,000 arcs", 608),
        "path_stroke_500": ("Stroke a path of 500 segments", 608),
        "fillText_1k": ("Draw 1,000 text labels", 608),
        "shadow_rects_300": ("Paint 300 shadows", 608),
        "drawImage_2k": ("Draw one canvas 2,000 times", 608),
        "getImageData_full": ("Read 800 × 600 pixels", 608),
        "putImageData_full": ("Write 800 × 600 pixels", 608),
    },
    "mb-updates": {
        "hit_500": ("Hit-test 500 points", 133),
        "find_200": ("Find 200 rows by data attribute", 792),
        "edits_median": ("Eight edits and layouts, median", 139),
        "edits_p95": ("Eight edits and layouts, 95th percentile", 139),
    },
    "mb-options": {
        "populate": ("Build and measure a drop-down with 1,500 options", 805),
        "relabel": ("Change one of 1,500 option labels and read the width", 805),
    },
    "mb-sprites": {
        "reuse_384": ("Draw 384 copies of one sprite", 608),
        "change_384": ("Change the sprite between 384 draws", 608),
    },
}


def measures(result):
    """A failed or incomplete page cannot supply a timing."""
    if result["status"] != "ok":
        return {}
    data = next((e["data"] for e in result["events"] if e["kind"] == "done"), {})
    return {key: value for key in TESTS[result["job"]] if type(value := data.get(key)) in (int, float)
            and math.isfinite(value) and value >= 0}


def run(args):
    names = browsers(args.browser, args.out.resolve().parent)
    prefs = browser_prefs(args.pref, names)
    jobs = {job["id"]: job for job in json.loads((perfrun.HERE / "jobs-mb.json").read_text())}
    pages = [page for page in TESTS if re.search(args.only, page)]
    if not pages or args.rounds < 1:
        raise ValueError("Choose at least one page and one round")
    ms = {page: {key: {name: [] for name in names} for key in TESTS[page]} for page in pages}
    errors = []
    report = {"stage": args.stage, "date": date.today().isoformat(), "machine": machine(), "rounds": args.rounds,
              "browsers": {name: browser_version(name) for name in names}, "builds": build_names(names),
              "prefs": prefs, "repeats": {}, "errors": errors, "ms": ms}
    for page in pages:
        batch = {key: REPEATS[key] for key in TESTS[page] if key in REPEATS}
        if batch:
            report["repeats"].update(batch)
            job = jobs[page]
            job["url"] += ("&" if "?" in job["url"] else "?") + urlencode({"repeat_" + k: n for k, n in batch.items()})
    perfrun.group_rss_mb = lambda pgid: 0
    with args.out.open("x") as out, perfrun.serve(0) as server:
        try:
            for index in range(args.rounds):
                for offset, page in enumerate(pages):
                    start = (index + offset) % len(names)
                    for name in names[start:] + names[:start]:
                        if not args.busy:
                            wait_until_idle()
                        result = perfrun.run_one(name, jobs[page], server.server_port, index, pref_args(prefs, name))
                        found = measures(result)
                        for key in ms[page]:
                            ms[page][key][name].append(found.get(key))
                        if len(found) != len(ms[page]):
                            errors.append({"browser": name, "page": page, "round": index,
                                           "reason": result["status"] if result["status"] != "ok" else "missing times"})
                        print(f"#{index} {name:10} {page:20} {result['status']:10} {len(found)}/{len(ms[page])}", flush=True)
        finally:
            server.shutdown()
            out.write(json.dumps(report, ensure_ascii=False, indent=1, allow_nan=False) + "\n")


def measurements(samples, rounds, index_by):
    """Leave holes for missing rounds so that medians cannot silently use different subsets."""
    data = {}
    for sample in samples:
        page, index, browser = sample[index_by], sample["round"], sample["browser"]
        name = "series" if browser == "servo" else browser
        row = data.setdefault(page, {}).setdefault(name, [None] * rounds)
        if not 0 <= index < rounds or row[index] is not None:
            raise ValueError(f"Invalid round {index} for {name} on {page}")
        row[index] = sample
    return data


def metric(browsers_by_round, key):
    return {name: [s.get(key) if s and s["status"] == "ok" else None for s in samples]
            for name, samples in browsers_by_round.items()}


def footprint_views(report):
    """Keep start-up times, physical footprint and Linux PSS in their own units."""
    def names(values):
        return {"series" if k == "servo" else k: v for k, v in values.items()}

    setup = {"stage": report["servo"]["stage"], "date": report["date"], "machine": report["machine"],
             "browsers": names(report["versions"]), "prefs": names(report.get("prefs", {})),
             "builds": names(report["builds"]), "servo_args": report.get("servo_args", [])}
    samples = report["samples"]
    start = measurements((s for s in samples if s["page"] == "start"), report["starts"], "page")
    if start:
        labels = {"navigation_ms": "Navigation", "paint_ms": "First paint", "frame_ms": "Second frame callback"}
        yield {**setup, "suite": "startup", "name": "Start-up", "rounds": report["starts"],
               "metrics": {label: metric(start["start"], key) for key, label in labels.items()}}
    pages = measurements((s for s in samples if s["page"] != "start"), report["rounds"], "page")
    if pages:
        mac = any("peak_footprint_mb" in sample for sample in samples)
        metrics = {}
        for page, runs in pages.items():
            for phase in ("peak", "settled"):
                key = phase + ("_footprint_mb" if mac else "_mb")
                metrics[f"{page.capitalize()} page, {phase}"] = metric(runs, key)
        yield {**setup, "suite": "memory", "name": "Physical footprint" if mac else "Proportional set size",
               "rounds": report["rounds"], "unit": "MB", "metrics": metrics, "settle": report["settle"]}


def views(report):
    """Separate measurements of a run, with the same round order."""
    if "samples" not in report:
        yield report
        return
    if "starts" in report:
        yield from footprint_views(report)
        return
    rounds = report["rounds"]
    data = measurements(report["samples"], rounds, "site")
    versions = {"series": report["servo"]["version"]}
    versions.update({k: report["versions"][k] for k in report["browsers"] if k != "servo"})
    for key, label in METRICS.items():
        yield {"suite": "pageload", "name": label, "date": report["date"], "machine": report["machine"],
               "stage": report["servo"]["stage"], "builds": {"trial": report["trial"]["build"]},
               "browsers": versions, "prefs": {"trial": report["trial"]["prefs"]}, "rounds": rounds,
               "metrics": {site: metric(runs, key) for site, runs in data.items()}}


def samples(report):
    if "metrics" in report:
        for name, values in report["metrics"].items():
            yield name, None, values
    elif "suite" in report:
        results = report["results"]
        for key in results["series"]["ms"]:
            yield key, None, {name: result["ms"][key] for name, result in results.items()
                              if key in result["ms"] and not (name == "base" and key == "Editor-CodeMirror")}
    else:
        for page, metrics in report["ms"].items():
            for key, browsers_ms in metrics.items():
                label, issue = TESTS[page][key]
                yield label, issue, browsers_ms


def rows(report):
    """Only compare complete sets. A zero can mean less than one tick even for a busy page."""
    rounds = report["rounds"] if "rounds" in report else len(report["results"]["series"]["scores"])
    for label, issue, times in samples(report):
        complete = {name: values for name, values in times.items() if len(values) == rounds and values and
                    all(type(value) in (int, float) and value > 0 and math.isfinite(value) for value in values)}
        yield {"name": label, "issue": issue, "medians": {name: statistics.median(v) for name, v in complete.items()},
               "samples": complete}


def summary(report, against):
    names = list(report["browsers"])
    if "series" not in names or against not in names:
        raise ValueError("Need series and a browser to compare against")

    def gap(row):
        times = row["medians"]
        return times["series"] / times[against] if "series" in times and against in times else None

    print(f"{'Test (' + report.get('unit', 'ms') + ')':50}", *(f"{name:>9}" for name in names), f"{'Ratio':>8}")
    for row in sorted(rows(report), key=lambda row: -(gap(row) or 0)):
        times = row["medians"]
        print(f"{row['name']:50}", *(f"{times[name]:9.3f}" if name in times else f"{'-':>9}" for name in names),
              f"{gap(row):7.2f}×" if gap(row) else f"{'-':>8}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--browser", action="append", default=[], metavar="NAME=PATH")
    parser.add_argument("--pref", action="append", default=[], metavar="BROWSER=KEY=VALUE")
    parser.add_argument("--only", default="", help="regular expression for the names of pages to run")
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--busy", action="store_true", help="don't wait for the machine to be idle")
    parser.add_argument("--stage")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--summary", type=Path)
    parser.add_argument("--against", default="chrome")
    args = parser.parse_args()
    try:
        if args.summary:
            for report in views(json.loads(args.summary.read_text())):
                if "name" in report:
                    print(report["name"])
                summary(report, args.against)
        elif args.browser and args.stage and args.out:
            run(args)
        else:
            parser.error("name a --browser, --stage and --out, or a report to read with --summary")
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
