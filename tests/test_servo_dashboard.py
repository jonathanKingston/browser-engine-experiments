import csv
from pathlib import Path
import json
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_dashboard import (
    REMOVALS, build, burndown, by_age, by_removal, estimate, first_added, priority_changes, run_summary, write,
)
from servo_score import DATA, PINS, PRODUCTS, RESULTS, reference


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

    def test_estimate_counts_each_url_once_and_only_after_the_full_run(self):
        results = {"a": "FAIL", "b": "PASS", "c": "PASS", "d": "FAIL"}
        measured = [{"from": n, "to": n} for n in (1, 2, 3, 4)]
        # The full run already covers the first pair, and the last is beyond the estimate.
        statuses = [{"d": "PASS"}, {"a": "PASS", "b": "CRASH"}, {"a": "PASS", "b": "PASS"}, {"c": "FAIL"}]
        self.assertEqual(estimate(results, 1, 3, measured, statuses),
                         {"a": "PASS", "b": "PASS", "c": "PASS", "d": "FAIL"})
        self.assertEqual(results["a"], "FAIL")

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

    def test_saved_results_add_up(self):
        data = build()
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
        self.assertEqual(totals["firefox_safari"], 94029)
        self.assertEqual([run["product"] for run in data["nightlies"]], ["chrome", "safari"])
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

        # The same figures appear in the saved tables.
        with (RESULTS / "areas.csv").open() as stream:
            saved = {row["area"]: row for row in csv.DictReader(stream)}
        self.assertEqual({row["name"]: [row[key] for key in ("urls", "latest", "priority", "priority_pass",
                                                            "chrome", "safari", "firefox", "ladybird")]
                          for row in data["areas"]},
                         {name: [int(row[key]) for key in ("urls", "servo", "priority", "priority_pass",
                                                          "chrome", "safari", "firefox", "ladybird")]
                          for name, row in saved.items()})
        self.assertEqual({run["name"]: [run[key] for key in ("priority", "broader", "passed", "timeouts",
                                                            "crashes", "skips")]
                          for run in data["runs"]},
                         {name: [count(cell) for cell in cells]
                          for name, cells in table("progress.md", "| Local [").items()})
        self.assertEqual({row["last"] if row["first"] == row["last"] else f"{row['first']} – {row['last']}":
                          [row[key] for key in ("before", "after", "gains", "losses", "priority_gains",
                                                "priority_losses", "sub_gains", "sub_losses",
                                                "left_crash", "new_crash")]
                          for row in data["focused"]},
                         {name: [count(cell) for cell in cells]
                          for name, cells in table("focused.md", "| [").items()})

        waiting = data["waiting"]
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
        removals = data["removals"]
        self.assertEqual(removals["total"]["urls"] - removals["total"]["expected"], len(removals["pages"]))
        for number, row in enumerate(removals["features"]):
            self.assertEqual(row["urls"] - row["expected"], sum(number in of for _, of, _ in removals["pages"]))
        # The dates cover exactly the pages both browsers pass at the pinned WPT revision.
        self.assertEqual(len(first_added()), totals["priority"])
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


if __name__ == "__main__":
    unittest.main()
