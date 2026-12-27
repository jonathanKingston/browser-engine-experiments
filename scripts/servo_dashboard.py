"""Write a one-page HTML dashboard of the saved Servo WPT results.

The page reads only files in this repository: the reference results, the full
runs, the focused pairs, the patch notes, the recurring crash list and the
saved Speedometer comparison.

Tests that WPT marks as tentative are left out for every browser. The saved results
and the tables made from them keep those tests.
"""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import json
import lzma
import math
from pathlib import Path
import re
import statistics
import subprocess

from blitz_overlap import STAGE
from parity import area, changes
import servo_advisories
import servo_baseline
import servo_benchmarks
import servo_combined
import servo_devtools
import servo_flaky
import servo_extra_results
import servo_footprint
import servo_interop_scores
import servo_latest
import servo_media
import servo_modes
import servo_pageload
import servo_positions
import servo_privacy
import servo_releases
import servo_render
import servo_sanitizer
import servo_screenreader
import servo_site_reports
import servo_sites
import servo_tls
from servo_peers import firefox_safari
from servo_pending import combine, measured_with, reports
from servo_results import comparisons, load_pair, transitions
from servo_score import (
    BROWSERS, DATA, PINS, PREVIOUS, PRODUCTS, RESULTS, SETUP, focused_stages, full_revision, local_runs,
    reference, run_name, settled, targets,
)
from setup import ROOT

TEMPLATE = Path(__file__).with_name("servo_dashboard.html")
COUNTS = ("urls", "nightly", "base", "latest", *PRODUCTS, "priority", "priority_pass",
          "two", "two_misses", "three", "three_misses", "alone_pass", "alone_fail",
          # The same after the estimate: passes, then what Servo would still fail.
          "expected", "priority_left", "priority_fixed", "priority_lost",
          "two_left", "three_left", "alone_left")
MAJOR = ("chrome", "firefox", "safari")
REPOSITORY = "https://github.com/jonathanKingston/browser-engine-experiments/blob/main/"
MODULES = 10
# When each page that Chrome and Safari both pass joined WPT. scripts/servo_age.py --save writes it.
FIRST_ADDED = RESULTS / "first-added.tsv.xz"
AGES = (("to 2012", "2012"), ("2013–14", "2014"), ("2015–16", "2016"), ("2017–18", "2018"),
        ("2019–21", "2021"), ("2022–24", "2024"), ("2025 on", "9999"))
OLDEST = 100
# The burndown follows pages whose tests joined WPT by the end of this year.
OLD = "2016"
# The yearly Interop project's focus areas and their tests. scripts/servo_interop.py --save writes it.
INTEROP = RESULTS / "interop.json.xz"
SAFARI_SITES = RESULTS / "safari-sites.json"
# Features that a browser plans to remove, with their tests. notes/features-being-removed.md says how they were chosen.
REMOVALS = DATA / "removals.json"
# What a stable browser tracks, kept by hand, with how other browsers follow each check.
READINESS = DATA / "readiness.json"
ACID_PICTURES = {"acid/acid2/reftest.html", "acid/acid3/test.html"}
# Unpatched Servo fails in this suite and skips most of its work, so its time can't be compared.
UNEQUAL = {"Editor-CodeMirror"}
# Two copies of one build can differ this much in a suite.
SPEED_NOISE = 0.02
# Student's t for a 95% interval, from one degree of freedom up.
STUDENT = (12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201)
ISOLATION = DATA / "results" / "isolation"
NOTE = re.compile(r"^(\d+)\. \*\*(.+?)\*\*(.*)$")
LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")


def top(test):
    return test.split("/", 1)[0]


def stages():
    return {"base": 0, **{stage["name"]: i for i, stage in enumerate(PINS["patches"], 1)}}


def plain(text):
    return LINK.sub(r"\1", text).replace("`", "").strip()


def notes():
    """Pair each pinned stage with its numbered entry in the patch series."""
    found = {}
    for line in (DATA / "README.md").read_text().splitlines():
        match = NOTE.match(line)
        if match:
            found[int(match[1])] = (plain(match[2]).rstrip("."), plain(match[3]))
    if sorted(found) != list(range(1, len(PINS["patches"]) + 1)):
        raise ValueError("Patch notes do not match the pinned stages")
    return found


def updated():
    try:
        # Date the data, not edits to the notes around it.
        command = ["git", "log", "-1", "--format=%cI", "--", "servo/results", "servo/pins.json"]
        stamp = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    if not stamp:
        return None
    return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(timezone.utc).strftime("%-d %b %Y, %H:%M UTC")


def agreement(browsers):
    """URLs that at least two, and all three, of Chrome, Firefox and Safari pass."""
    chrome, firefox, safari = (browsers[product] for product in MAJOR)
    return (chrome & firefox) | (chrome & safari) | (firefox & safari), chrome & firefox & safari


def priority_changes(priority, latest, ahead):
    """Separate estimated fixes from new losses even when the pass count is unchanged."""
    return (priority & ahead) - latest, (priority & latest) - ahead


def first_added():
    return dict(line.split("\t") for line in lzma.decompress(FIRST_ADDED.read_bytes()).decode().splitlines())


def by_age(dates, priority, latest, ahead, firefox):
    """Group the priority pages Servo misses by the year their tests joined WPT, with CSS apart."""
    rows = []
    known = {test: dates.get(test, "unknown") for test in priority}
    groups = defaultdict(set)
    for test, date in known.items():
        groups[next((name for name, last in AGES if date[:4] <= last), "unknown")].add(test)
    for name in [name for name, _ in AGES] + ["unknown"]:
        row = {"name": name}
        for side in ("css", "other"):
            tests = {test for test in groups[name] if test.startswith("css/") == (side == "css")}
            row[side] = {"urls": len(tests), "misses": len(tests - latest), "left": len(tests - ahead),
                         "firefox": len((tests - ahead) & firefox)}
        rows.append(row)
    left = sorted((known[test], test) for test in priority - ahead)
    return {"rows": rows, "oldest": {
        "css": [row for row in left if row[1].startswith("css/")][:OLDEST],
        "other": [row for row in left if not row[1].startswith("css/")][:OLDEST]}}


def burndown(dates, priority, points):
    """Count the old priority pages that Servo misses at each full run, then after each estimate."""
    old = {test for test in priority if dates.get(test, "unknown")[:4] <= OLD}
    css = {test for test in old if test.startswith("css/")}
    return {"until": OLD, "css": len(css), "other": len(old - css), "points": [
        {"name": name, "stage": stage, "css": len(css - passed), "other": len(old - css - passed)}
        for name, stage, passed in points]}


def interop():
    return json.loads(lzma.decompress(INTEROP.read_bytes()))


def focus_areas():
    """Merge the years. An area whose tests are all part of a later, wider one has no row of its own."""
    data = interop()
    found = {}
    for year, areas in data["years"].items():
        for name, labels, scored in areas.values():
            key = frozenset(labels)
            years = found.get(key, (None, []))[1]
            found[key] = name, years + [int(year)] * scored
    return [(name, years, set().union(*(data["labels"][label] for label in key)))
            for key, (name, years) in found.items() if not any(key < other for other in found)]


def by_focus_area(areas, inventory, priority, latest, ahead, browsers):
    """Count the Interop tests at the pin by area and year, and list the ones left with their areas."""
    areas = sorted(((name, years, tests & inventory) for name, years, tests in areas),
                   key=lambda area: (-area[1][-1], -len(area[2] - ahead), area[0]))

    def row(name, years, tests):
        left = tests - ahead
        return {"name": name, "years": years, "urls": len(tests), "passed": len(tests & latest), "expected": len(tests & ahead),
                "left": len(left), "priority_left": len(left & priority)}

    years = sorted({year for _, scored, _ in areas for year in scored}, reverse=True)
    every = set().union(*(tests for _, _, tests in areas))
    # Areas overlap, so each total counts a test once.
    totals = [row("Every year", years, every)]
    totals += [row(str(year), [year], set().union(*(tests for _, scored, tests in areas if year in scored)))
               for year in years]
    return {"areas": [row(*area) for area in areas], "totals": totals, "pages": [
        [test, [number for number, (_, _, tests) in enumerate(areas) if test in tests],
         [product for product in MAJOR if test in browsers[product]]] for test in sorted(every - ahead)]}


def by_removal(data, inventory, priority, ahead, browsers):
    """Count the tests of each feature that a browser plans to remove, and list the ones left."""
    def row(tests):
        return {"urls": len(tests), "expected": len(tests & ahead), "priority_left": len((tests & priority) - ahead),
                **{product: len(tests & browsers[product]) for product in MAJOR}}

    features = [(feature, tests) for feature in data["features"] if (tests := set(feature["tests"]) & inventory)]
    every = set().union(*(tests for _, tests in features))
    # A test can belong to two features, so the total counts it once.
    return {"checked": data["checked"], "source": data["source"], "total": row(every),
            "features": [{"name": feature["name"], "plan": feature["plan"], "links": feature["links"], **row(tests)}
                         for feature, tests in features],
            "pages": [[test, [number for number, (_, tests) in enumerate(features) if test in tests],
                       [product for product in MAJOR if test in browsers[product]]]
                      for test in sorted(every - ahead)]}


def readiness(checklist, measures, modules, areas):
    """Fill the checklist with the numbers the saved runs have.

    A check names WPT directories or areas to add up, or one of the measures. A check
    with neither has no saved result, unless its entry gives a value. A measure is empty
    until its run is saved. A WPT share also has the passes that the estimate expects. A check whose state is absent is for something Servo has not built. The best browser is the one that passes the most of a check's pages.
    """
    groups = []
    for group in checklist:
        checks = []
        for check in group["checks"]:
            check = dict(check)
            if names := check.pop("directories", None):
                counts = Counter()
                for name in names:
                    table = areas if "/" in name else modules
                    if name not in table:
                        raise ValueError(f"No WPT directory or area named {name}")
                    counts.update(table[name])
                check.update(passed=counts["latest"], urls=counts["urls"], expected=counts["expected"],
                             browsers={product: counts[product] for product in MAJOR},
                             best=max(MAJOR, key=lambda product: counts[product]))
            elif key := check.pop("measure", None):
                check.update(measures[key])
            if not check.get("link", "https://").startswith("https://"):
                check["link"] = REPOSITORY + check["link"]
            checks.append(check)
        groups.append({"name": group["name"], "checks": checks})
    return groups


def site_measures(saved):
    """Give the readiness checks the saved visit to the sampled sites, if there is one.

    Chrome loads every site in the share by definition, as with the pages Chrome and Safari pass.
    """
    if not saved:
        return {"sites": {}, "site_failures": {}}
    found = saved["counts"]
    rows = found["browsers"]
    stuck = {name: row["stuck"] for name, row in rows.items()}
    return {
        "sites": {"passed": rows["servo"]["shown"], "urls": found["reference"],
                  "browsers": {"chrome": found["reference"],
                               **{name: rows[name]["shown"] for name in ("firefox",) if name in rows}},
                  **({"best": "firefox"} if "firefox" in rows else {})},
        "site_failures": {"count": stuck["servo"],
                          **({"unpatched": stuck["nightly"]} if "nightly" in stuck else {})},
    }


def safari_sites(saved):
    """Sum up how the sampled sites are laid out in Servo and in Safari's engine, without and with the patches.

    The figures take only the sites that both builds of Servo laid out.
    """
    both = [site for site in saved["sites"] if all("boxes" in site.get(run, {}) for run in ("before", "after"))]

    def total(run):
        visits = [site[run] for site in both]
        return {"boxes": sum(visit["boxes"] for visit in visits) / len(visits),
                "close": sum(visit["boxes"] >= .95 for visit in visits),
                "heights": sum(100 * abs(servo - safari) <= safari for servo, safari in (visit["height"] for visit in visits))}

    def row(site):
        found = {"url": site["url"], "answered": site["recorded"]}
        for run in ("before", "after"):
            visit = site.get(run, {})
            if "boxes" in visit:
                servo, safari = visit["height"]
                found[run] = {"boxes": visit["boxes"], "height": servo / safari, "pixels": visit.get("pixels")}
        return found

    return {"date": saved["date"], "webkit": saved["webkit"], "compared": len(both),
            "before": total("before"), "after": total("after"),
            "again": sum(site["again"] for site in both) / len(both),
            "sites": [row(site) for site in saved["sites"]]}


def advisory_measure(saved):
    """Give the known vulnerabilities in Servo's Rust crates, with the patches and without."""
    found = servo_advisories.counts(saved)["vulnerability"]
    return {"count": found["patched"], "unpatched": found["base"]}


def baseline_measure(features, passed):
    """Count the widely available Baseline features that Servo passes, beside the major browsers.

    The note carries the newly available ones and the features with no page to count.
    """
    levels = servo_baseline.count(features, passed)
    wide, new = levels["high"], levels["low"]
    uncounted = sum(level["features"] - level["countable"] for level in levels.values())
    note = (f"Widely available features where at least {servo_baseline.SHARE}% of the feature's WPT pages pass, in our latest "
            f"full run. Of the newly available ones Servo passes {new['pass']['servo']} of {new['countable']}. "
            f"Another {uncounted} features have no page that can be counted. The rule matters: few features pass every page.")
    return {"passed": wide["pass"]["servo"], "urls": wide["countable"], "note": note,
            **({"expected": wide["pass"]["ahead"]} if "ahead" in passed else {}),
            "browsers": {product: wide["pass"][product] for product in MAJOR},
            "best": max(MAJOR, key=lambda product: wide["pass"][product])}


def benchmark_measure(saved, name, index):
    """Give the series' score in one benchmark, beside the other browsers' scores on the same machine.

    A higher score is better. A browser with no score stopped in one of the tests, so it is left out.
    """
    if not (suite := saved.get(name)):
        return {}
    results = suite["results"]
    series = results["series"]
    when = datetime.fromisoformat(suite["date"])
    note = (f"Higher is better. The median of {len(series['runs'])} complete runs at stage {index[suite['stage']]:,}. "
            f"The runs spread {series['spread']:.1%}. {suite['machine']['os']}, {when.day} {when:%B %Y}.")
    if results.get("base", series)["score"] is None:
        note += " Unpatched Servo has no score, because it does not finish every test."
    return {"score": series["score"], "note": note,
            "scores": {browser: results[browser]["score"] for browser in MAJOR if results.get(browser, {}).get("score")}}


def benchmark_tests_measure(saved, name):
    """Count the tests of one benchmark that run to the end, for the series and for the other browsers.

    This stands in for a score that says little, as MotionMark's does on a machine with no graphics card.
    """
    if not (suite := saved.get(name)):
        return {}
    results = suite["results"]
    tests = set().union(*(set(result["tests"]) | set(result["failures"]) for result in results.values()))
    ran = {browser: sum(test not in result["failures"] for test in result["tests"]) for browser, result in results.items()}
    found = {"passed": ran["series"], "urls": len(tests)}
    if others := {browser: ran[browser] for browser in MAJOR if browser in ran}:
        found.update(browsers=others, best=max(others, key=others.get))
    return found


def devtools_measure(saved, stages):
    """Count the developer tools features that work at the newest saved stage, beside Firefox's."""
    rows = {name: servo_devtools.counts(result)["All"] for name, result in saved["browsers"].items()}
    working, tried = rows[max((name for name in rows if name in stages), key=stages.index)]
    return {"passed": working, "urls": tried, "browsers": {"firefox": rows["firefox"][0]}, "best": "firefox"}


def flaky_measure(saved, index):
    """Give the share of pages whose result differs between two runs of one build, at the newest stage measured.

    It is the average over each pair of runs, so it stays comparable when a build is run more often.
    """
    def share(data):
        return servo_flaky.rates(data)[1] / data["sample"]

    def bounds(data):
        return servo_flaky.interval(servo_flaky.rates(data)[1], data["sample"])

    ours = {data["build"]: data for data in saved if "browser" not in data}
    stage = max((name for name in ours if index.get(name)), key=index.get)
    series = ours[stage]
    low, high = bounds(series)
    note = (f"Pages whose result differs between two runs of one build, in a random sample of {series['sample']:,} at stage "
            f"{index[stage]:,}. The 95% interval is {low:.3%} to {high:.3%}.")
    if base := ours.get("base"):
        base_low, base_high = bounds(base)
        note += f" Unpatched Servo: {share(base):.3%}, {base_low:.3%} to {base_high:.3%}."
        if base_low <= high and low <= base_high:
            note += " The two intervals overlap."
    peers = sorted((share(data), data["browser"]["product"]) for data in saved if "browser" in data)
    if peers:
        note += " Runs on wpt.fyi: " + ", ".join(
            f"{'upstream Servo' if browser == 'servo' else browser.capitalize()} {rate:.3%}" for rate, browser in peers) + "."
    return {"value": f"{share(series):.2%} of pages", "note": note}


def footprint_measure(saved):
    """Give the memory of a blank page, with Chrome's and Firefox's figures, start-up time and size in the note."""
    medians = {row: {name: cell["median"] for name, cell in cells.items()}
               for row, cells in servo_footprint.figures(saved).items()}
    blank, images, paint = (medians[row] for row in (("blank", "peak_mb"), ("images", "peak_mb"), ("start", "paint_ms")))
    size = {name: row["gzip"] / 1e6 for name, row in saved["sizes"].items()}
    note = (f"Peak memory of every process with a blank page open, where Chrome uses {blank['chrome']:.0f} MB and Firefox "
            f"{blank['firefox']:.0f} MB. A page of images takes Servo {images['servo']:.0f} MB and Chrome "
            f"{images['chrome']:.0f} MB. A blank page paints {paint['servo']:.0f} ms after launch, Chrome's after "
            f"{paint['chrome']:.0f} ms. The whole build compressed is {size['servo']:.0f} MB, Chrome's {size['chrome']:.0f} MB. "
            f"Medians on one {saved['machine']['cores']}-core Linux machine. Servo runs as one process and has no media codecs.")
    return {"value": f"{blank['servo']:.0f} MB with a blank page", "note": note}


def isolation_measure(saved, stages):
    """Count the site separations and process protections that hold in multiprocess mode, beside Chromium's.

    The newest stage with a saved result stands for the series.
    """
    def held(mode):
        return sum(value is True for kind in ("separation", "protection") for value in mode[kind].values())

    series = max((row for row in saved if row["build"] in stages), key=lambda row: stages.index(row["build"]))
    mode = series["modes"]["multiprocess"]
    chromium = next(row for row in saved if row["browser"] == "chromium")
    return {"passed": held(mode), "urls": sum(len(mode[kind]) for kind in ("separation", "protection")),
            "browsers": {"chrome": held(chromium["modes"]["default"])}, "best": "chrome"}


def tls_measure(saved):
    """Count the TLS and certificate cases where Servo does what Chrome does, beside Firefox's."""
    found = saved["counts"]
    return {"passed": found["browsers"]["servo"]["matches"], "urls": found["cases"],
            "browsers": {"chrome": found["cases"], "firefox": found["browsers"]["firefox"]["matches"]}, "best": "firefox"}


def privacy_measure(saved):
    """Count the PrivacyTests checks that Servo passes on one machine, beside Chrome's.

    A check counts when it passes or fails. The saved run says whether its figures are preliminary.
    """
    found = {name: servo_privacy.counts(saved["browsers"][name]["results"]) for name in ("servo", "chrome")}
    judged = {name: {key: row["pass"] + row["fail"] for key, row in rows.items()} for name, rows in found.items()}
    servo, chrome = found["servo"], found["chrome"]
    note = (f"Checks from PrivacyTests, run against servers on one machine with Chrome for Testing beside Servo. "
            f"On state partitioning Servo passes {servo['supercookies']['pass']} of {judged['servo']['supercookies']} "
            f"and Chrome {chrome['supercookies']['pass']} of {judged['chrome']['supercookies']}. "
            f"No one has checked the set-up with the suite's author, so these are not PrivacyTests results.")
    return {"passed": servo["total"]["pass"], "urls": judged["servo"]["total"], "note": note,
            "browsers": {"chrome": chrome["total"]["pass"]}, "best": "chrome", "preliminary": saved["preliminary"]}


def webgl_suite(rows, about, index):
    """Count the pages of the WebGL suite that pass, in two parts, for Servo, unpatched Servo and Chromium.

    A page passes when every run of it passes. Servo is the newest stage with a column.
    deqp mostly times out in software, in Chromium too, so it stays a part of its own.
    """
    series = max((name for name in rows[0] if index.get(name)), key=index.get)
    columns = (("servo", series), ("base", "base"), ("chromium", "chromium"))
    parts = []
    for name, inside in (("Outside deqp", False), ("deqp", True)):
        chosen = [row for row in rows if ("/deqp/" in row["url"]) == inside]
        parts.append({"name": name, "pages": len(chosen),
                      **{key: sum(servo_extra_results.verdict(row[column]) == "pass" for row in chosen)
                         for key, column in columns}})
    return {**about, "stage": series, "number": index[series], "parts": parts}


def webgl_measure(suite):
    """Give the readiness check the pages outside deqp, beside Chromium's."""
    rest = suite["parts"][0]
    return {"passed": rest["servo"], "urls": rest["pages"], "browsers": {"chrome": rest["chromium"]}, "best": "chrome"}


def release_measure(saved):
    """Give the days in the last 90 on which upstream published a nightly build."""
    return {"value": "{} of 90 days".format(saved["nightlies"]["built"]["90"])}


def sanitizer_measure(saved, index):
    """Give the memory errors that AddressSanitizer reports at the newest stage with such a build.

    ThreadSanitizer's reports stay in the note. Whether a race shows depends on timing, so their count is no score.
    """
    builds = saved["builds"]
    stage = max((name[:-5] for name in builds if name.endswith("-asan") and index.get(name[:-5])), key=index.get)

    def found(build):
        return len(builds[build]["reports"]), sum(builds[build]["pages"].values())

    errors, pages = found(f"{stage}-asan")
    note = f"Distinct AddressSanitizer reports on {pages:,} fuzz and WPT pages at stage {index[stage]:,}."
    if "base-asan" in builds:
        note += " Unpatched Servo had {} on {:,} pages.".format(*found("base-asan"))
    if f"{stage}-tsan" in builds:
        races, raced = found(f"{stage}-tsan")
        unpatched = " and {} for unpatched Servo".format(found("base-tsan")[0]) if "base-tsan" in builds else ""
        note += (f" ThreadSanitizer reported {races} distinct problems on {raced:,} pages{unpatched}."
                 " Whether a race shows depends on timing.")
    return {"value": f"{errors} memory error{'' if errors == 1 else 's'}", "note": note}


def screenreader_measure(saved):
    """Count the checks that reach the platform's accessibility interface with Servo's tree on, beside Chrome's."""
    return {"passed": saved["series"]["passed"], "urls": saved["series"]["total"],
            "browsers": {"chrome": saved["chrome"]["passed"]}, "best": "chrome"}


def site_report_measure(saved):
    """Give the new upstream reports of broken sites in a week."""
    return {"value": "{:.1f} new a week".format(servo_site_reports.rate(saved)["weekly"])}


def multiprocess_measure(saved):
    """Describe the newest saved comparisons of one process with several.

    A landing round's pages leave out the known differences, so its count never replaces the wide one.
    """
    if not (wide := saved.get("wide")):
        return {}

    def tabs(row):
        cases = row["tabs"]
        return f"{len(cases['known']) + len(cases['wrong'])} of {cases['cases']} tab test cases failed."

    def place(row):
        return f"{row['pages']:,} pages at stage {row['number']:,} ({row['stage']})"

    note = f"Results that differ from a single process, on {place(wide)}. {tabs(wide)} "
    if batch := saved.get("batch"):
        note += (f"Latest landing check: {len(batch['differs']):,} of {batch['results']:,} differ, on {place(batch)}. "
                 f"Its pages leave out the known differences. {tabs(batch)}")
    else:
        note += "No landing round has saved its check yet."
    return {"value": f"{len(wide['differs']):,} of {wide['results']:,} differ", "note": note}


def paired(after, before):
    """The ratio of two lists of times by round, with a 95% interval from Student's t on its logarithm."""
    logs = [math.log(a / b) for a, b in zip(after, before) if a and b]
    middle = statistics.fmean(logs)
    half = STUDENT[len(logs) - 2] * statistics.stdev(logs) / math.sqrt(len(logs)) if len(logs) > 1 else math.inf
    return {"ratio": math.exp(middle), "low": math.exp(middle - half), "high": math.exp(middle + half)}


def performance_trial(report, path):
    """Compare only complete, matched rounds on the same machine."""
    suite = report.get("suite")
    rows = list(servo_render.rows(report))
    rounds = report.get("rounds") or len(report["results"]["series"]["scores"])
    for row in rows:
        samples = row.pop("samples")
        if {"trial", "series"} <= samples.keys() and 2 <= rounds <= len(STUDENT) + 1:
            row["change"] = paired(samples["trial"], samples["series"])
    scores = {name: statistics.median(result["scores"]) for name, result in report.get("results", {}).items()
              if len(result["scores"]) == rounds and all(result["scores"])}
    name = report.get("name") or (servo_benchmarks.SUITES[suite]["name"] if suite else "Rendering")
    return {"name": name, "suite": suite, "rounds": rounds, "scores": scores, "rows": rows,
            "source": REPOSITORY + "servo/results/trials/" + path.name,
            "prefs": report.get("prefs", {}), "builds": report.get("builds", {}),
            "args": report.get("servo_args", []),
            **{key: report[key] for key in ("date", "stage", "machine", "browsers")}}


def performance_trials(directory=servo_render.TRIALS):
    """Opt-in runs live outside the series history."""
    order = {"speedometer": 0, "jetstream": 1, None: 2, "pageload": 3}
    trials = [performance_trial(report, path) for path in sorted(directory.glob("*.json"))
              for report in servo_render.views(json.loads(path.read_text()))]
    return sorted(trials, key=lambda item: order.get(item["suite"], len(order)))


def speed_changes(run, before):
    """The suites whose times moved by at least 5% since the run before, with no overlap between the rounds."""
    slower, faster = [], []
    old = before["results"]["series"]["ms"]
    for name, times in run["results"]["series"]["ms"].items():
        after = [time for time in times if time]
        if not (earlier := [time for time in old.get(name, ()) if time]):
            continue
        ratio = statistics.median(after) / statistics.median(earlier)
        if ratio >= 1.05 and min(after) > max(earlier):
            slower.append({"name": name, "ratio": ratio})
        elif ratio <= 1 / 1.05 and max(after) < min(earlier):
            faster.append({"name": name, "ratio": ratio})
    return {"slower": sorted(slower, key=lambda row: -row["ratio"]), "faster": sorted(faster, key=lambda row: row["ratio"])}


def browser_name(browser, version):
    """The name and version to show, such as Chrome 159. Chrome's other numbers say little."""
    found = re.search(r"\d+(\.\d+)*", version)
    number = found[0].split(".")[0] if found and browser == "chrome" else found and found[0]
    return " ".join(filter(None, (browser.capitalize(), number)))


def speed(name, history, index):
    """Keep a single comparison browser throughout the chart.

    Unpatched Servo cannot load JetStream on the Mac. Use the WebKit view
    for the entire history if a run has no unpatched result.
    """
    other = "base" if all("base" in run["results"] for run in history["runs"]) else "safari"
    unequal = UNEQUAL if other == "base" else set()
    runs = []
    for run, before in zip(history["runs"], [None, *history["runs"]]):
        results = run["results"]
        rounds = range(len(results["series"]["scores"]))
        shared = [name for name in results["series"]["ms"] if name not in unequal and name in results[other]["ms"]]

        def typical(browser):
            """The geometric mean of the suites that both browsers run in full, for each round."""
            times = results[browser]["ms"]
            return [math.exp(statistics.fmean(math.log(times[name][number]) for name in shared))
                    if results[browser]["scores"][number] else None for number in rounds]

        row = {"stage": run["stage"], "number": index[run["stage"]], "date": run["date"], "machine": run["machine"],
               "servo": full_revision(run["stage"]),
               "browsers": {browser: browser_name(browser, run["browsers"][browser]) for browser in MAJOR if browser in results},
               "against": paired(typical("series"), typical(other)),
               **{browser: {"score": statistics.median(found), "low": min(found), "high": max(found), "rounds": len(found)}
                  # A score without every test can't stand beside the others.
                  for browser, result in results.items()
                  if not result.get("skipped") and (found := [score for score in result["scores"] if score])}}
        # Times from another machine don't show what the patches changed.
        if before and before["machine"] == run["machine"]:
            row.update(speed_changes(run, before))
        runs.append(row)
    newest = history["runs"][-1]["results"]
    suites = []
    for test in shared:
        times = {browser: result["ms"][test] for browser, result in newest.items() if test in result["ms"]}
        ratio = paired(times["series"], times[other])
        suites.append({"name": test, **ratio, "slower": ratio["low"] > 1 + SPEED_NOISE, "faster": ratio["high"] < 1 - SPEED_NOISE,
                       "ms": {browser: statistics.median(time for time in found if time) for browser, found in times.items()}})
    return {"key": name, "name": servo_benchmarks.SUITES[name]["name"], "against": other, "runs": runs,
            "note": REPOSITORY + "servo/notes/speedometer-history.md",
            "left_out": sorted(newest["series"]["ms"].keys() - set(shared)),
            "suites": sorted(suites, key=lambda row: (-row["ratio"], row["name"]))}


def speed_measure(timed):
    """The newest score of a benchmark, beside the other browsers' on the same machine."""
    newest = timed["runs"][-1]
    when = datetime.fromisoformat(newest["date"])
    base = f"scores {newest['base']['score']:.1f}" if "base" in newest else "has no score, because it does not finish every test"
    return {"score": newest["series"]["score"],
            "scores": {browser: newest[browser]["score"] for browser in MAJOR if browser in newest},
            "note": f"Higher is better. The median of {newest['series']['rounds']} runs at stage {newest['number']:,}. "
                    f"Unpatched Servo {base}. "
                    f"{newest['machine']['cpu']}, {newest['machine']['os']}, {when.day} {when:%B %Y}."}


def counted(name, counts):
    return {"name": name, **{key: counts[key] for key in COUNTS}}


def run_summary(name, results, browsers, groups, previous=None):
    passed = {test for test, status in results.items() if status == "PASS"}
    status = Counter(results.values())
    priority = groups["priority"]
    summary = {
        "name": name, "passed": len(passed), "priority": len(passed & priority),
        "broader": len(passed & groups["broader"]), "nightlies": len(passed & groups["nightlies"]),
        "timeouts": status["TIMEOUT"],
        "crashes": status["CRASH"], "skips": status["SKIP"],
        # What each browser passes that Servo fails, then the reverse.
        "against": {product: [len(browsers[product] - passed), len(passed - browsers[product])]
                    for product in PRODUCTS},
        "firefox_safari_misses": len(groups["firefox_safari"] - passed),
        "two_misses": len(groups["two"] - passed), "three_misses": len(groups["three"] - passed),
        "alone_pass": len(passed - groups["any"]), "alone_fail": len(groups["every"] - passed),
    }
    if previous is not None:
        gained, lost = passed - previous, previous - passed
        net = Counter(area(test) for test in gained)
        net.subtract(area(test) for test in lost)
        areas = sorted(net.items(), key=lambda item: (-item[1], item[0]))[:4]
        summary.update(gains=len(gained), losses=len(lost), priority_gains=len(gained & priority),
                       priority_losses=len(lost & priority),
                       areas=[[name, count] for name, count in areas if count > 0])
    return summary, passed


def focused(index, priority, inventory, keep=dict):
    """Count URL, assertion and crash changes for each measured build, and keep its changed statuses, before and after."""
    rows = []
    statuses = []
    for previous, measured in comparisons(focused_stages()):
        before, after = map(keep, load_pair(previous, measured[-1], inventory))
        delta = transitions(before, after, priority)
        statuses.append({test: (left, right) for test, _, occurrence, left, right in changes(before, after)
                         if not occurrence})
        rows.append({
            "first": measured[0]["name"], "last": measured[-1]["name"],
            "from": index[measured[0]["name"]], "to": index[measured[-1]["name"]],
            "urls": len(before),
            "before": sum(row[0] == "PASS" for row in before.values()),
            "after": sum(row[0] == "PASS" for row in after.values()),
            "gains": delta["url+"], "losses": delta["url-"],
            "priority_gains": delta["priority+"], "priority_losses": delta["priority-"],
            "sub_gains": delta["sub+"], "sub_losses": delta["sub-"],
            "left_crash": delta["crash-"], "new_crash": delta["crash+"],
            "new_timeout": delta["timeout+"], "new_error": delta["error+"],
        })
        if record := measured[-1].get("recorded_sources"):
            rows[-1].update(measured_base=record["stages"][0], replay_base=previous)
    return rows, statuses


def estimate(results, start, end, measured, statuses):
    """Apply the URL changes from the pairs after a full run, in series order.

    Pairs may use another platform or an earlier base, so a URL that one leaves
    unchanged says nothing new. Repeated gains count once. A pass in the full run
    stays if the page fails in another way after a pair and didn't pass before it either.
    Such a pair can have used a backend that never passes the page.
    """
    results = results.copy()
    for row, changed in zip(measured, statuses):
        if start < row["from"] and row["to"] <= end:
            results.update({test: right for test, (left, right) in changed.items()
                            if results.get(test) != "PASS" or "PASS" in (left, right)})
    return results


def interop_steps(tests, inventory, index, last_full, waiting, found=None, covered=None):
    """List the outcome changes of the Interop tests after the last full run, in the order the estimate applies its URLs."""
    done, _, extra = covered or (set(), set(), {name for name, *_ in waiting})
    start = index[found[1]["stages"][0]] if covered else last_full
    before, after = [], []
    for previous, measured in comparisons(focused_stages()):
        first, last = index[measured[0]["name"]], index[measured[-1]["name"]]
        early, late = last_full < first and last <= start, start < first
        if (early or late) and not done.issuperset(stage["name"] for stage in measured):
            changed = servo_interop_scores.outcome_changes(*load_pair(previous, measured[-1], inventory), tests)
            (before if early else after).append([changed])
    together = []
    if covered:
        _, data, *pair = found
        repeats = [(repeat["before"], {**repeat["before"], **repeat["changed"]}) for repeat in data["repeats"]]
        together = [[servo_interop_scores.repeated_changes([pair, *repeats], tests)]]
    pending = [servo_interop_scores.outcome_changes(*pair, tests) if pair
               else servo_interop_scores.claimed_changes(gained & tests, lost & tests)
               for name, gained, lost, pair in waiting if name in extra]
    return [*before, *together, *after, pending]


def combined_run(found, browsers, groups, keep=dict):
    """Summarize the matched full pair that applied the pending entries together."""
    index, data, *pair = found
    before, after = map(keep, pair)
    statuses = [{test: row[0] for test, row in rows.items()} for rows in (before, after)]
    left, passed = run_summary(data["stages"][0], statuses[0], browsers, groups)
    right, _ = run_summary(data["stages"][1], statuses[1], browsers, groups, passed)
    gained, lost = servo_combined.repeated(data, before, after)
    return {"before": left, "after": right, "entries": len(index["entries"]), "main": index["main"],
            "os": data["platform"]["os"], "repeats": len(data["repeats"]),
            "gains": len(gained), "losses": len(lost),
            "priority_gains": len(gained & groups["priority"]),
            "priority_losses": len(lost & groups["priority"]),
            "file": f"{REPOSITORY}servo/results/combined/{servo_combined.REPORT}"}, gained, lost


def recurring_crashes(rows, latest):
    """Return the stage the saved crash list was last examined at, and each page with what that found.

    The list names the stage in its `STAGE_observation` and `STAGE_evidence` columns.
    """
    examined = [name.removesuffix("_observation") for name in (rows[0] if rows else ()) if name.endswith("_observation")]
    if len(examined) != 1:
        raise ValueError("The recurring crash list needs one observation column")
    stage = examined[0]
    return stage, [{"url": row["url"], "nightly": row["nightly"], "examined": row[stage], "latest": latest[row["url"]],
                    "observation": row[f"{stage}_observation"], "evidence": row[f"{stage}_evidence"]} for row in rows]


def build(tentative=False):
    """Collect the page's data. The saved tables count tentative tests too, so a check against them asks for those."""
    keep = (lambda tests: tests) if tentative else settled
    inventory, browsers = reference()
    servo = keep(inventory)
    browsers = {product: keep(passed) for product, passed in browsers.items()}
    index = stages()
    priority, broader = targets(browsers)
    two, three = agreement(browsers)
    both, _ = firefox_safari(browsers)
    nightly_runs, nightlies = servo_latest.nightlies(priority)
    nightlies = keep(nightlies)
    groups = {"priority": priority, "broader": broader, "nightlies": nightlies, "firefox_safari": both,
              "two": two, "three": three,
              "any": set().union(*browsers.values()), "every": set.intersection(*browsers.values())}
    tests = set(servo)

    measured, changed = focused(index, priority, inventory, keep)
    nightly, nightly_passed = run_summary("nightly", servo, browsers, groups)
    runs = []
    passes = {}
    previous = None
    latest_rows = None
    last_platform = None
    full = list(local_runs())
    for entry, platform, rows in full:
        name = run_name(entry)
        statuses = {test: row[0] for test, row in keep(rows).items()}
        summary, passed = run_summary(name, statuses, browsers, groups, previous)
        summary["stage"] = index[entry["stage"]]
        summary["servo"] = full_revision(entry["stage"])
        # The page marks a run whose score also moved because its setup is another one.
        summary["setup"] = {key: platform.get(key) for key in SETUP}
        summary["changed"] = [key for key in SETUP if last_platform and platform.get(key) != last_platform.get(key)]
        last_platform = platform
        summary["file"] = f"{REPOSITORY}servo/results/full/{name}.json.xz"
        if runs:
            expected = estimate(latest_rows, runs[-1]["stage"], summary["stage"], measured, changed)
            expected, _ = run_summary(name, expected, browsers, groups)
            summary["estimated"] = {key: expected[key] for key in ("passed", "priority")}
        runs.append(summary)
        passes[name] = passed
        previous = passed
        latest_rows = statuses
    base, latest = passes["base"], previous
    last_full = runs[-1]

    # Patches can affect each other and URLs outside their pairs. This is not a score.
    landed = estimate(latest_rows, last_full["stage"], len(PINS["patches"]), measured, changed)
    expected, landed_passed = run_summary(PINS["patches"][-1]["name"], landed, browsers, groups, latest)
    unlanded = list(reports(inventory))
    waiting = [(name, keep(plus), keep(minus), pair is not None) for name, plus, minus, pair in unlanded]
    batches = Counter(measured_with().values())
    found = servo_combined.load(runs=full)
    together = None
    separate = waiting
    if covered := servo_combined.coverage(found[0]) if found else None:
        # One run of everything replaces the separate results of the patches it covers,
        # both pending and landed since. Other stages keep their own pairs.
        together, gained, lost = combined_run(found, browsers, groups, keep)
        done, still, extra = covered
        start = index[together["before"]["name"]]
        together.update(stage=start, landed=len(done), waiting=len(still))
        names = [stage["name"] for stage in PINS["patches"]]
        others = [(row, rows) for row, rows in zip(measured, changed)
                  if not done.issuperset(names[row["from"] - 1:row["to"]])]
        others = list(zip(*others)) or [(), ()]
        landed = estimate(latest_rows, last_full["stage"], start, *others)
        landed.update({**dict.fromkeys(gained, "PASS"), **dict.fromkeys(lost, "FAIL")})
        landed = estimate(landed, start, len(names), *others)
        separate = [entry for entry in waiting if entry[0] in extra]
    gained, lost = combine(separate)
    landed.update({**dict.fromkeys(gained, "PASS"), **dict.fromkeys(lost, "FAIL")})
    claimed, ahead = run_summary("pending", landed, browsers, groups, landed_passed)

    interop_data = interop()
    interop_tests = servo_interop_scores.scored_tests(servo_interop_scores.areas(interop_data))
    steps = interop_steps(interop_tests, inventory, index, last_full["stage"], unlanded, found, covered)

    dates = first_added()
    old = burndown(dates, priority, [*((run["name"], run["stage"], passes[run["name"]]) for run in runs),
                                     ("landed", len(PINS["patches"]), landed_passed), ("pending", None, ahead)])

    fixed, dropped = priority_changes(priority, latest, ahead)
    modules = defaultdict(Counter)
    areas = defaultdict(Counter)
    for test in tests:
        for key, table in ((top(test), modules), (area(test), areas)):
            counts = table[key]
            counts["urls"] += 1
            counts["nightly"] += test in nightly_passed
            counts["base"] += test in base
            counts["latest"] += test in latest
            counts["expected"] += test in ahead
            for product in PRODUCTS:
                counts[product] += test in browsers[product]
            if test in priority:
                counts["priority"] += 1
                counts["priority_pass"] += test in latest
                counts["priority_left"] += test not in ahead
                counts["priority_fixed"] += test in fixed
                counts["priority_lost"] += test in dropped
            for key, agreed in (("two", two), ("three", three)):
                if test in agreed:
                    counts[key] += 1
                    counts[key + "_misses"] += test not in latest
                    counts[key + "_left"] += test not in ahead
            counts["alone_pass"] += test in latest and test not in groups["any"]
            counts["alone_fail"] += test in groups["every"] and test not in latest
            counts["alone_left"] += test in groups["every"] and test not in ahead

    by_size = sorted(modules.items(), key=lambda item: (-item[1]["urls"], item[0]))
    folded = Counter()
    for _, counts in by_size[MODULES:]:
        folded.update(counts)
    module_rows = [counted(name, counts) for name, counts in by_size[:MODULES]]
    module_rows.append(counted(f"other ({len(by_size) - MODULES} directories)", folded))

    pending = [row for row in measured if row["from"] > last_full["stage"]]
    if any(row["from"] <= last_full["stage"] < row["to"] for row in measured):
        raise ValueError("A focused batch spans the last full run")
    for earlier, run in zip(runs, runs[1:]):
        within = [row for row in measured if earlier["stage"] < row["from"] and row["to"] <= run["stage"]]
        run["focused_gains"] = sum(row["gains"] for row in within)
        run["focused_losses"] = sum(row["losses"] for row in within)

    by_stage = {}
    for number, row in enumerate(measured):
        for stage in range(row["from"], row["to"] + 1):
            by_stage[stage] = number
    patch_rows = []
    for number, (title, note) in sorted(notes().items()):
        stage = PINS["patches"][number - 1]
        # A stage that upstream made unnecessary has no patch, and its note says so.
        files = stage["files"] or {"servo": "README.md"}
        patch_rows.append({
            "stage": number, "name": stage["name"], "title": title, "note": note,
            "file": REPOSITORY + "servo/" + files.get("servo", next(iter(files.values()))),
            "pair": by_stage.get(number),
        })

    with (RESULTS / "recurring.csv").open() as stream:
        examined, recurring = recurring_crashes(
            [row for row in csv.DictReader(stream) if row["url"] in latest_rows], latest_rows)
    crashes = [{"url": test, "nightly": servo[test], "estimate": landed[test],
                "browsers": [product for product in PRODUCTS if test in browsers[product]]}
               for test in sorted(latest_rows) if latest_rows[test] == "CRASH"]
    with (RESULTS / "blitz-overlap.csv").open() as stream:
        overlap = keep({row["url"]: row for row in csv.DictReader(stream)})
    # The overlap list also keeps one focused stage that no full run covers.
    blitz = {"urls": len(overlap), "nightly": len(overlap.keys() & nightly_passed),
             "runs": [[run["name"], run["stage"], len(overlap.keys() & passes[run["name"]])] for run in runs],
             "focused": [STAGE, index[STAGE],
                         sum(row[STAGE] == "PASS" for row in overlap.values())]}

    # The media backends are shown side by side and never added to a score.
    media = servo_media.load(inventory, browsers, keep)

    features = {name: {**row, "tests": sorted(keep(set(row["tests"])))}
                for name, row in servo_baseline.load()["features"].items()}
    timed = {name: speed(name, json.loads(path.read_text()), index)
             for name, path in servo_benchmarks.HISTORIES.items() if path.exists()}
    # The WebGL suite is outside the WPT inventory. It has its own section and one readiness check.
    webgl = webgl_suite(servo_extra_results.load(servo_extra_results.EXTRA / "webgl.tsv.gz"),
                        json.loads((servo_extra_results.EXTRA / "webgl.json").read_text()), index)
    focus = by_focus_area(focus_areas(), tests, priority, latest, ahead, browsers)
    numbered = full[-1][2]["acid/acid3/numbered-tests.html"][1]
    measures = {
        # Chrome and Safari pass all of these by definition, so Firefox is the one to compare with.
        "priority": {"passed": last_full["priority"], "expected": claimed["priority"], "urls": len(priority), "best": "firefox",
                     "browsers": {product: len(browsers[product] & priority) for product in MAJOR}},
        # Acid3 counts its hundred numbered tests. Its picture and Acid2's are judged apart, as whole pages.
        "acid3": {"value": "{} of {}".format(sum(status == "PASS" for _, status in numbered), len(numbered))},
        "acid_rendering": {"passed": len(ACID_PICTURES & latest), "expected": len(ACID_PICTURES & ahead), "urls": len(ACID_PICTURES),
                           "best": max(MAJOR, key=lambda product: len(ACID_PICTURES & browsers[product])),
                           "browsers": {product: len(ACID_PICTURES & browsers[product]) for product in MAJOR}},
        # Whole pages, as in the table of focus areas.
        "interop": {key: focus["totals"][0][key] for key in ("passed", "expected", "urls")},
        "crashes": {"count": last_full["crashes"], "unpatched": nightly["crashes"]},
        "timeouts": {"count": last_full["timeouts"], "unpatched": nightly["timeouts"]},
        "media": {key: sum(row[source] for row in media["areas"])
                  for key, source in (("passed", "gstreamer"), ("urls", "urls"))},
        "patches": {"count": len(PINS["patches"])},
        "webgl": webgl_measure(webgl),
        **site_measures(sampled := servo_sites.load()),
        "multiprocess": multiprocess_measure(servo_modes.load()),
        "speedometer": speed_measure(timed["speedometer"]),
        # Seconds to load recorded sites, beside Chrome and Firefox on the same machine.
        "pageload": servo_pageload.load(),
        "advisories": advisory_measure(json.loads(servo_advisories.SAVED.read_text())),
        "baseline": baseline_measure(features, {"servo": latest, "ahead": ahead, **browsers}),
        "jetstream": speed_measure(timed["jetstream"]) if "jetstream" in timed
        else benchmark_measure(json.loads(servo_benchmarks.SAVED.read_text()), "jetstream", index),
        "motionmark": benchmark_tests_measure(json.loads(servo_benchmarks.SAVED.read_text()), "motionmark"),
        "flaky": flaky_measure(servo_flaky.load(), index),
        "devtools": devtools_measure(json.loads(servo_devtools.SAVED.read_text()), [patch["name"] for patch in PINS["patches"]]),
        "footprint": footprint_measure(json.loads(servo_footprint.SAVED.read_text())),
        "isolation": isolation_measure([json.loads(path.read_text()) for path in sorted(ISOLATION.glob("*.json"))],
                                       [patch["name"] for patch in PINS["patches"]]),
        "privacy": privacy_measure(json.loads(servo_privacy.SAVED.read_text())),
        "releases": release_measure(json.loads(servo_releases.SAVED.read_text())),
        "sanitizer": sanitizer_measure(json.loads(servo_sanitizer.SAVED.read_text()), index),
        "screenreader": screenreader_measure(json.loads(servo_screenreader.SAVED.read_text())),
        "site_reports": site_report_measure(json.loads(servo_site_reports.SAVED.read_text())),
        "tls": tls_measure(servo_tls.load()),
    }

    # Split the URLs at least two browsers pass by exactly which ones pass.
    combinations = defaultdict(Counter)
    for test in two:
        counts = combinations[tuple(product for product in MAJOR if test in browsers[product])]
        counts["urls"] += 1
        counts["misses"] += test not in latest
    combinations = [{"browsers": list(key), **counts}
                    for key, counts in sorted(combinations.items(), key=lambda item: (-len(item[0]), item[0]))]

    public = [{"product": product, "version": run["browser_version"],
               "os": f"{run['os_name']} {run['os_version']}",
               "url": f"https://wpt.fyi/results/?run_id={run['id']}",
               "passed": len(nightly_passed) if product == "servo" else len(browsers[product])}
              for product, run in BROWSERS.items()]

    return {
        "updated": updated(),
        "pins": {key: PINS[key] for key in ("servo", "stylo", "taffy", "wpt")},
        "previous_servo": PREVIOUS["servo"],
        "patches": len(PINS["patches"]),
        "platform": platform,
        "totals": {"urls": len(tests), "tentative": len(inventory) - len(tests),
                   "priority": len(priority), "broader": len(broader),
                   "nightlies": len(nightlies),
                   "firefox_safari": len(both), "two": len(two), "three": len(three),
                   "every": len(groups["every"]),
                   "browsers": {product: {"passed": len(urls), "priority": len(urls & priority),
                                          "broader": len(urls & broader)}
                                for product, urls in browsers.items()}},
        "nightly": nightly, "runs": runs, "public": public, "nightlies": nightly_runs,
        "history": servo_latest.history(latest, ahead, priority),
        "combinations": combinations, "alone": sorted(latest - groups["any"]),
        "pending": {"pairs": len(pending), "first": last_full["stage"] + 1,
                    "last": len(PINS["patches"]), "last_name": PINS["patches"][-1]["name"],
                    **{key: sum(row[key] for row in pending)
                       for key in ("gains", "losses", "priority_gains", "priority_losses")}},
        "estimate": expected,
        "waiting": {**claimed, "together": together, "patches": sum(batches.values()),
                    "unknown": sorted(batches.keys() - {entry[0] for entry in waiting}), "entries": [
            {"name": name, "patches": batches[name], "gains": len(plus), "losses": len(minus), "measured": paired,
             "areas": sorted(Counter(map(area, plus)).items(), key=lambda item: (-item[1], item[0]))[:3]}
            for name, plus, minus, paired in sorted(waiting, key=lambda entry: (-len(entry[1]), entry[0]))]},
        "ages": by_age(dates, priority, latest, ahead, browsers["firefox"]),
        "burndown": old,
        "focus": {**{key: interop_data[key] for key in ("date", "wpt")}, **focus},
        # The official scores count tentative tests, so these do too.
        "interop_scores": servo_interop_scores.load(interop_data, full, steps),
        "positions": servo_positions.summary(servo_positions.load(), features, tests,
                                             {"servo": ahead, **{product: browsers[product] for product in MAJOR}}, inventory),
        "removals": by_removal(json.loads(REMOVALS.read_text()), tests, priority, ahead, browsers),
        "readiness": readiness(json.loads(READINESS.read_text()), measures, modules, areas),
        "sites": sampled and {**sampled, "number": index[sampled["stage"]]},
        "safari_sites": safari_sites(json.loads(SAFARI_SITES.read_text())),
        "speed": list(timed.values()),
        "trials": performance_trials(),
        "modules": module_rows,
        "areas": [counted(name, counts) for name, counts in sorted(areas.items())],
        "tops": [counted(name, counts) for name, counts in by_size],
        "focused": measured, "patch_list": patch_rows,
        "crashes": crashes, "recurring": recurring,
        "recurring_stage": {"name": examined, "stage": index[examined]}, "blitz": blitz,
        "media": {**media, "number": index[media["stage"]]},
        "webgl": webgl,
    }


def write(directory, data=None):
    """Save the page beside the data it fetches."""
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "index.html").write_text(TEMPLATE.read_text())
    (directory / "data.json").write_text(
        json.dumps(data or build(), ensure_ascii=False, separators=(",", ":")) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / ".runs" / "servo-dashboard",
                        help="directory for index.html and data.json")
    write(parser.parse_args().out)


if __name__ == "__main__":
    main()
