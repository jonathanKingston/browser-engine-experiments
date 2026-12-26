from collections import Counter
import csv
from pathlib import Path
import json
import math
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_dashboard import (
    READINESS, REMOVALS, advisory_measure, baseline_measure, benchmark_measure, benchmark_tests_measure, browser_name, build, burndown,
    by_age, by_removal, devtools_measure, estimate,
    first_added, flaky_measure, footprint_measure, isolation_measure, priority_changes, privacy_measure, readiness, safari_sites,
    multiprocess_measure, paired, recurring_crashes, release_measure, run_summary, sanitizer_measure, screenreader_measure, site_measures,
    site_report_measure, speed, speed_changes, tls_measure, webgl_measure, webgl_suite, write,
)
from servo_dashboard import TEMPLATE
from servo_score import DATA, PINS, PRODUCTS, RESULTS, reference, settled
from setup import ROOT


def table(name, start):
    """Map each linked name in a saved Markdown table to its other cells."""
    rows = {}
    for line in (RESULTS / name).read_text().splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if line.startswith(start) and "[" in cells[0]:
            rows[cells[0].split("[", 1)[1].split("]", 1)[0]] = cells[1:]
    return rows


def count(cell):
    return int(cell.split(" ", 1)[0].replace(",", ""))


class DashboardTests(unittest.TestCase):
    def test_top_areas_break_ties_by_name(self):
        results = {f"css/{name}/test.html": "PASS" for name in "fedcba"}
        results["css/e/other.html"] = "PASS"
        groups = dict.fromkeys(("priority", "broader", "nightlies", "firefox_safari", "two", "three", "any", "every"), set())
        browsers = dict.fromkeys(PRODUCTS, set())
        summary, _ = run_summary("current", results, browsers, groups, previous=set())
        self.assertEqual(summary["areas"], [["css/e", 2], ["css/a", 1], ["css/b", 1], ["css/c", 1]])

    def test_tentative_tests_are_known_by_file_or_folder(self):
        tests = {"a/b.html", "a/b.tentative.html?c", "a/tentative/b.html", "a/b-tentative.html"}
        self.assertEqual(settled(tests), {"a/b.html"})
        self.assertEqual(settled(dict.fromkeys(tests, "PASS")), {"a/b.html": "PASS"})

    def test_estimate_counts_each_url_once_and_only_after_the_full_run(self):
        results = {"a": "FAIL", "b": "PASS", "c": "PASS", "d": "FAIL"}
        measured = [{"from": n, "to": n} for n in (1, 2, 3, 4)]
        # The full run already covers the first pair, and the last is beyond the estimate.
        statuses = [{"d": ("FAIL", "PASS")}, {"a": ("FAIL", "PASS"), "b": ("PASS", "CRASH")},
                    {"a": ("FAIL", "PASS"), "b": ("CRASH", "PASS")}, {"c": ("PASS", "FAIL")}]
        self.assertEqual(estimate(results, 1, 3, measured, statuses),
                         {"a": "PASS", "b": "PASS", "c": "PASS", "d": "FAIL"})
        self.assertEqual(results["a"], "FAIL")
        # A pair on a backend that never passes the page can't take a pass away.
        self.assertEqual(estimate(results, 1, 2, measured, [{}, {"a": ("FAIL", "TIMEOUT"), "b": ("FAIL", "TIMEOUT")}]),
                         {**results, "a": "TIMEOUT"})

    def test_paired_times_use_the_rounds_both_have(self):
        found = paired([2, None, 2.2, 1.8], [1, 5, 1, 1])
        self.assertAlmostEqual(found["ratio"], (2 * 2.2 * 1.8) ** (1 / 3))
        self.assertTrue(found["low"] < 1.8 and found["high"] > 2.2)

    def test_speed_changes_need_rounds_that_do_not_overlap(self):
        def run(**ms):
            return {"results": {"series": {"ms": ms}}}

        before = run(A=[100, 101], B=[100, 130], C=[100, 101], D=[100, 101])
        after = run(A=[110, None], B=[125, 126], C=[103, 104], D=[80, 81], E=[5, 5])
        found = speed_changes(after, before)
        self.assertEqual([row["name"] for row in found["slower"]], ["A"])
        self.assertEqual([row["name"] for row in found["faster"]], ["D"])

    def test_equal_gains_and_losses_keep_their_own_urls(self):
        priority = {"fixed", "lost", "stable"}
        latest = {"lost", "stable", "outside"}
        ahead = {"fixed", "stable", "extra"}
        self.assertEqual(priority_changes(priority, latest, ahead), ({"fixed"}, {"lost"}))

    def test_ages_split_css_and_keep_pages_without_a_date(self):
        dates = {"css/old": "2012-12-31", "css/new": "2013-01-01", "dom/old": "2010-05-01", "dom/fixed": "2010-01-01"}
        ages = by_age(dates, {*dates, "dom/undated"}, {"css/old"}, {"dom/fixed"}, {"dom/old"})
        rows = {row["name"]: row for row in ages["rows"]}
        self.assertEqual(rows["to 2012"], {"name": "to 2012",
                                           "css": {"urls": 1, "misses": 0, "left": 1, "firefox": 0},
                                           "other": {"urls": 2, "misses": 2, "left": 1, "firefox": 1}})
        self.assertEqual(rows["2013–14"]["css"]["left"], 1)
        self.assertEqual(rows["unknown"]["other"]["left"], 1)
        self.assertEqual(ages["oldest"]["other"], [("2010-05-01", "dom/old"), ("unknown", "dom/undated")])

    def test_burndown_follows_only_old_pages(self):
        dates = {"css/old": "2016-12-31", "css/new": "2017-01-01", "dom/old": "2010-05-01"}
        old = burndown(dates, {*dates, "dom/undated"}, [("base", 0, set()), ("next", 5, {"css/old", "css/new"})])
        self.assertEqual([old["css"], old["other"]], [1, 1])
        self.assertEqual(old["points"], [{"name": "base", "stage": 0, "css": 1, "other": 1},
                                         {"name": "next", "stage": 5, "css": 0, "other": 1}])

    def test_removals_count_a_shared_page_once_and_drop_pages_wpt_no_longer_has(self):
        feature = {"plan": "", "links": []}
        data = {"checked": "", "source": "", "features": [{"name": "one", "tests": ["a", "b", "gone"], **feature},
                                                          {"name": "two", "tests": ["b", "c"], **feature}]}
        browsers = {"chrome": {"b", "c"}, "firefox": set(), "safari": {"b"}}
        removals = by_removal(data, {"a", "b", "c", "d"}, {"b"}, {"a", "d"}, browsers)
        self.assertEqual([row["urls"] for row in removals["features"]], [2, 2])
        self.assertEqual(removals["total"], {"urls": 3, "expected": 1, "priority_left": 1,
                                             "chrome": 2, "firefox": 0, "safari": 1})
        self.assertEqual(removals["pages"], [["b", [0, 1], ["chrome", "safari"]], ["c", [1], ["chrome"]]])

    def test_every_removal_is_a_pinned_test(self):
        features = json.loads(REMOVALS.read_text())["features"]
        tests = set(reference()[0])
        for feature in features:
            self.assertTrue(feature["tests"] and tests.issuperset(feature["tests"]), feature["name"])

    def test_readiness_adds_up_directories_and_leaves_gaps_empty(self):
        modules = {"wasm": Counter(urls=4, latest=2, chrome=3, firefox=4, safari=1)}
        areas = {"css/css-text": Counter(urls=6, latest=5, chrome=6, firefox=2, safari=1)}
        checks = [{"name": "Sum", "directories": ["wasm", "css/css-text"], "link": "servo/acid3.md"},
                  {"name": "Measure", "measure": "crashes"},
                  {"name": "Gap", "state": "running", "link": "https://example.com/"}]
        summed, measured, gap = readiness([{"name": "Group", "checks": checks}], {"crashes": {"count": 1}},
                                          modules, areas)[0]["checks"]
        self.assertEqual([summed[key] for key in ("passed", "urls", "best")], [7, 10, "chrome"])
        self.assertEqual(summed["browsers"], {"chrome": 9, "firefox": 6, "safari": 2})
        self.assertEqual(summed["link"].split("/blob/main/")[1], "servo/acid3.md")
        self.assertEqual(measured, {"name": "Measure", "count": 1})
        self.assertEqual(gap, checks[2])
        with self.assertRaisesRegex(ValueError, "wasn"):
            readiness([{"name": "Group", "checks": [{"name": "Typo", "directories": ["wasn"]}]}], {}, modules, areas)

    def test_site_checks_stay_empty_until_a_run_is_saved(self):
        self.assertEqual(site_measures(None), {"sites": {}, "site_failures": {}})
        row = dict.fromkeys(("load", "error"), 0)
        # A hang counts only on a site Chrome shows.
        rows = {"servo": {**row, "timeout": 5, "crash": 1, "shown": 60, "stuck": 4},
                "nightly": {**row, "timeout": 7, "crash": 4, "shown": 50, "stuck": 9},
                "chrome": {**row, "timeout": 0, "crash": 0, "shown": 80, "stuck": 0},
                "firefox": {**row, "timeout": 1, "crash": 0, "shown": 78, "stuck": 1}}
        found = site_measures({"counts": {"sites": 100, "reference": 80, "browsers": rows}})
        # Chrome reaches every site in the share by definition, so Firefox is the one to compare with.
        self.assertEqual(found["sites"], {"passed": 60, "urls": 80, "best": "firefox",
                                          "browsers": {"chrome": 80, "firefox": 78}})
        self.assertEqual(found["site_failures"], {"count": 4, "unpatched": 9})
        del rows["nightly"], rows["firefox"]
        found = site_measures({"counts": {"sites": 100, "reference": 80, "browsers": rows}})
        self.assertEqual(found, {"sites": {"passed": 60, "urls": 80, "browsers": {"chrome": 80}},
                                 "site_failures": {"count": 4}})

    def test_safari_sites_sums_up_only_sites_that_both_builds_laid_out(self):
        def visit(boxes, height):
            return {"status": "load", "boxes": boxes, "height": [height, 1000], "pixels": .01}
        sites = [{"url": "https://a.example/", "recorded": 200, "before": visit(.5, 1100), "after": visit(.95, 1010), "again": 1},
                 {"url": "https://b.example/", "recorded": 200, "before": visit(.7, 1000), "after": visit(.75, 1011), "again": .9},
                 {"url": "https://c.example/", "recorded": 200, "before": {"status": "timeout"}, "after": visit(1, 1000), "again": 1},
                 {"url": "https://d.example/", "recorded": None}]
        found = safari_sites({"date": "2026-12-25", "webkit": "Safari 27", "sites": sites})
        self.assertEqual(found["compared"], 2)
        self.assertAlmostEqual(found["again"], .95)
        for run, boxes, close, heights in (("before", .6, 0, 1), ("after", .85, 1, 1)):
            self.assertAlmostEqual(found[run]["boxes"], boxes)
            self.assertEqual((found[run]["close"], found[run]["heights"]), (close, heights))
        self.assertNotIn("before", found["sites"][2])
        self.assertEqual(found["sites"][3], {"url": "https://d.example/", "answered": None})

    def test_advisory_check_counts_only_vulnerabilities(self):
        found = [{"kind": "vulnerability", "builds": ["base", "patched"]}, {"kind": "vulnerability", "builds": ["patched"]},
                 {"kind": "unmaintained", "builds": ["base", "patched"]}]
        self.assertEqual(advisory_measure({"found": found}), {"count": 2, "unpatched": 1})

    def test_benchmark_check_gives_the_series_score_beside_the_browsers_that_have_one(self):
        def result(*runs):
            return {"score": runs[len(runs) // 2] if runs else None, "runs": list(runs), "spread": 0.0858 if runs else None}

        suite = {"date": "2026-12-23", "stage": "new", "machine": {"os": "Ubuntu 24.04"},
                 "results": {"series": result(90.0, 93.5, 99.0), "base": result(), "chrome": result(170.0, 176.3, 180.0)}}
        found = benchmark_measure({"jetstream": suite}, "jetstream", {"base": 0, "new": 7})
        # Unpatched Servo stopped in a test, so it has no score to show.
        self.assertEqual((found["score"], found["scores"]), (93.5, {"chrome": 176.3}))
        self.assertEqual(found["note"], "Higher is better. The median of 3 complete runs at stage 7. The runs spread 8.6%. "
                         "Ubuntu 24.04, 23 December 2026. Unpatched Servo has no score, because it does not finish every test.")
        # A benchmark with no saved runs leaves its check without data.
        self.assertEqual(benchmark_measure({"jetstream": suite}, "motionmark", {"new": 7}), {})

    def test_benchmark_tests_check_counts_the_tests_that_run_to_the_end(self):
        def result(tests, **failures):
            return {"score": None, "tests": {test: {"score": 1} for test in tests}, "failures": failures}

        suite = {"results": {"series": result(["a", "b", "c"]), "chrome": result(["a", "b", "c"]),
                             # A test that failed in some runs still has a score, and one that never ran has none.
                             "base": result(["a", "b"], b={"runs": 1}, c={"runs": 5})}}
        self.assertEqual(benchmark_tests_measure({"motionmark": suite}, "motionmark"),
                         {"passed": 3, "urls": 3, "browsers": {"chrome": 3}, "best": "chrome"})
        suite["results"]["series"] = suite["results"].pop("base")
        self.assertEqual(benchmark_tests_measure({"motionmark": suite}, "motionmark")["passed"], 1)
        self.assertEqual(benchmark_tests_measure({}, "motionmark"), {})

    def test_baseline_check_counts_the_widely_available_features_with_pages(self):
        features = {"grid": {"level": "high", "mapped": 2, "javascript": False, "tests": ["a", "b"]},
                    "flex": {"level": "high", "mapped": 1, "javascript": False, "tests": ["c"]},
                    "array": {"level": "high", "mapped": 0, "javascript": True, "tests": []},
                    "popover": {"level": "low", "mapped": 1, "javascript": False, "tests": ["d"]}}
        passed = {"servo": {"a", "d"}, "chrome": {"a", "b", "c"}, "firefox": {"a", "b", "c", "d"}, "safari": {"c"}}
        found = baseline_measure(features, passed)
        # Half of a feature's pages are enough, and a feature with no page is left out.
        self.assertEqual({key: found[key] for key in ("passed", "urls", "browsers", "best")},
                         {"passed": 1, "urls": 2, "browsers": {"chrome": 2, "firefox": 2, "safari": 1}, "best": "chrome"})
        self.assertIn("newly available ones Servo passes 1 of 1. Another 1 features have no page", found["note"])

    def test_developer_tools_check_counts_the_newest_saved_stage(self):
        def panel(*reasons):
            return {"Console": {str(number): list(runs) for number, runs in enumerate(reasons)}}

        works, fails = ["", "", ""], ["no answer", "no answer", ""]
        saved = {"browsers": {"base": panel(works, fails, fails), "a": panel(works, fails, fails),
                              "b": panel(works, works, fails), "firefox": panel(works, works, works)}}
        self.assertEqual(devtools_measure(saved, ["a", "b", "c"]),
                         {"passed": 2, "urls": 3, "browsers": {"firefox": 3}, "best": "firefox"})

    def test_footprint_check_gives_the_memory_of_a_blank_page(self):
        def samples(page, key, values):
            return [{"page": page, "status": "ok", "browser": name, key: value}
                    for name, value in values.items() for _ in range(3)]

        saved = {"machine": {"cores": 4},
                 "sizes": {"servo": {"gzip": 75.3e6}, "chrome": {"gzip": 175e6}},
                 "samples": [*samples("blank", "peak_mb", {"servo": 206.3, "chrome": 387.9, "firefox": 499.8}),
                             *samples("images", "peak_mb", {"servo": 469.6, "chrome": 456.7, "firefox": 518.5}),
                             *samples("start", "paint_ms", {"servo": 116.2, "chrome": 223.9})]}
        found = footprint_measure(saved)
        self.assertEqual(found["value"], "206 MB with a blank page")
        self.assertIn("Chrome uses 388 MB and Firefox 500 MB. A page of images takes Servo 470 MB and Chrome 457 MB. "
                      "A blank page paints 116 ms after launch, Chrome's after 224 ms. "
                      "The whole build compressed is 75 MB, Chrome's 175 MB.", found["note"])

    def test_isolation_check_counts_what_holds_at_the_newest_saved_stage(self):
        def result(browser, build, mode, apart, locked):
            return {"browser": browser, "build": build, "modes": {mode: {
                "separation": {"tabs": apart, "frames": True}, "protection": {"filter": locked, "network": None}}}}

        saved = [result("chromium", "159", "default", True, True), result("servo", "old", "multiprocess", True, True),
                 result("servo", "new", "multiprocess", False, False), result("servo", "nightly-1", "multiprocess", True, True)]
        self.assertEqual(isolation_measure(saved, ["old", "middle", "new"]),
                         {"passed": 1, "urls": 4, "browsers": {"chrome": 3}, "best": "chrome"})

    def test_screen_reader_check_counts_the_series_with_accessibility_on(self):
        saved = {"series": {"passed": 36, "total": 155}, "series-default": {"passed": 0, "total": 155},
                 "nightly": {"passed": 30, "total": 155}, "chrome": {"passed": 150, "total": 155}}
        self.assertEqual(screenreader_measure(saved),
                         {"passed": 36, "urls": 155, "browsers": {"chrome": 150}, "best": "chrome"})

    def test_tls_check_counts_the_cases_that_match_chrome(self):
        rows = {name: {"matches": matches} for name, matches in (("servo", 27), ("base", 26), ("chrome", 43), ("firefox", 39))}
        # Chrome matches itself in every case, so Firefox is the one to compare with.
        self.assertEqual(tls_measure({"counts": {"cases": 43, "browsers": rows}}),
                         {"passed": 27, "urls": 43, "browsers": {"chrome": 43, "firefox": 39}, "best": "firefox"})

    def test_privacy_check_counts_the_checks_that_apply_and_stays_preliminary(self):
        def results(partitioning, https):
            return {"results": {"supercookies": {str(number): {"outcome": outcome} for number, outcome in enumerate(partitioning)},
                                "https": {str(number): {"outcome": outcome} for number, outcome in enumerate(https)}}}

        saved = {"preliminary": True, "browsers": {
            "servo": results(["pass", "fail", "unsupported"], ["fail", "fail"]),
            "chrome": results(["pass", "pass", "fail"], ["pass", "fail"])}}
        found = privacy_measure(saved)
        # A check Servo cannot run is left out of its total.
        self.assertEqual({key: found[key] for key in ("passed", "urls", "browsers", "best", "preliminary")},
                         {"passed": 1, "urls": 4, "browsers": {"chrome": 3}, "best": "chrome", "preliminary": True})
        self.assertIn("Servo passes 1 of 2 and Chrome 2 of 3.", found["note"])

    def test_flaky_check_gives_the_share_of_pages_that_differ_between_two_runs(self):
        def build(name, sample, runs, **pages):
            return {"build": name, "sample": sample, "runs": runs, "pages": pages}

        saved = [build("base", 10000, 2, a=["PASS", "FAIL"]),
                 build("old", 10000, 2, a=["PASS", "FAIL"], b=["OK", "TIMEOUT"], c=["OK", "ERROR"], d=["OK", "ERROR"]),
                 # Over three runs each of these pages differs in two of the three pairs, so two pages on average.
                 build("new", 10000, 3, a=["PASS", "FAIL", "FAIL"], b=["OK", "TIMEOUT", "OK"], c=["OK", "ERROR", "ERROR"]),
                 {**build("159", 100000, 2, e=["PASS", "FAIL"]), "browser": {"product": "chrome"}},
                 {**build("nightly", 100000, 2, e=["PASS", "FAIL"], f=["OK", "ERROR"], g=["OK", "ERROR"]), "browser": {"product": "servo"}}]
        found = flaky_measure(saved, {"base": 0, "old": 3, "new": 7})
        self.assertEqual(found["value"], "0.02% of pages")
        self.assertIn("a random sample of 10,000 at stage 7. The 95% interval is 0.005% to 0.073%.", found["note"])
        self.assertIn("Unpatched Servo: 0.010%, 0.002% to 0.057%. The two intervals overlap.", found["note"])
        self.assertTrue(found["note"].endswith("Runs on wpt.fyi: Chrome 0.001%, upstream Servo 0.003%."))

    def test_sanitizer_check_gives_the_memory_errors_of_the_newest_stage(self):
        def build(reports, **pages):
            return {"pages": pages, "kinds": dict(Counter(reports.values())),
                    "reports": {title: {"kind": kind} for title, kind in reports.items()}}

        builds = {"base-asan": build({}, fuzz=4, wpt=5), "base-tsan": build({"a": "data race"}, fuzz=2),
                  "old-asan": build({"e": "overflow", "f": "overflow"}, fuzz=4), "new-asan": build({"d": "overflow"}, fuzz=4, wpt=1200),
                  "new-tsan": build({"a": "data race", "b": "data race", "c": "lock order"}, fuzz=2)}
        pins = {"servo": "servo-pin", "wpt": "wpt-pin"}
        saved = {**pins, "builds": builds}
        found = sanitizer_measure(saved, {"base": 0, "old": 3, "new": 7}, pins)
        # The thread reports are in the note only, because their count changes with timing.
        self.assertEqual(found["value"], "1 memory error")
        self.assertFalse(found["historical"])
        self.assertIn("on 1,204 fuzz and WPT pages at stage 7. Unpatched Servo had 0 on 9 pages.", found["note"])
        self.assertIn("ThreadSanitizer reported 3 distinct problems on 2 pages and 1 for unpatched Servo.", found["note"])
        for key in ("servo", "wpt"):
            stale = sanitizer_measure({**saved, key: "older-pin"}, {"base": 0, "old": 3, "new": 7}, pins)
            self.assertTrue(stale["historical"])
            self.assertIn("pin differs from the active pins", stale["note"])
        # A stage that only ThreadSanitizer ran on is not the newest with a memory count.
        del builds["new-asan"]
        found = sanitizer_measure(saved, {"base": 0, "old": 3, "new": 7}, pins)
        self.assertEqual(found["value"], "2 memory errors")
        self.assertTrue(found["historical"])
        self.assertIn("4 later stages have no saved AddressSanitizer validation", found["note"])
        self.assertIn("on 4 fuzz and WPT pages at stage 3.", found["note"])
        self.assertNotIn("ThreadSanitizer", found["note"])

    def test_webgl_suite_counts_pages_whose_runs_all_pass(self):
        rows = [{"url": "/_webgl/conformance/a.html", "chromium": "OK 2/2", "base": "OK 2/2", "old": "OK 2/2", "new": "OK 2/2"},
                # One failing run of several is not a pass, and neither is a page with no assertions.
                {"url": "/_webgl/conformance/b.html", "chromium": "OK 1/1", "base": "OK 1/1", "old": "OK 1/1",
                 "new": "OK 1/1;TIMEOUT 0/1"},
                {"url": "/_webgl/conformance2/c.html", "chromium": "OK 3/3", "base": "ERROR 0/0", "old": "OK 3/3", "new": "OK 3/3"},
                {"url": "/_webgl/deqp/d.html", "chromium": "TIMEOUT 0/4", "base": "OK 4/4", "old": "OK 4/4", "new": "OK 4/4"}]
        about = {"date": "2026-12-23", "renderer": "Software."}
        suite = webgl_suite(rows, about, {"base": 0, "old": 3, "new": 7})
        self.assertEqual(suite, {**about, "stage": "new", "number": 7, "parts": [
            {"name": "Outside deqp", "pages": 3, "servo": 2, "base": 2, "chromium": 3},
            {"name": "deqp", "pages": 1, "servo": 1, "base": 1, "chromium": 0}]})
        # The readiness check leaves deqp out.
        self.assertEqual(webgl_measure(suite), {"passed": 2, "urls": 3, "browsers": {"chrome": 3}, "best": "chrome"})

    def test_release_and_site_report_checks_read_the_saved_counts(self):
        self.assertEqual(release_measure({"nightlies": {"built": {"30": 30, "90": 88}}}), {"value": "88 of 90 days"})
        reports = {str(number): {"open": number % 2 == 0, "created": "2026-10-0{}T00:00:00Z".format(number)}
                   for number in range(1, 4)}
        saved = {"first": "2026-10-01", "last": "2026-10-14", "reports": reports}
        self.assertEqual(site_report_measure(saved), {"value": "1.5 new a week"})

    def test_a_landing_check_does_not_replace_the_wide_comparison(self):
        self.assertEqual(multiprocess_measure({}), {})
        wide = {"stage": "a", "number": 1289, "pages": 4047, "results": 87201, "differs": [None] * 17,
                "tabs": {"cases": 21, "known": ["w", "x", "y", "z"], "wrong": ["v"]}}
        found = multiprocess_measure({"wide": wide})
        self.assertEqual(found["value"], "17 of 87,201 differ")
        self.assertIn("4,047 pages at stage 1,289 (a). 5 of 21 tab test cases failed.", found["note"])
        self.assertIn("No landing round", found["note"])
        batch = {"stage": "b", "number": 1300, "pages": 404, "results": 3663, "differs": [],
                 "tabs": {"cases": 21, "known": ["w", "x", "y", "z"], "wrong": []}}
        found = multiprocess_measure({"wide": wide, "batch": batch})
        self.assertEqual(found["value"], "17 of 87,201 differ")
        self.assertIn("0 of 3,663 differ, on 404 pages at stage 1,300 (b). Its pages leave out the known differences. "
                      "4 of 21 tab test cases failed.", found["note"])

    def test_crash_list_names_the_stage_it_was_examined_at(self):
        rows = [{"url": "a.html", "nightly": "CRASH", "later": "TIMEOUT", "other": "PASS",
                 "later_evidence": "log", "later_observation": "Hung"}]
        self.assertEqual(recurring_crashes(rows, {"a.html": "PASS"}), ("later", [{
            "url": "a.html", "nightly": "CRASH", "examined": "TIMEOUT", "latest": "PASS",
            "observation": "Hung", "evidence": "log"}]))
        with self.assertRaisesRegex(ValueError, "one observation"):
            recurring_crashes([{"url": "a.html", "nightly": "CRASH"}], {})
        # The page takes the stage from the data, so it shows another one without a change.
        self.assertNotIn("svgroot", TEMPLATE.read_text().split('<details id="recurring">')[1].split("</details>")[0])
        self.assertNotRegex(TEMPLATE.read_text(), r"r\.svgroot")

    def check_speed(self, speed):
        ratios = [row["ratio"] for row in speed["suites"]]
        self.assertEqual(ratios, sorted(ratios, reverse=True))
        # The time of all suites is the geometric mean of their own ratios.
        self.assertAlmostEqual(math.exp(sum(map(math.log, ratios)) / len(ratios)), speed["runs"][-1]["against"]["ratio"], places=3)
        for run in speed["runs"]:
            self.assertEqual(PINS["patches"][run["number"] - 1]["name"], run["stage"])
        for row in [*speed["suites"], *(run["against"] for run in speed["runs"])]:
            self.assertTrue(row["low"] <= row["ratio"] <= row["high"])
        self.assertFalse(set(speed["left_out"]) & {row["name"] for row in speed["suites"]})

    def test_browser_versions_are_short(self):
        self.assertEqual(browser_name("chrome", "Google Chrome 159.0.8154.112"), "Chrome 159")
        self.assertEqual(browser_name("firefox", "Mozilla Firefox 153.0.1"), "Firefox 153.0.1")
        self.assertEqual(browser_name("safari", "unknown"), "Safari")

    def test_speed_is_against_safari_when_unpatched_servo_has_no_run(self):
        def result(scores, **times):
            return {"scores": scores, "ms": times}

        results = {"series": result([10, 12], A=[4, 4], B=[2, 2]), "base": result([9, 9], A=[2, 2]),
                   "safari": result([20, None], A=[1, None], B=[1, None])}
        run = {"stage": "builtin", "date": "2026-12-25", "machine": {}, "browsers": dict.fromkeys(results, "27.0.1"), "results": results}
        found = speed("speedometer", {"runs": [run]}, {"builtin": 1})
        self.assertEqual((found["against"], found["left_out"], [row["name"] for row in found["suites"]]), ("base", ["B"], ["A"]))
        self.assertAlmostEqual(found["runs"][0]["against"]["ratio"], 2)
        self.assertEqual((found["runs"][0]["series"]["score"], found["runs"][0]["safari"]["rounds"]), (11, 1))
        self.assertEqual(found["suites"][0]["ms"], {"series": 4, "base": 2, "safari": 1})
        del results["base"]
        found = speed("jetstream", {"runs": [run]}, {"builtin": 1})
        self.assertEqual((found["against"], found["left_out"], len(found["suites"])), ("safari", [], 2))
        self.assertAlmostEqual(found["runs"][0]["against"]["ratio"], 8 ** 0.5)

    def test_saved_results_add_up(self):
        data = build()
        everything = build(tentative=True)
        latest = data["runs"][-1]
        totals = data["totals"]
        for rows in (data["areas"], data["tops"], data["modules"]):
            self.assertEqual(sum(row["urls"] for row in rows), totals["urls"])
            self.assertEqual(sum(row["latest"] for row in rows), latest["passed"])
            # The page ranks areas by the URLs Chrome and Safari both pass that Servo fails.
            self.assertEqual(sum(row["priority"] for row in rows), totals["priority"])
            self.assertEqual(sum(row["priority_pass"] for row in rows), latest["priority"])
            for product, counts in totals["browsers"].items():
                self.assertEqual(sum(row[product] for row in rows), counts["passed"])
            for key in ("two", "three"):
                self.assertEqual(sum(row[key] for row in rows), totals[key])
                self.assertEqual(sum(row[key + "_misses"] for row in rows), latest[key + "_misses"])
            self.assertEqual(sum(row["alone_pass"] for row in rows), len(data["alone"]))
            self.assertEqual(sum(row["alone_fail"] for row in rows), latest["alone_fail"])
        self.assertEqual(sum(row["nightly"] for row in data["tops"]), data["nightly"]["passed"])
        # Each browser's passes that Servo misses, less Servo's own extras, close the gap.
        for product, (misses, extra) in latest["against"].items():
            self.assertEqual(latest["passed"] + misses - extra, totals["browsers"][product]["passed"])
        self.assertEqual(sum(row["urls"] for row in data["combinations"]), totals["two"])
        self.assertEqual(sum(row["misses"] for row in data["combinations"]), latest["two_misses"])
        self.assertEqual(sum(row["urls"] for row in data["combinations"]
                             if {"chrome", "safari"} <= set(row["browsers"])), totals["priority"])
        self.assertEqual(everything["totals"]["firefox_safari"], 94029)
        self.assertEqual(totals["urls"] + totals["tentative"], everything["totals"]["urls"])
        self.assertNotIn("tentative", json.dumps([data[key] for key in ("alone", "ages", "focus", "removals", "crashes", "recurring")]))
        self.assertEqual([run["product"] for run in data["nightlies"]], ["chrome", "safari"])
        history = data["history"]
        self.assertEqual({run["product"] for run in history["runs"]}, {*PRODUCTS, "servo"})
        for passed in [history["local"], *(run["passed"] for run in history["runs"])]:
            self.assertTrue(0 < passed < history["urls"] < totals["urls"])
        for run in [data["nightly"], *data["runs"], data["estimate"], data["waiting"]]:
            self.assertLessEqual(run["nightlies"], min(run["passed"], totals["nightlies"]))
        for run in [data["nightly"], *data["runs"]]:
            self.assertGreaterEqual(run["firefox_safari_misses"], run["three_misses"])
            for product in ("firefox", "safari"):
                self.assertLessEqual(run["firefox_safari_misses"], run["against"][product][0])
        # Every pinned patch has its note and a focused pair, in order.
        self.assertEqual([p["name"] for p in data["patch_list"]], [p["name"] for p in PINS["patches"]])
        self.assertNotIn(None, [p["pair"] for p in data["patch_list"]])
        pending = [row for row in data["focused"] if row["from"] > latest["stage"]]
        self.assertEqual(data["pending"]["gains"], sum(row["gains"] for row in pending))
        # Every readiness check says how other browsers track it. A share has pages behind it.
        checks = [check for group in data["readiness"] for check in group["checks"]]
        self.assertEqual(len({check["name"] for check in checks}), len(checks))
        self.assertEqual([checks[0][key] for key in ("passed", "urls")], [latest["priority"], totals["priority"]])
        named = {check["name"]: check for check in checks}
        extensions = named["WebExtensions"]
        self.assertEqual(extensions["state"], "absent")
        self.assertTrue(extensions["link"].endswith("/servo/notes/webextensions.md"))
        self.assertFalse({"urls", "count", "seconds", "score", "value", "expected"} & extensions.keys())
        self.assertIn("Passwords and autofill", named)
        self.assertEqual(named["Acid3 score"]["value"], "100 of 100")
        self.assertEqual([named["Acid2 and Acid3 rendering"][key] for key in ("passed", "urls")], [2, 2])
        for check in checks:
            self.assertTrue(check["others"])
            self.assertIn(check.get("state"), (None, "running", "absent"))
            if "expected" in check:
                self.assertTrue(0 <= check["expected"] <= check["urls"])
            if "urls" in check:
                self.assertTrue(0 <= check["passed"] <= check["urls"] and check["urls"])
        for group in json.loads(READINESS.read_text()):
            for check in group["checks"]:
                if not check.get("link", "https://").startswith("https://"):
                    self.assertTrue((ROOT / check["link"]).exists(), check["link"])

        # With the tentative tests, the same figures appear in the saved tables.
        with (RESULTS / "areas.csv").open() as stream:
            saved = {row["area"]: row for row in csv.DictReader(stream)}
        self.assertEqual({row["name"]: [row[key] for key in ("urls", "latest", "priority", "priority_pass",
                                                            "chrome", "safari", "firefox", "ladybird")]
                          for row in everything["areas"]},
                         {name: [int(row[key]) for key in ("urls", "servo", "priority", "priority_pass",
                                                          "chrome", "safari", "firefox", "ladybird")]
                          for name, row in saved.items()})
        self.assertEqual({run["name"]: [run[key] for key in ("priority", "broader", "passed", "timeouts",
                                                            "crashes", "skips")]
                          for run in everything["runs"]},
                         {name: [count(cell) for cell in cells]
                          for name, cells in table("progress.md", "| Local [").items()})
        self.assertEqual({row["last"] if row["first"] == row["last"] else f"{row['first']} – {row['last']}":
                          [row[key] for key in ("before", "after", "gains", "losses", "priority_gains",
                                                "priority_losses", "sub_gains", "sub_losses",
                                                "left_crash", "new_crash", "new_timeout", "new_error")]
                          for row in everything["focused"]},
                         {name: [count(cell) for cell in cells]
                          for name, cells in table("focused.md", "| [").items()})

        waiting = data["waiting"]
        self.assertEqual(checks[0]["expected"], waiting["priority"])
        self.assertEqual([named["Interop focus areas"][key] for key in ("passed", "expected")],
                         [data["focus"]["totals"][0][key] for key in ("passed", "expected")])
        self.assertTrue(0 < history["ahead"] < history["urls"])
        for found in data["interop_scores"]["years"].values():
            self.assertTrue(0 <= found["scores"]["ahead"] <= 1000)
        ages = [row[side] for row in data["ages"]["rows"] for side in ("css", "other")]
        self.assertEqual(sum(row["urls"] for row in ages), totals["priority"])
        self.assertEqual(sum(row["misses"] for row in ages), totals["priority"] - latest["priority"])
        self.assertEqual(sum(row["left"] for row in ages), totals["priority"] - waiting["priority"])
        # The burndown ends on the same counts as the age groups it adds up.
        old = data["ages"]["rows"][:3]
        self.assertEqual([row["name"] for row in old], ["to 2012", "2013–14", "2015–16"])
        points = {point["name"]: point for point in data["burndown"]["points"]}
        for side in ("css", "other"):
            self.assertEqual(points[latest["name"]][side], sum(row[side]["misses"] for row in old))
            self.assertEqual(points["pending"][side], sum(row[side]["left"] for row in old))
        focus = data["focus"]
        self.assertEqual(focus["totals"][0]["left"], len(focus["pages"]))
        self.assertEqual(focus["totals"][0]["priority_left"],
                         sum({"chrome", "safari"} <= set(browsers) for _, _, browsers in focus["pages"]))
        for number, row in enumerate(focus["areas"]):
            self.assertEqual(row["left"], sum(number in areas for _, areas, _ in focus["pages"]))
            self.assertEqual(row["urls"], row["expected"] + row["left"])
        positions = data["positions"]
        for browser, row in positions["browsers"].items():
            groups = [row[key] for key in ("shipped", "supports", "unstated", "undecided", "opposes")]
            self.assertEqual(row["passed"] + sum(groups), positions["urls"])
            self.assertEqual(row["passed"], totals["browsers"][browser]["passed"])
            self.assertEqual(row["ceiling"], positions["urls"] - row["opposes"])
        removals = data["removals"]
        self.assertEqual(removals["total"]["urls"] - removals["total"]["expected"], len(removals["pages"]))
        for number, row in enumerate(removals["features"]):
            self.assertEqual(row["urls"] - row["expected"], sum(number in of for _, of, _ in removals["pages"]))
        # The dates cover exactly the pages both browsers pass at the pinned WPT revision.
        self.assertEqual(len(first_added()), everything["totals"]["priority"])
        for rows in (data["areas"], data["tops"]):
            left = {key: sum(row[key] for row in rows) for key in rows[0] if key != "name"}
            self.assertEqual(left["expected"], waiting["passed"])
            for row in rows:
                misses = row["priority"] - row["priority_pass"]
                self.assertLessEqual(row["priority_fixed"], misses)
                self.assertLessEqual(row["priority_lost"], row["priority_pass"])
                self.assertEqual(row["priority_left"], misses - row["priority_fixed"] + row["priority_lost"])
            self.assertEqual(left["priority_left"], left["priority"] - waiting["priority"])
            self.assertEqual([left["two_left"], left["three_left"], left["alone_left"]],
                             [waiting["two_misses"], waiting["three_misses"], waiting["alone_fail"]])
        for benchmark in data["speed"]:
            with self.subTest(benchmark["key"]):
                self.check_speed(benchmark)
        self.assertEqual(len(data["crashes"]), latest["crashes"])
        self.assertEqual(waiting["patches"], len(list((DATA / "pending").glob("*/"))))
        self.assertEqual(waiting["patches"], sum(row["patches"] for row in waiting["entries"]) + len(waiting["unknown"]))
        expected = data["estimate"]
        self.assertEqual(expected["passed"], latest["passed"] + expected["gains"] - expected["losses"])
        self.assertEqual(expected["name"], PINS["patches"][-1]["name"])
        self.assertTrue(all("estimated" in run for run in data["runs"][1:]))

        with tempfile.TemporaryDirectory() as folder:
            write(Path(folder), data)
            page = (Path(folder) / "index.html").read_text()
            self.assertIn("fetch('data.json')", page)
            saved = json.loads((Path(folder) / "data.json").read_text())
            self.assertEqual(saved["runs"][-1]["passed"], latest["passed"])
        self.assertEqual(data["recurring_stage"], {"name": "svgroot", "stage": 159})
        self.assertEqual(set(data["recurring"][0]), {"url", "nightly", "examined", "latest", "observation", "evidence"})


if __name__ == "__main__":
    unittest.main()
