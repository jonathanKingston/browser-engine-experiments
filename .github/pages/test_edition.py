"""Exercise publication decisions without rerunning any browser suite."""
from copy import deepcopy
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import edition as e
import package


class EditionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = package.reviewed(e.ROOT / "site")
        cls.floor = json.loads(cls.files["dashboard/data.json"])

    def test_protocol_rows_use_settled_full_results_only(self):
        rows = {"webdriver/tests/classic/a": ["PASS"], "webdriver/tests/bidi/b": ["FAIL"],
                "webdriver/tests/interop/tentative/c": ["PASS"], "unrelated": ["PASS"]}
        result = e.dashboard.complete_counts(rows, {url for url in rows if rows[url][0] == "PASS"},
                                             {key: set(rows) for key in e.MAJOR})
        self.assertEqual((result["passed"], result["urls"]), (3, 4))
        self.assertEqual([result["webdriver"][k]["passed"] for k in ("classic", "bidi", "interop")], [1, 0, 0])
        self.assertEqual(result["webdriver"]["interop"]["urls"], 0)

    def test_complete_regression_is_valid_partial_and_mixed_runs_are_not(self):
        data = deepcopy(self.floor)
        ledger = [{"stage": data["runs"][-1]["name"], "sha256": "a" * 64}]
        data["runs"] = data["runs"][-1:]
        data["runs"][-1]["passed"] -= 1
        data["complete"] = {"urls": 128648, "passed": 115112, "report_sha256": "a" * 64, "webdriver": {
            key: dict(urls=urls, passed=passed, browsers=dict(chrome=c, safari=s, firefox=f))
            for key, urls, passed, c, s, f in (("classic", 254, 216, 191, 28, 224),
                                               ("bidi", 414, 2, 327, 0, 310), ("interop", 8, 1, 7, 0, 6))}}
        data["pending"]["pairs"] = 1
        data["patches"] += 1
        data["estimate"]["passed"] = 123550
        e.full_run(data, self.floor, ledger, ledger)
        with self.assertRaises(ValueError):
            e.full_run(data, self.floor, ledger, ledger + [{"stage": "next"}])
        for key, value in (("platform", {"os": "linux"}), ("pins", {"wpt": "another"}),
                           ("complete", {**data["complete"], "report_sha256": "b" * 64})):
            with self.subTest(key=key), self.assertRaises(ValueError):
                e.full_run({**data, key: value}, self.floor, ledger, ledger)
        data["complete"]["webdriver"]["bidi"]["passed"] += 1
        with self.assertRaises(ValueError):
            e.full_run(data, self.floor, ledger, ledger)

    def test_experimental_bidi_uses_the_expanded_pair(self):
        self.assertEqual(e.bidi_trial(), {
            "date": "2027-01-01",
            "files": {"before": 16, "after": 33, "total": 47, "lost": 0},
            "assertions": {"before": 271, "after": 436, "total": 475, "lost": 0},
            "classic": {"before": 91, "after": 91, "total": 92, "lost": 0},
        })
        earlier = e.ROOT / "servo/pending/wdfocusorder/focused.json.gz"
        with self.assertRaisesRegex(ValueError, "Unexpected focused report hash"):
            e.bidi_trial(earlier)

    def test_bidi_trial_is_labelled_and_scoped_to_the_protocol_row(self):
        page = self.files["dashboard/index.html"].decode()
        self.assertIn("Experimental BiDi · selected tests", page)
        self.assertIn("Excluded from all full-run scores.", page)
        self.assertEqual(page.count("bidiTrial(D.bidi_trial)"), 1)
        self.assertIn("c.name === 'WebDriver BiDi' ? bidiTrial(D.bidi_trial)", page)

    def test_layout_trial_reads_the_reviewed_pair_only(self):
        self.assertEqual(e.layout_trial(), {
            "date": "2026-12-31", "urls": 1464, "before": 706, "after": 755,
            "gains": 49, "losses": 0, "sub_gains": 946, "sub_losses": 0,
        })
        with TemporaryDirectory() as folder:
            other = Path(folder) / "different.json.gz"
            other.write_bytes(gzip.compress(b"{}", mtime=0))
            with self.assertRaisesRegex(ValueError, "Unexpected focused report hash"):
                e.layout_trial(other)

    def test_table_trial_keeps_the_two_baselines_separate(self):
        trial = e.table_trial()
        self.assertEqual((trial["date"], trial["stage"], trial["rows"]), ("2026-12-31", 3213, 4000))
        self.assertEqual(trial["append"]["paired_speedup_over_prerequisites"], 1.847)
        self.assertEqual(trial["rss"]["initial_mib_vs_prerequisites"], 0.6719)
        self.assertEqual(trial["rss"]["final_pct_vs_prerequisites"], -6.9435)
        self.assertEqual(trial["widen"]["elapsed_pct_vs_stage"], 2.193)
        self.assertEqual(trial["widen"]["elapsed_pct_vs_prerequisites"], -0.284)
        wpt = trial["wpt"]
        self.assertEqual(wpt["checked"] + sum(wpt["excluded"].values()), wpt["selected"])
        with TemporaryDirectory() as folder:
            other = Path(folder) / "different.json"
            trial["widen"]["elapsed_pct_vs_stage"] *= -1
            other.write_text(json.dumps(trial))
            with self.assertRaisesRegex(ValueError, "Unexpected table trial hash"):
                e.table_trial(other)

    def test_native_requires_complete_matching_binary_and_modes(self):
        reports = json.loads(e.servo_screenreader.SAVED.read_bytes())
        for key in ("series", "series-default"):
            reports[key].update(stage=e.PINS["patches"][-1]["name"], platform="Linux x86_64",
                                browser="Servo 1.0-" + e.PINS["servo"][:9], sha256="a" * 64)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "pair.json"

            def read(data):
                path.write_text(json.dumps(data))
                return e.native(path, None)

            pair = read(reports)
            self.assertEqual((pair["enabled"], pair["default"]),
                             (reports["series"]["passed"], reports["series-default"]["passed"]))
            for key, bad in (("sha256", "b" * 64), ("status", "failed"), ("prefs", []), ("complete", False),
                             ("total", 1), ("failed", {}), ("stage", "base")):
                changed = deepcopy(reports)
                changed["series"][key] = bad
                with self.subTest(key=key), self.assertRaises((ValueError, SystemExit)):
                    read(changed)
            with self.assertRaises(KeyError):
                read({"series": reports["series"]})

    def test_older_or_failed_samples(self):
        latest = self.floor["sites"]
        self.assertEqual(e.check_run(latest, latest), latest["number"])
        for bad in ({"status": "failed"}, {"complete": False}, {"date": "1900-01-01"},
                    {"date": "9999-01-01"}, {"stage": "base"}, {"number": latest["number"] + 1}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                e.check_run({**latest, **bad}, latest)
        with self.assertRaises(ValueError):
            e.check_run(latest, latest, {"date": latest["date"], "stage": self.floor["runs"][-1]["name"]})

    def test_visit_projection_and_rejection(self):
        sample = deepcopy(self.floor["sites"])
        sample["sites"][0]["visits"]["servo"]["error"] = "PRIVATE-RECORDING"
        public = e.sites(sample, self.floor["sites"], None)
        self.assertNotIn("PRIVATE-RECORDING", json.dumps(public))
        sample["sites"][0]["visits"]["servo"]["html"] = "<html>raw"
        with self.assertRaises(ValueError):
            e.sites(sample, self.floor["sites"], None)
        sample["sites"].pop()
        with self.assertRaises(ValueError):
            e.sites(sample, self.floor["sites"], None)

    def test_library_steps_and_trees(self):
        lib = e.servo_libraries.load()
        e.libraries(lib, self.floor["libraries"], None)
        lib["apps"][0]["missing"] += 1
        with self.assertRaises(ValueError):
            e.libraries(lib, self.floor["libraries"], None)
        lib = e.servo_libraries.load()
        lib["build"]["trees"]["servo"] = "a" * 40
        with self.assertRaises(ValueError):
            e.libraries(lib, self.floor["libraries"], None)

    def test_benchmark_rejects_incomplete_rounds_and_different_population(self):
        for key, path in e.servo_benchmarks.HISTORIES.items():
            saved = json.loads(path.read_bytes())
            floor = next(b for b in self.floor["speed"] if b["key"] == key)["runs"][-1]
            e.benchmark(key, saved, floor, saved)
            for value in (None, False, 0, float("nan")):
                bad = deepcopy(saved)
                bad["runs"][-1]["results"]["series"]["scores"][0] = value
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    e.benchmark(key, bad, floor, saved)
            bad = deepcopy(saved)
            bad["runs"][-1]["results"]["series"]["ms"].popitem()
            with self.assertRaises(ValueError):
                e.benchmark(key, bad, floor, saved)

    def test_private_and_unsafe_inputs(self):
        for bad in ({"link": "javascript:alert(1)"}, {"file": "https://user:password@example.com/"},
                    {"nested": [{"recording": "local"}]}, {"note": "</script><script>alert(1)"},
                    {"error": "/Users/name/private.html"}, {"token": "redacted"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                e.public_fields(bad)
        for sha, run in (("a" * 39, "1"), ("a" * 40, "1</script>")):
            with self.assertRaises(SystemExit):
                package.render(self.files.copy(), self.floor, sha, run)

    def test_edition_is_atomic_and_local(self):
        files = self.files.copy()
        data = {**self.floor, "updated": "1 Jan 2027, 00:00 UTC",
                "complete": {"passed": 115113, "urls": 128648, "webdriver": {}}}
        package.render(files, data, "a" * 40, "123456")
        self.assertEqual({k for k, old in self.files.items() if files[k] != old},
                         {"dashboard/index.html", "dashboard/data.json", "dashboard/notices.txt"})
        self.assertIn(b"2027-01-01T00:00:00Z", files["dashboard/index.html"])
        self.assertIn(b"Source run 123456", files["dashboard/index.html"])
        self.assertIn(b"2026-12-30", files["dashboard/latest.json"])
        files["dashboard/data.json"] += b" "
        with self.assertRaises(SystemExit):
            package.verify(files)
