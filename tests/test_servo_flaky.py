from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

from servo_flaky import TEST262, compare, interval, load, rates, record, record_peer, sample
from servo_score import PINS, REBASES, archived_pins, reference, source_pins


class ServoFlakyTest(unittest.TestCase):
    def test_a_larger_sample_keeps_the_pages_of_a_smaller_one(self):
        tests = [f"css/{number}.html" for number in range(100)]
        small, large = sample(tests, 10), sample(tests[::-1], 40)
        self.assertEqual((len(small), len(large)), (10, 40))
        self.assertLess(set(small), set(large))
        for size in (0, 101):
            with self.assertRaisesRegex(ValueError, "between 1 and 100"):
                sample(tests, size)

    def test_pages_and_assertions_are_counted_apart(self):
        steady = {"a": ["PASS", []], "b": ["OK", [["x", "PASS"], ["y", "FAIL"]]], "c": ["PASS", []]}
        other = {**steady, "b": ["OK", [["x", "FAIL"], ["y", "FAIL"]]], "c": ["TIMEOUT", []]}
        pages, assertions = compare([steady, other, steady])
        self.assertEqual(pages, {"c": ["PASS", "TIMEOUT", "PASS"]})
        self.assertEqual(assertions, ["b"])
        # Two of the three pairs of runs differ on that page.
        changed, apart = rates({"runs": 3, "pages": pages})
        self.assertEqual(changed, 1)
        self.assertAlmostEqual(apart, 2 / 3)
        with self.assertRaisesRegex(ValueError, "at least twice"):
            compare([steady])
        with self.assertRaisesRegex(ValueError, "URL inventory changed"):
            compare([steady, {"a": ["PASS", []]}])

    def test_only_the_printed_sample_can_be_saved(self):
        tests = [f"{number}.html" for number in range(20)]
        run = {test: ["PASS", []] for test in sample(tests, 5)}
        data = record("base", [run, run], {"os": "linux"}, tests)
        self.assertEqual((data["sample"], data["runs"], data["pages"]), (5, 2, {}))
        chosen = {test: ["PASS", []] for test in tests if test not in run}
        with self.assertRaisesRegex(ValueError, "--sample prints"):
            record("base", [chosen, chosen], {"os": "linux"}, tests)

    def test_pages_beside_a_changed_file_are_left_out(self):
        tests = ["css/a/x.html?y", "css/a/b/x.html", "css/c/x.html", "dom/x.html"]
        first = {test: ["PASS", b""] for test in tests}
        second = {**dict.fromkeys(tests, ["FAIL", b""]), "dom/new.html": ["PASS", b""]}
        browser = {"product": "chrome", "browser_version": "1"}
        data = record_peer([first, second], ["one", "two"], browser,
                           ["css/a/ref.html", "css/c/support/x.js", "README.md"])
        self.assertEqual((data["build"], data["sample"], data["skipped"]), ("chrome 1", 2, 2))
        self.assertEqual(set(data["pages"]), {"css/a/b/x.html", "dom/x.html"})

    def test_the_interval_is_wide_for_few_pages(self):
        low, high = interval(0, 100)
        self.assertEqual(low, 0)
        self.assertAlmostEqual(high, 0.037, places=3)
        low, high = interval(50, 100)
        self.assertAlmostEqual(low, 0.404, places=3)
        self.assertAlmostEqual(high, 0.596, places=3)

    def test_saved_runs_hold_pages_of_their_sample(self):
        inventory = reference()[0]
        measured = [source_pins(), *(source_pins(archived_pins(rebase)) for rebase in REBASES)]
        for data in load():
            with self.subTest(data["build"]):
                self.assertEqual(len(data["statuses"]), data["runs"])
                self.assertTrue(all(sum(run.values()) == data["sample"] for run in data["statuses"]))
                if "sources" in data:
                    self.assertEqual(data["wpt"], PINS["wpt"])
                    self.assertIn(data["sources"], [pins.get(data["build"]) for pins in measured])
                    pages = set(sample(inventory, data["sample"]))
                    self.assertLessEqual({*data["pages"], *data["assertions"]}, pages)
                    self.assertEqual(data["test262"], sum(test.startswith(TEST262) for test in pages))
                else:
                    self.assertEqual(len(set(data["revisions"])), data["runs"])
                for statuses in data["pages"].values():
                    self.assertEqual(len(statuses), data["runs"])
                    self.assertGreater(len(set(statuses)), 1)


if __name__ == "__main__":
    unittest.main()
