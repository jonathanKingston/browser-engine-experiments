from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_dashboard import interop
from servo_interop_scores import (
    advance, area_scores, areas, broken, claimed_changes, load, local_scores, official, outcome_changes, repeated_changes,
    summary_scores, year_score,
)
from servo_score import BROWSERS, local_runs


class InteropScoreTests(unittest.TestCase):
    def test_a_summary_and_a_full_run_score_a_test_alike(self):
        expected = {"thirds": 666, "ref": 1000, "badref": 0, "harness": 500, "empty": 0}
        self.assertEqual(summary_scores({"/thirds": {"s": "O", "c": [2, 3]}, "/ref": {"s": "P", "c": [0, 0]},
                                         "/badref": {"s": "F", "c": [0, 0]}, "/harness": {"s": "T", "c": [1, 2]},
                                         "/empty": {"s": "O", "c": [0, 0]}}), expected)
        self.assertEqual(local_scores({"thirds": ["FAIL", [["a", "PASS"], ["b", "PASS"], ["c", "FAIL"]]],
                                       "ref": ["PASS", []], "badref": ["FAIL", []],
                                       "harness": ["TIMEOUT", [["a", "PASS"], ["b", "TIMEOUT"]]],
                                       "empty": ["OK", []]}), expected)

    def test_a_year_averages_its_scored_areas_and_skips_tests_the_run_lacks(self):
        data = {"labels": {"g": ["a", "b"], "f": ["c", "gone"], "old": ["d"]},
                "years": {"2023": {"grid": ["Grid", ["g"], True], "forms": ["Forms", ["f"], True],
                                   "sticky": ["Sticky", ["old"], False]}}}
        found = areas(data)["2023"]
        self.assertEqual(found.keys(), {"grid", "forms"})
        scores = area_scores({"a": 1000, "b": 333, "c": 501, "d": 0}, found)
        self.assertEqual(scores, {"grid": 666, "forms": 501})
        self.assertEqual(year_score(scores), 583)
        self.assertEqual(area_scores({"a": 1000}, found), {"grid": 1000})

    def test_published_scores_are_thinned_but_keep_the_last_day(self):
        head = "date," + ",".join(f"{product}-version,{product}-x,{product}-old" for product in ("chrome", "firefox", "safari"))
        rows = [f"2023-01-{day:02},1,{day},0,1,{day + 1},0,1,{day + 2},0" for day in (1, 5, 15, 20)]
        self.assertEqual(official("\n".join([head, *rows]) + "\n", {"x": None}),
                         [["2023-01-01", 1, 2, 3], ["2023-01-15", 15, 16, 17], ["2023-01-20", 20, 21, 22]])

    def test_a_run_whose_tests_mostly_error_is_broken(self):
        self.assertTrue(broken({"/a": {"s": "E"}, "/b": {"s": "O"}}))
        self.assertFalse(broken({"/a": {"s": "E"}, **{f"/{n}": {"s": "F"} for n in range(9)}}))

    def test_the_estimate_moves_single_assertions_and_whole_pages(self):
        rows = {"part": ["OK", [["a", "FAIL"], ["b", "PASS"], ["b", "FAIL"]]], "page": ["OK", [["a", "FAIL"], ["b", "FAIL"]]],
                "ref": ["PASS", []], "still": ["FAIL", []]}
        # The second "b" is another assertion, and "c" is only there after the change.
        pair = [{**rows, "outside": ["FAIL", []]},
                {**rows, "part": ["OK", [["a", "FAIL"], ["b", "PASS"], ["b", "PASS"], ["c", "FAIL"]]], "outside": ["PASS", []]}]
        changed = outcome_changes(*pair, rows.keys())
        self.assertEqual(changed, {("part", "b", 2): ("FAIL", "PASS"), ("part", "c", 1): ("", "FAIL")})
        after = advance(rows, [changed, claimed_changes({"page"}, {"ref"})])
        self.assertEqual(local_scores(after), {"part": 500, "page": 1000, "ref": 0, "still": 0})
        self.assertEqual(local_scores(rows), {"part": 333, "page": 0, "ref": 1000, "still": 0})

    def test_a_loss_in_any_pending_entry_wins_and_later_steps_replace_earlier_ones(self):
        rows = {"t": ["OK", [["a", "PASS"], ["b", "FAIL"]]]}
        gain, loss = {("t", "b", 1): ("FAIL", "PASS")}, {("t", "b", 1): ("PASS", "FAIL")}
        for together in ([gain, loss], [loss, gain]):
            self.assertEqual(advance(rows, together), {"t": ("OK", [("a", "PASS"), ("b", "FAIL")])})
        self.assertEqual(advance(advance(rows, [loss]), [gain]), {"t": ("OK", [("a", "PASS"), ("b", "PASS")])})
        # A pair that never saw the pass can't take it away. An assertion that is gone no longer counts.
        self.assertEqual(advance(rows, [{("t", "a", 1): ("FAIL", "TIMEOUT"), ("t", "b", 1): ("FAIL", "")}]),
                         {"t": ("OK", [("a", "PASS")])})

    def test_a_combined_run_keeps_what_every_repeat_shows(self):
        def run(*results):
            return {"t": ["OK", [[name, result] for name, result in zip("abc", results)]]}
        first = run("FAIL", "FAIL", "FAIL"), run("PASS", "PASS", "TIMEOUT")
        again = run("FAIL", "PASS", "FAIL"), run("PASS", "PASS", "TIMEOUT")
        self.assertEqual(repeated_changes([first, again], {"t"}), {("t", "a", 1): ("FAIL", "PASS")})

    def test_saved_scores_cover_every_year(self):
        data = interop()
        saved = load(data, list(local_runs()))
        self.assertEqual(saved["years"].keys(), data["years"].keys())
        self.assertEqual(saved["official"].keys(), data["years"].keys())
        dates = [run["date"] for run in saved["nightlies"]]
        self.assertEqual(dates, sorted(set(dates)))
        for year, found in saved["years"].items():
            self.assertEqual(found["scores"].keys(), {*BROWSERS, "local", "ahead"})
            self.assertEqual(found["scores"]["local"], saved["runs"][-1]["scores"][year])
            # With no later changes the estimate is the last run.
            self.assertEqual(found["scores"]["ahead"], found["scores"]["local"])
            for area in found["areas"]:
                self.assertTrue(all(0 <= score <= 1000 for score in area["scores"].values()), area)


if __name__ == "__main__":
    unittest.main()
