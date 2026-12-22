from pathlib import Path
import json
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_dashboard import build, estimate, write
from servo_score import PINS


class DashboardTests(unittest.TestCase):
    def test_estimate_counts_each_url_once_and_only_after_the_full_run(self):
        results = {"a": "FAIL", "b": "PASS", "c": "PASS", "d": "FAIL"}
        measured = [{"from": n, "to": n} for n in (1, 2, 3, 4)]
        # The full run already covers the first pair, and the last is beyond the estimate.
        statuses = [{"d": "PASS"}, {"a": "PASS", "b": "CRASH"}, {"a": "PASS", "b": "PASS"}, {"c": "FAIL"}]
        self.assertEqual(estimate(results, 1, 3, measured, statuses),
                         {"a": "PASS", "b": "PASS", "c": "PASS", "d": "FAIL"})
        self.assertEqual(results["a"], "FAIL")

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
        self.assertEqual(totals["firefox_safari"], 94029)
        for run in [data["nightly"], *data["runs"]]:
            self.assertGreaterEqual(run["firefox_safari_misses"], run["three_misses"])
            for product in ("firefox", "safari"):
                self.assertLessEqual(run["firefox_safari_misses"], run["against"][product][0])
        # Every pinned patch has its note and a focused pair, in order.
        self.assertEqual([p["name"] for p in data["patch_list"]], [p["name"] for p in PINS["patches"]])
        self.assertNotIn(None, [p["pair"] for p in data["patch_list"]])
        pending = [row for row in data["focused"] if row["from"] > latest["stage"]]
        self.assertEqual(data["pending"]["gains"], sum(row["gains"] for row in pending))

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
