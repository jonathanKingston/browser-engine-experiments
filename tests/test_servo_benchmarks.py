import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_benchmarks import SAVED, ended, geomean, job, read, reduce, save, shared, skipped, summarize, table


def result(status, *events):
    return {"status": status, "wall_total": 12.34, "events": list(events), "stdout_tail": "panicked at x.rs"}


def start(test):
    return {"kind": "start", "test": test}


def score(test, value, **more):
    return {"kind": "score", "test": test, "score": value, **more}


def sample(browser, index, scores, **more):
    return {"browser": browser, "round": index, "test": "all", "alone": False, "status": "ok", "scores": scores, **more}


SETUP = {"suite": "jetstream", "date": "2026-12-23", "source": "abc", "machine": {"cores": 4}}


class Benchmarks(unittest.TestCase):
    def test_finished_run_keeps_the_score_of_the_page(self):
        found = reduce(result("ok", {"kind": "tests", "tests": ["A", "B"]}, start("A"), score("A", 4, ms=10.6),
                              start("B"), score("B", 9), {"kind": "done", "data": {"score": 6}}))
        self.assertEqual((found["status"], found["score"], found["scores"], found["ms"]),
                         ("ok", 6, {"A": 4, "B": 9}, {"A": 11}))
        self.assertNotIn("stopped", found)

    def test_unfinished_run_names_the_test_it_stopped_in(self):
        events = (start("A"), score("A", 4), start("B"))
        for status in ("timeout", "exit -11"):
            with self.subTest(status):
                found = reduce(result(status, *events))
                self.assertEqual((found["status"], found["stopped"], found["output"]), (status, "B", "panicked at x.rs"))
        found = reduce(result("ok", *events, {"kind": "fail", "test": "B", "error": "no memory"}))
        self.assertEqual((found["status"], found["stopped"]), ("failed", "B"))
        self.assertEqual(found["errors"], [{"test": "B", "error": "no memory"}])

    def test_crash_between_tests_names_no_test(self):
        self.assertIsNone(reduce(result("exit 1", start("A"), score("A", 4)))["stopped"])

    def test_waiting_ends_at_a_failure(self):
        self.assertFalse(ended([start("A"), {"kind": "log", "msg": "ERROR"}], {}))
        self.assertTrue(ended([start("A"), {"kind": "fail"}], {}))
        self.assertTrue(ended([{"kind": "done"}], {}))

    def test_page_addresses(self):
        self.assertTrue(job("jetstream", ["UniPoker", "Air"])["url"].endswith("&test=UniPoker%2CAir"))
        url = job("motionmark", ["Canvas Arcs"], 60)["url"]
        self.assertIn("__only=Canvas%20Arcs", url)
        self.assertIn("__fps=60", url)
        self.assertNotIn("__fps", job("motionmark")["url"])
        self.assertLess(job("jetstream", ["Air"])["timeout"], job("jetstream")["timeout"])

    def test_summary_of_whole_runs(self):
        found = summarize([sample("servo", 0, {"A": 2, "B": 8}, score=4), sample("servo", 1, {"A": 4, "B": 16}, score=8),
                           sample("servo", 2, {"A": 3}, status="timeout", stopped="B")])["servo"]
        self.assertEqual((found["score"], found["runs"]), (6, [4, 8]))
        self.assertEqual(found["tests"]["A"], {"score": 3, "runs": 3, "spread": 1 / 3})
        self.assertEqual(found["failures"], {"B": {"runs": 1, "error": "timeout"}})

    def test_tests_run_alone_add_up_per_round(self):
        records = [dict(sample("servo", index, {test: value}, score=value), alone=True, test=test)
                   for index, values in enumerate(((2, 8), (4, 16))) for test, value in zip("AB", values)]
        records.append(dict(sample("servo", 0, {}, status="failed", stopped="C", errors=[{"error": "no memory"}]),
                            alone=True, test="C"))
        found = summarize(records)["servo"]
        self.assertEqual(found["runs"], [8])
        self.assertEqual(found["failures"], {"C": {"runs": 1, "error": "no memory"}})

    def test_run_without_every_test_has_no_total(self):
        found = summarize([sample("base", 0, {"A": 2}, score=2, skipped=["B"], report="a"),
                           sample("base", 0, {"A": 2, "B": 8}, score=4, report="b")])["base"]
        self.assertEqual((found["runs"], found["tests"]["A"]["runs"], found["failures"]), ([4], 2, {}))

    def test_skips_apply_to_one_browser_or_all(self):
        specs = ["A", "base=Canvas Arcs", "chrome=B"]
        self.assertEqual(skipped(specs, "base"), {"A", "Canvas Arcs"})
        self.assertEqual(skipped(specs, "servo"), {"A"})

    def test_browsers_compare_on_the_tests_all_finished(self):
        summary = summarize([sample("servo", 0, {"A": 2}, status="failed", stopped="B"),
                             sample("chrome", 0, {"A": 4, "B": 400}, score=40)])
        tests, scores = shared(summary)
        self.assertEqual((tests, {name: round(value, 9) for name, value in scores.items()}),
                         (["A"], {"servo": 2, "chrome": 4}))
        text = table("jetstream", summary)
        self.assertIn("| servo | none | 0 |  | 1 | 2.00 |", text)
        self.assertIn("| B | failed 1 | 400.0 |", text)
        self.assertEqual(shared({}), ([], {}))

    def test_geometric_mean_needs_positive_scores(self):
        self.assertAlmostEqual(geomean([2, 8]), 4)
        self.assertIsNone(geomean([]))
        self.assertIsNone(geomean([0, 5]))
        self.assertAlmostEqual(geomean([1e-200, 1e-200]), 1e-200)

    def test_reports_combine_only_when_they_match(self):
        with tempfile.TemporaryDirectory() as directory:
            def report(name, browser, **more):
                path = Path(directory) / name
                lines = [{**SETUP, "browsers": {browser: "1"}, **more}, sample(browser, 0, {"A": 2.00049}, score=2.00049)]
                path.write_text("".join(json.dumps(line) + "\n" for line in lines))
                return path

            first, second = report("a", "servo"), report("b", "chrome")
            self.assertEqual(read([first, second])["jetstream"]["setup"]["browsers"], {"servo": "1", "chrome": "1"})
            for changed in ({"source": "def"}, {"machine": {"cores": 8}}, {"fps": 120}):
                with self.subTest(changed), self.assertRaises(ValueError):
                    read([first, report("c", "chrome", **changed)])
            path = Path(directory) / "saved.json"
            path.write_text('{"motionmark": {}}')
            save([first, second], "lastpatch", path)
            saved = json.loads(path.read_text())
            self.assertEqual(set(saved), {"motionmark", "jetstream"})
            self.assertEqual((saved["jetstream"]["date"], saved["jetstream"]["stage"]), ("2026-12-23", "lastpatch"))
            self.assertEqual(saved["jetstream"]["results"]["servo"]["tests"]["A"]["score"], 2.0)

    def test_saved_results_print(self):
        for suite, entry in json.loads(SAVED.read_text()).items():
            with self.subTest(suite):
                self.assertLessEqual({"date", "stage", "source", "machine", "browsers", "results"}, entry.keys())
                self.assertEqual(entry["browsers"].keys(), entry["results"].keys())
                self.assertIn("| Test |", table(suite, entry["results"]))


if __name__ == "__main__":
    unittest.main()
