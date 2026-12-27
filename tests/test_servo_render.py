import argparse
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_render as render
from servo_dashboard import performance_trials, speed


class Render(unittest.TestCase):
    def test_same_reference_when_unpatched_servo_cannot_load_jetstream(self):
        def result(ms):
            return {"scores": [100, 100], "ms": {"A": [ms, ms]}}

        data = {"series": result(6), "profiled": result(4), "safari": result(3)}
        run = {"stage": "builtin", "date": "2026-12-26", "machine": {}, "browsers": {"safari": "Safari 27"},
               "results": data}
        earlier = dict(run, results=dict(data, base=result(12)))
        chart = speed("jetstream", {"runs": [earlier, run]}, {"builtin": 1})
        self.assertEqual(chart["against"], "safari")
        for row in chart["runs"]:
            self.assertAlmostEqual(row["against"]["ratio"], 2)
        self.assertEqual(chart["suites"][0]["ms"]["profiled"], 4)

    def test_report_uses_only_times_from_finished_pages(self):
        result = {"status": "ok", "job": "mb-sprites", "events": [
            {"kind": "load"}, {"kind": "done", "data": {"reuse_384": 10, "change_384": 0, "sink": 43}}]}
        self.assertEqual(render.measures(result), {"reuse_384": 10, "change_384": 0})
        for value in (-0.1, "4", True, float("inf"), float("nan"), None):
            result["events"][1]["data"]["reuse_384"] = value
            self.assertEqual(render.measures(result), {"change_384": 0})
        self.assertFalse(render.measures(dict(result, status="timeout")))

    def test_only_whole_positive_rounds_get_a_comparison(self):
        ms = {"series": [9, 8, 10], "chrome": [0, 1, 1], "firefox": [2, None, 3], "safari": [7, 8]}
        report = {"rounds": 3, "ms": {"mb-updates": {"hit_500": ms}}}
        row, = render.rows(report)
        self.assertEqual(row["ms"], {"series": 9})
        self.assertEqual(row["issue"], 133)

    def test_rounds_rotate_and_failures_keep_their_place(self):
        calls = []

        def run(name, job, port, index, extra):
            calls.append((name, index, extra))
            data = {"change_384": 40, "reuse_384": 10 + index}
            return {"job": job["id"], "status": "timeout" if (index, name) == (0, "trial") else "ok",
                    "events": [{"kind": "done", "data": data}]}

        with tempfile.TemporaryDirectory() as d, patch.object(render.perfrun, "serve"), \
                patch.object(render.perfrun, "run_one", side_effect=run), patch.object(render.perfrun, "group_rss_mb"), \
                patch.object(render.perfrun, "BROWSERS", {}), patch.object(render, "browser_version", return_value="v1"), \
                patch.object(render, "machine", return_value={}), contextlib.redirect_stdout(io.StringIO()):
            args = argparse.Namespace(only="sprites", rounds=2, stage="test", out=Path(d) / "render.json", busy=True,
                                      browser=[f"{name}={sys.executable}" for name in ("series", "trial")],
                                      pref=["trial=enabled=true"])
            render.run(args)
            result = json.loads(args.out.read_text())
            self.assertEqual(result["ms"]["mb-sprites"]["reuse_384"], {"series": [10, 11], "trial": [None, 11]})
            self.assertEqual(result["errors"], [{"browser": "trial", "round": 0, "page": "mb-sprites", "reason": "timeout"}])
            self.assertEqual(result["prefs"], {"trial": {"enabled": "true"}})
        flags = ["--pref", "enabled=true"]
        self.assertEqual(calls, [("series", 0, []), ("trial", 0, flags), ("trial", 1, flags), ("series", 1, [])])

    def test_every_page_is_in_the_comparison_jobs(self):
        jobs = {job["id"]: job for job in json.loads((render.perfrun.HERE / "jobs-mb.json").read_text())}
        for page in render.TESTS:
            self.assertEqual(jobs[page]["done"], "done")
            self.assertTrue((render.perfrun.HERE / "pages" / jobs[page]["url"].split("?")[0].split("/")[-1]).is_file())
        self.assertFalse(render.REPEATS.keys() - set().union(*render.TESTS.values()))

    def test_loads_and_paints_keep_their_original_rounds(self):
        samples = [{"browser": name, "round": i, "site": "one", "status": "ok", "load": 100 + i, "fcp": 30 + i}
                   for i in [1, 0] for name in ["servo", "trial", "chrome"]]
        samples[1].pop("fcp")
        samples[2]["status"] = "not replayed"
        report = {"rounds": 2, "date": "2026-12-25", "machine": {}, "browsers": ["servo", "trial", "chrome"],
                  "servo": {"stage": "current", "version": "Servo"}, "versions": {"trial": "Servo", "chrome": "Chrome"},
                  "trial": {"build": "trial-optimized", "prefs": {"option": "true"}}, "samples": samples}
        load, first, largest = render.views(report)
        self.assertEqual(load["builds"], {"trial": "trial-optimized"})
        self.assertEqual(load["prefs"], {"trial": {"option": "true"}})
        self.assertEqual(next(render.rows(load))["samples"], {"series": [100, 101], "trial": [100, 101]})
        self.assertEqual(next(render.rows(first))["ms"], {"series": 30.5})
        self.assertEqual(next(render.rows(largest))["ms"], {})
        for bad in (1, 2, -1):
            with self.assertRaisesRegex(ValueError, "Invalid round"):
                list(render.views(dict(report, samples=[*samples, dict(samples[0], round=bad)])))

    def test_dashboard_compares_only_matched_rounds(self):
        report = {"date": "2026-12-25", "machine": {}, "stage": "test", "rounds": 3,
                  "browsers": {"series": "Servo", "trial": "Servo", "chrome": "Chrome"},
                  "ms": {"mb-updates": {"edits_median": {"series": [2, 4, 6], "trial": [1, 2, 3], "chrome": [1, 0, 1]},
                                        "edits_p95": {"series": [8, 8, 8], "trial": [2, None, 3], "chrome": [2, 1, 1]}}}}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            self.assertFalse(performance_trials(path))
            (path / "render.json").write_text(json.dumps(report))
            saved, = performance_trials(path)
            first, second = saved["rows"]
            self.assertEqual(first["ms"], {"series": 4, "trial": 2})
            self.assertEqual(first["change"]["ratio"], 0.5)
            self.assertNotIn("change", second)
            self.assertEqual(second["ms"], {"series": 8, "chrome": 1})

    def test_dashboard_keeps_scores_beside_their_own_times(self):
        report = {"date": "2026-12-25", "machine": {}, "stage": "test", "suite": "jetstream",
                  "browsers": {"series": "Servo", "trial": "Servo", "firefox": "Firefox"},
                  "prefs": {"trial": {"example": "true"}},
                  "results": {"series": {"scores": [20, 25], "ms": {"A": [250, 200]}},
                              "trial": {"scores": [40, 50], "ms": {"A": [125, 100]}},
                              "firefox": {"scores": [50, None], "ms": {"A": [100, None]}}}}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            (path / "jetstream.json").write_text(json.dumps(report))
            saved, = performance_trials(path)
            self.assertEqual(saved["scores"], {"series": 22.5, "trial": 45})
            self.assertEqual(saved["prefs"], report["prefs"])
            self.assertEqual(saved["rows"][0]["ms"], {"series": 225, "trial": 112.5})
