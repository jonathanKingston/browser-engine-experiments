import csv
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from parity import RESULTS, area, changes, counts, browser_pass, same_urls, work_queue


class ParityTests(unittest.TestCase):
    def test_harness_completion_is_not_a_pass(self):
        self.assertTrue(browser_pass({"status": "PASS"}))
        for status, subs, expected in [
            ("OK", [], False), ("OK", ["PASS", "PASS"], True), ("OK", ["PASS", "FAIL"], False),
            ("TIMEOUT", ["PASS"], False), ("PASS", ["NOTRUN"], False), ("SKIP", [], False),
        ]:
            with self.subTest(status=status, subs=subs):
                row = {"status": status, "subtests": [{"status": s} for s in subs]}
                self.assertEqual(browser_pass(row), expected)

    def test_repeated_and_missing_assertions(self):
        before = {"page": ("FAIL", [("x", "PASS"), ("x", "PASS"), ("", "FAIL")])}
        after = {"page": ("FAIL", [("x", "PASS"), ("", "PASS")])}
        self.assertEqual(list(changes(before, after)), [
            ("page", "", 1, "FAIL", "PASS"), ("page", "x", 2, "PASS", "")])

    def test_only_stable_browsers_decide_priority(self):
        browsers = {"chrome": {"abc", "ab", "ac", "a"}, "safari": {"abc", "ab", "bc"},
                    "firefox": {"abc", "ac", "bc", "c"}, "ladybird": {"d", "c"}}
        tests = {"abc", "ab", "ac", "bc", "a", "c", "d", "none"}
        self.assertEqual(list(work_queue(tests, {"bc"}, browsers)), ["abc", "ab", "ac", "a", "c"])

    def test_variants_are_distinct(self):
        with self.assertRaises(ValueError):
            same_urls({"a?x": 1}, {"a?y": 1})
        self.assertEqual(area("a/b/c/d.html?f=/z"), "a/b")
        self.assertEqual(counts({"a?x", "a?y"}, {"a?x"}, {"a?y"}),
                         (2, 1, "50.00%", 1, "50.00%", 0, 1, 1))

    def test_every_reported_url_counted_once(self):
        with (RESULTS / "areas.csv").open() as stream:
            areas = list(csv.DictReader(stream))
        self.assertEqual(len({row["area"] for row in areas}), 789)
        self.assertEqual(sum(int(row["urls"]) for row in areas), 68026)
        self.assertEqual(sum(int(row["ladybird"]) for row in areas), 48099)
        self.assertEqual(sum(int(row["priority"]) for row in areas), 45540)
        self.assertEqual(sum(int(row["eligible"]) for row in areas), 61387)
        for row in areas:
            self.assertEqual(int(row["blitz"]) - int(row["ladybird"]), int(row["gap"]))
            self.assertEqual(int(row["blitz_only"]) - int(row["ladybird_only"]), int(row["gap"]))

    def test_focused_stages_match_their_evidence(self):
        import gzip
        from replay_interop import PATCHES
        from setup import ROOT

        with (RESULTS / "runs.csv").open() as stream:
            batches = list(csv.DictReader(stream))
        self.assertEqual(batches[0]["stage"], "fixes")
        for batch in batches[1:]:
            folder = RESULTS / batch["stage"]
            with (folder / "stages.csv").open() as stream:
                steps = list(csv.DictReader(stream))
            self.assertEqual(steps[-1]["tree"], batch["tree"])
            with (folder / "changes.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertLessEqual({row["stage"] for row in rows}, {s["stage"] for s in steps})
            for step in steps:
                with self.subTest(batch=batch["stage"], stage=step["stage"]):
                    for item in step["patches"].split():
                        if item.startswith("stylo/"):
                            path = ROOT / "stylo/patches" / item[len("stylo/"):]
                        else:
                            path = PATCHES / item.lstrip("-")
                        self.assertTrue(path.is_file(), path)
                    with gzip.open(RESULTS / "focus" / (step["focus"] + ".txt.gz"), "rt") as f:
                        paths = set(f.read().splitlines())
                    self.assertEqual(len(paths), int(step["urls"]))
                    delta = [r for r in rows if r["stage"] == step["stage"]]
                    self.assertLessEqual({r["test"] for r in delta}, paths)
                    self.assertEqual(len({(r["test"], r["subtest"], r["instance"]) for r in delta}),
                                     len(delta))
                    for outcome, side in [("lost", "before"), ("gained", "after")]:
                        items = [r for r in delta if r[side] == "PASS"]
                        urls = sum(r["instance"] == "0" for r in items)
                        self.assertEqual(urls, int(step[outcome]))
                        self.assertEqual(len(items) - urls, int(step["checks_" + outcome]))
