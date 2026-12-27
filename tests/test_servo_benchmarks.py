import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_benchmarks import (
    HISTORIES, SAVED, SOURCES, add_run, browser_prefs, browsers, ended, geomean, job, pref_args, read, reduce,
    save, save_trial, shared, skipped, summarize, table,
)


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
    def test_trial_preferences_are_local_to_the_named_browser(self):
        names = ["series", "trial", "chrome"]
        prefs = browser_prefs(["trial=enabled=true", "trial=limit=0"], names)
        self.assertEqual(pref_args(prefs, "trial"), ["--pref", "enabled=true", "--pref", "limit=0"])
        self.assertFalse(pref_args(prefs, "series"))
        self.assertFalse(pref_args(prefs, "chrome"))
        for spec in ("other=x=true", "chrome=x=true", "trial==true", "trial=limit", "trial=limit=3"):
            with self.subTest(spec), self.assertRaises(ValueError):
                browser_prefs(["trial=limit=0", spec], names)

    def test_control_runs_cannot_replace_the_default_results(self):
        setup = dict(SETUP, source=SOURCES["jetstream"], browsers={"trial": "Servo"})
        with tempfile.TemporaryDirectory() as folder:
            path, other = [Path(folder) / name for name in ("trial", "default")]
            other.write_text(json.dumps(setup))
            path.write_text(json.dumps(dict(setup, prefs={"trial": {"enabled": "true"}})))
            with self.assertRaisesRegex(ValueError, "prefs"):
                read([path, other])
            with self.assertRaisesRegex(ValueError, "preferences"):
                add_run(read([path])["jetstream"], "builtin", other)
            with self.assertRaisesRegex(ValueError, "preferences"):
                save([path], "builtin", other)
            # A profile-guided build can have no runtime flags at all.
            with self.assertRaisesRegex(ValueError, "trials"):
                add_run(read([other])["jetstream"], "builtin", path)
            with self.assertRaisesRegex(ValueError, "trials"):
                save([other], "builtin", path)
            self.assertEqual(json.loads(other.read_text()), setup)

    def test_trial_keeps_rounds_and_flags_separate_from_history(self):
        prefs = {"trial": {"option": "true"}}
        builds = {"series": "control-optimized", "trial": "spike-profiled"}
        setup = dict(SETUP, source=SOURCES["jetstream"], browsers={"trial": "Servo", "series": "Servo"},
                     prefs=prefs, builds=builds)
        records = [sample(name, index, {"A": 50}, score=50) for index in range(3) for name in setup["browsers"]]
        records[2]["status"] = "failed"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "run.jsonl"
            trial = Path(folder) / "trial.json"
            path.write_text("\n".join(json.dumps(row) for row in [setup, *records]))
            save_trial(path, "builtin", trial)
            result = json.loads(trial.read_text())
            self.assertEqual(result["prefs"], prefs)
            self.assertEqual(result["builds"], builds)
            self.assertEqual(result["results"]["trial"]["ms"]["A"], [100, None, 100])
            self.assertEqual(result["results"]["series"]["scores"], [50, 50, 50])
            records[0]["skipped"] = ["B"]
            path.write_text("\n".join(json.dumps(row) for row in [setup, *records]))
            with self.assertRaises(ValueError):
                save_trial(path, "builtin", trial.with_suffix(".bad"))

    def test_duplicate_browser_names_would_mix_the_control_and_trial(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            browsers(["series=" + sys.executable] * 2, Path.cwd())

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

    def test_speedometer_times_become_scores(self):
        data = {"A": {"mean": 50}, "A/Adding": {"mean": 30}, "Iteration-0-Total": {"mean": 9}, "Geomean": {"mean": 50},
                "Score": {"mean": 20.1}}
        found = reduce(result("ok", {"kind": "done", "data": data}))
        self.assertEqual((found["score"], found["scores"], found["ms"]), (20.1, {"A": 20}, {"A": 50}))

    def test_history_has_one_run_for_each_stage(self):
        def entry(value, **more):
            records = [{**sample("series", number, {}, ms={"A": value + number}, score=value), "report": "x"} for number in (0, 1)]
            records[1].update(more)
            return {"setup": {"suite": "speedometer", "source": SOURCES["speedometer"], "date": "2026-12-25", "machine": {}, "browsers": {"series": "Servo"}},
                    "records": records}

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "speedometer.json"
            for stage, value in (("flowedges", 5), ("builtin", 4), ("flowedges", 6)):
                add_run(entry(value), stage, path)
            add_run(entry(7, status="timeout"), "tryorder", path)
            runs = json.loads(path.read_text())["runs"]
            self.assertEqual([run["stage"] for run in runs], ["builtin", "flowedges", "tryorder"])
            self.assertEqual(runs[1]["results"]["series"], {"scores": [6, 6], "ms": {"A": [6, 7]}})
            self.assertEqual(runs[2]["results"]["series"], {"scores": [7, None], "ms": {"A": [7, None]}})
            for bad in ({"alone": True}, {"skipped": ["B"]}):
                with self.assertRaises(ValueError):
                    add_run(entry(7, **bad), "tryorder", path)
            other = entry(7)
            other["setup"]["source"] = "abc"
            with self.assertRaises(ValueError):
                add_run(other, "tryorder", path)

    def test_jetstream_history_has_times_and_the_tests_left_out(self):
        records = [{**sample("series", 0, {"A": 50, "B": 100}, score=70), "report": "x"},
                   {**sample("base", 0, {"A": 25}, score=25), "skipped": ["B"], "report": "x"}]
        setup = {"suite": "jetstream", "source": SOURCES["jetstream"], "date": "2026-12-25", "machine": {},
                 "browsers": {"series": "Servo", "base": "Servo"}}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "jetstream.json"
            add_run({"setup": setup, "records": records}, "builtin", path)
            results = json.loads(path.read_text())["runs"][0]["results"]
        self.assertEqual(results["series"], {"scores": [70], "ms": {"A": [100], "B": [50]}})
        self.assertEqual(results["base"], {"scores": [25], "ms": {"A": [200]}, "skipped": ["B"]})

    def test_saved_histories_have_the_browsers_they_need(self):
        for run in [run for path in HISTORIES.values() if path.exists() for run in json.loads(path.read_text())["runs"]]:
            self.assertIn("series", run["results"])
            self.assertTrue({"base", "safari"} & run["results"].keys())
            self.assertLessEqual(set(run["results"]), {"series", "profiled", "base", "safari", "chrome", "firefox"})
            for result in run["results"].values():
                self.assertTrue(any(result["scores"]))
                self.assertEqual({len(times) for times in result["ms"].values()}, {len(result["scores"])})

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
