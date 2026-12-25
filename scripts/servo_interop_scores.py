"""Score Servo on each year of the Interop project the way wpt.fyi scores the other browsers.

A test scores the share of its assertions that pass, out of 1,000 and rounded down. A focus area
averages its tests and a year averages its areas, rounded down again. The method is from
https://github.com/web-platform-tests/results-analysis/blob/main/interop-scoring/main.js

There are three differences. A test that a run doesn't have is left out instead of scoring zero,
because tests have moved since the older years closed. The investigations, which were a tenth of
the 2022 score, are left out because nobody scored Servo on them. Tentative tests stay in, unlike
in the rest of the dashboard, because the official scores count them.

The scores of public runs come from a saved copy, which this rewrites:

    python3 scripts/servo_interop.py --scores
"""
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import date, datetime, timedelta, timezone
import io
import json
import lzma
from urllib.request import urlopen

from compare import outcomes
from parity import changes
from servo_latest import API, fetch, newest
from servo_score import BROWSERS, PINS, RESULTS, run_name

SCORES = RESULTS / "interop-scores.json.xz"
OFFICIAL = "https://wpt.fyi/static/interop-{}-stable.csv"
# The current year grows here until wpt.fyi closes it and keeps its own copy.
CURRENT = "https://raw.githubusercontent.com/web-platform-tests/results-analysis/gh-pages/data/interop-{0}/interop-{0}-stable-v2.csv"
COMPARED = ("chrome", "firefox", "safari")
# Older summaries of Servo runs don't separate the harness status from the assertions.
FIRST_NIGHTLY = datetime(2023, 7, 1, tzinfo=timezone.utc)
NIGHTLY_DAYS = 30
OFFICIAL_DAYS = 14
# For some days in October 2025 every reftest of the public Servo runs ended in an error, 46% of all
# tests. Other runs stay near 7%. A run past this share says nothing about Servo.
BROKEN = 0.3


def areas(data):
    """Return the tests of each area that counted, by year. Areas that a later year only kept an eye on are left out."""
    return {year: {key: (name, set().union(*(data["labels"][label] for label in labels)))
                   for key, (name, labels, scored) in found.items() if scored}
            for year, found in data["years"].items()}


def scored_tests(years):
    return set().union(*(tests for found in years.values() for _, tests in found.values()))


def test_score(passed, status, total):
    return 1000 * passed // total if total else 1000 * (status == "PASS")


def summary_scores(summary):
    """Score each test in a wpt.fyi summary."""
    return {test.removeprefix("/"): test_score(row["c"][0], "PASS" if row["s"] == "P" else "", row["c"][1])
            for test, row in summary.items()}


def local_scores(rows):
    """Score each test in one of our full runs."""
    return {test: test_score(sum(result == "PASS" for _, result in assertions), status, len(assertions))
            for test, (status, assertions) in rows.items()}


def outcome_changes(before, after, tests):
    """Map each harness result and assertion that differs in a pair to its result before and after."""
    before, after = ({test: rows[test] for test in rows.keys() & tests} for rows in (before, after))
    return {(test, name, occurrence): (left, right) for test, name, occurrence, left, right in changes(before, after)}


def claimed_changes(gained, lost):
    """Give the harness results that a list of whole pages stands for. It says nothing about single assertions."""
    return {**{(test, "", 0): ("FAIL", "PASS") for test in gained}, **{(test, "", 0): ("PASS", "FAIL") for test in lost}}


def repeated_changes(pairs, tests):
    """Keep the results that start or stop passing in the first pair and in every repeat of it."""
    first, *repeats = [{key: change for key, change in outcome_changes(*pair, tests).items() if "PASS" in change}
                       for pair in pairs]
    return {key: change for key, change in first.items()
            if all(key in other and (other[key][1] == "PASS") == (change[1] == "PASS") for other in repeats)}


def advance(rows, together):
    """Apply changes that were measured apart but land together. A result that any of them loses is lost.

    A pass stays when a pair has no pass before or after, because that pair can have used another platform.
    A page that starts to pass has every assertion pass, even those that its pair never saw fail.
    """
    merged = {}
    for changed in together:
        for key, (left, right) in changed.items():
            rank = 2 if left == "PASS" else right == "PASS"
            if rank >= merged.get(key, (0,))[0]:
                merged[key] = rank, right
    rows = dict(rows)
    touched = {}
    for (test, name, occurrence), (rank, right) in merged.items():
        found = touched.setdefault(test, {(key, number): status for (_, key, number), status in outcomes(test, rows[test])})
        if rank or found.get((name, occurrence)) != "PASS":
            found[name, occurrence] = right
    for test, found in touched.items():
        status = found.pop(("", 0))
        # A result is empty when the assertion is gone.
        rows[test] = status, [(name, "PASS" if status == "PASS" else result)
                              for (name, _), result in found.items() if result]
    return rows


def broken(summary):
    return sum(row["s"] == "E" for row in summary.values()) > BROKEN * len(summary)


def area_scores(scores, found):
    """Average the tests of each area that the run has."""
    result = {}
    for key, (_, tests) in found.items():
        if have := [scores[test] for test in tests if test in scores]:
            result[key] = sum(have) // len(have)
    return result


def year_score(by_area):
    return sum(by_area.values()) // len(by_area)


def official(text, found):
    """Read the published scores of a year, about every two weeks and on its last day."""
    rows = list(csv.DictReader(io.StringIO(text)))
    kept, last = [], None
    for row in rows:
        day = date.fromisoformat(row["date"])
        if last is None or (day - last).days >= OFFICIAL_DAYS or row is rows[-1]:
            kept.append([row["date"], *(year_score({key: int(row[f"{product}-{key}"]) for key in found})
                                        for product in COMPARED)])
            last = day
    return kept


def save(data, path=SCORES):
    """Fetch the published scores, and score the pinned run of each browser and the Servo nightlies."""
    years = areas(data)

    def text(url):
        with urlopen(url, timeout=60) as response:
            return response.read().decode()

    def published(year):
        return official(text((CURRENT if year == max(years) else OFFICIAL).format(year)), years[year])

    def pinned(product):
        run = fetch(f"{API.removesuffix('?')}/{BROWSERS[product]['id']}")
        if run["full_revision_hash"] != PINS["wpt"]:
            raise ValueError(f"The {product} run is not at the pinned WPT revision")
        scores = summary_scores(fetch(run["results_url"]))
        return {year: area_scores(scores, found) for year, found in years.items()}

    def nightly(time):
        run, summary = newest("servo", "experimental", time)
        if broken(summary):
            return None
        scores = summary_scores(summary)
        return {**{key: run[key] for key in ("date", "version", "url")},
                "scores": {year: year_score(area_scores(scores, found)) for year, found in years.items()}}

    now = datetime.now(timezone.utc)
    times = [now - timedelta(days=NIGHTLY_DAYS * back) for back in range((now - FIRST_NIGHTLY).days // NIGHTLY_DAYS + 1)]
    with ThreadPoolExecutor(4) as pool:
        runs = pool.map(nightly, reversed(times))
        saved = {"reference": PINS["reference_sha256"], "areas": data["wpt"], "checked": now.strftime("%Y-%m-%d"),
                 "official": dict(zip(years, pool.map(published, years))),
                 "pinned": dict(zip(BROWSERS, pool.map(pinned, BROWSERS))),
                 # With no run in between, two dates find the same one.
                 "nightlies": list({run["url"]: run for run in runs if run}.values())}
    path.write_bytes(lzma.compress(json.dumps(saved, separators=(",", ":")).encode(), preset=9))


def load(data, full, steps=(), path=SCORES):
    """Return the saved scores beside those of our own full runs, and an estimate after later changes.

    Each step holds changes that apply together, on top of the step before.
    """
    saved = json.loads(lzma.decompress(path.read_bytes()))
    if (saved["reference"], saved["areas"]) != (PINS["reference_sha256"], data["wpt"]):
        raise ValueError("The reference results or the Interop areas changed. Run scripts/servo_interop.py --scores")
    years = areas(data)
    runs = []
    for entry, _, rows in full:
        scores = local_scores(rows)
        latest = {year: area_scores(scores, found) for year, found in years.items()}
        runs.append({"name": run_name(entry), "scores": {year: year_score(found) for year, found in latest.items()}})
    tests = scored_tests(years)
    ahead = {test: row for test, row in rows.items() if test in tests}
    for step in steps:
        ahead = advance(ahead, step)
    scores = local_scores(ahead)
    pinned = {**saved["pinned"], "local": latest,
              "ahead": {year: area_scores(scores, found) for year, found in years.items()}}
    return {"checked": saved["checked"], "official": saved["official"], "nightlies": saved["nightlies"], "runs": runs,
            "years": {year: {"scores": {name: year_score(scores[year]) for name, scores in pinned.items()},
                             "areas": [{"name": name, "tests": len(tests),
                                        "scores": {product: scores[year].get(key) for product, scores in pinned.items()}}
                                       for key, (name, tests) in found.items()]}
                      for year, found in years.items()}}
