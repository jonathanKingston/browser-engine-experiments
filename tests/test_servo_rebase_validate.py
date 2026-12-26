import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import servo_rebase_validate as validation
from servo_score import PINS, rebase_runs, source_pins


class RebaseValidationTest(unittest.TestCase):
    """Use fake builds and wptrunner, with real stage ordering, result and regression checks."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name).resolve()
        self.series = self.out / "series"
        self.series.mkdir()

        def pins(rev):
            patches = [{"name": name, "trees": {"servo": rev + name}, "files": {}}
                       for name in ("one", "two", "three", "tip")]
            patches[1]["batch"] = patches[2]["batch"] = "three"
            return {"wpt": PINS["wpt"], "servo": rev * 40, "stylo": "f" * 40, "patches": patches}

        self.old = pins("a")
        self.new = pins("b")
        (self.series / "pins.json").write_text(json.dumps(self.new))
        self.calls = []
        self.change = lambda *args: None
        inventory = {"a": "PASS", "b": "FAIL", "control": "PASS"}
        for name, value in [
            ("servo_rebase_validate.PINS", self.old), ("servo_rebase_record.PINS", self.old),
            ("servo_rebase_validate.reference", lambda: (inventory, {})),
            ("servo_rebase_validate.load_pair", lambda *args: ({"control": []}, {})),
            ("servo_rebase_validate.prepare_harness", lambda *a, **kw: None),
            ("servo_rebase_validate.prepare", lambda *a, **kw: None),
            ("servo_rebase_validate.build", self.build), ("servo_rebase_validate.subprocess.run", self.run_wpt),
        ]:
            change = patch(name, value)
            change.start()
            self.addCleanup(change.stop)

    def build(self, checkout, stage, jobs, pins, webrtc, target):
        self.assertEqual(webrtc, "rtc")
        self.assertEqual(pins, self.old if checkout.name == "old" else self.new)
        self.calls.append(("build", checkout.name, stage))
        target.mkdir(exist_ok=True)
        binary = target / stage
        binary.write_text("fresh build")
        return binary

    def run_wpt(self, args, check):
        def option(name):
            return args[args.index("--" + name) + 1]
        self.assertTrue(check)
        stage = option("stage")
        build = option("out")
        side = build.name
        self.assertEqual(option("webrtc"), "rtc")
        self.assertEqual(option("series"), validation.DATA if side == "old" else self.series)
        self.assertTrue((build / "servo/target/release" / stage).exists())
        urls = option("urls").read_text().splitlines()
        again = "--isolate" in args
        self.calls.append(("measure", side, stage, urls, again))
        info = {"revision": PINS["wpt"], "browser_version": stage, "product": "servo",
                "os": "mac", "processor": "arm64", "os_version": "26", "debug": False,
                "harness": option("harness"), "isolated": again}
        rows = [{"test": url, "status": "FAIL" if url == "/b" and stage == "base" else "PASS"}
                for url in urls]
        self.change(side, stage, again, info, rows)
        with option("report").open("x") as report:
            json.dump({"run_info": info, "results": rows}, report)

    def test_batch_uses_its_saved_pages_and_four_way_report_uses_the_union(self):
        report = validation.validate(self.out, self.series, ["/a", "b"], ["two", "three"])
        raw = gzip.decompress(report.read_bytes())
        data = json.loads(raw)
        self.assertEqual(data["sources"], [source_pins(p)[stage] for p in (self.old, self.new)
                                           for stage in ("base", "tip")])
        self.assertEqual(data["wpt"], PINS["wpt"])
        base = {"a": ["PASS", []], "b": ["FAIL", []], "control": ["PASS", []]}
        delta = {"b": ["PASS", []]}
        self.assertEqual(data["suites"], {"affectedbbbbbbbbbb": [base, delta, {}, delta]})
        entry = {"to": self.new["servo"], "comparison": "tip", "suites": {"affectedbbbbbbbbbb": "Affected pages"},
                 "report_sha256": hashlib.sha256(raw).hexdigest(), "report": report.name}
        with patch("servo_score.archived_pins", return_value=self.old), \
                patch("servo_score.pins_for_revision", return_value=self.new):
            (_, runs), = rebase_runs(report, entry)
        self.assertEqual(runs, [base, {**base, **delta}, base, {**base, **delta}])
        self.assertEqual(self.calls[:8], [("build", side, stage) for side in ("old", "new")
                                          for stage in ("base", "one", "three", "tip")])
        self.assertEqual(self.calls[8:12], [("measure", side, stage, ["/control"], False)
                                            for side in ("old", "new") for stage in ("one", "three")])
        self.assertEqual(len(self.calls), 16)

    def test_no_drift_uses_a_nonempty_control_and_reruns_builds(self):
        first = validation.validate(self.out, self.series, [])
        second = validation.validate(self.out, self.series, [])
        self.assertNotEqual(first, second)
        self.assertEqual(len(self.calls), 16)
        self.assertEqual(self.calls[-1], ("measure", "new", "tip", ["/control"], False))

    def test_lost_repeated_assertion_is_diagnosed_even_if_the_loss_does_not_repeat(self):
        def change(side, stage, again, info, rows):
            lost = side == "new" and stage == "tip" and not again
            rows[0].update(status="OK", subtests=[{"name": "x", "status": status} for status in
                                                 ("FAIL", "FAIL" if lost else "PASS")])
        self.change = change
        with self.assertRaisesRegex(ValueError, "Servo losses"):
            validation.validate(self.out, self.series, ["a", "b"])
        self.assertEqual(self.calls[-4:], [("measure", side, stage, ["/a"], True)
                                           for side in ("old", "new") for stage in ("base", "tip")])
        detail, = self.out.rglob("losses.json")
        evidence = json.loads(detail.read_bytes())
        self.assertEqual(evidence["first"]["patched"], [["a", "x", 2, "PASS", "FAIL"]])
        self.assertEqual(evidence["repeat"]["patched"], [])
        self.assertFalse(list(self.out.rglob("rebase.json.gz")))

    def test_crash_and_a_new_upstream_pass_undone_by_the_series(self):
        failed, passed, crashed = ({"a": [s, []]} for s in ("FAIL", "PASS", "CRASH"))
        self.assertTrue(validation.regressions(failed, failed, failed, crashed)["patched"])
        self.assertTrue(validation.regressions(failed, failed, passed, failed)["local"])
        self.assertFalse(validation.regressions(passed, failed, passed, failed)["local"])

    def test_missing_or_mismatched_measurements_do_not_publish_a_report(self):
        for reason, damage in [
            ("URL inventory", lambda info, rows: rows.pop()),
            ("Duplicate", lambda info, rows: rows.append(rows[0])),
            ("Different platforms", lambda info, rows: info.update(processor="other")),
            ("Wrong Servo stage", lambda info, rows: info.update(revision="wrong")),
        ]:
            self.change = lambda side, stage, again, info, rows: side == "new" and damage(info, rows)
            with self.subTest(reason), self.assertRaisesRegex(ValueError, reason):
                validation.validate(self.out, self.series, ["a", "b"])
        self.assertFalse(list(self.out.rglob("rebase.json.gz")))

    def test_invalid_selections_or_incomplete_series_stop_before_builds(self):
        with self.assertRaisesRegex(ValueError, "Unknown affected URL"):
            validation.validate(self.out, self.series, ["unknown"])
        with self.assertRaisesRegex(ValueError, "Unknown resolution"):
            validation.validate(self.out, self.series, ["a"], ["unknown"])
        self.new["patches"].pop()
        (self.series / "pins.json").write_text(json.dumps(self.new))
        with self.assertRaisesRegex(ValueError, "Incomplete series"):
            validation.validate(self.out, self.series, ["a"])
        self.assertFalse(self.calls)

    def test_build_error_stops_before_tests(self):
        with patch.object(validation, "build", side_effect=subprocess.CalledProcessError(1, "mach")):
            with self.assertRaises(subprocess.CalledProcessError):
                validation.validate(self.out, self.series, ["a"])
        self.assertFalse(self.calls)


if __name__ == "__main__":
    unittest.main()
