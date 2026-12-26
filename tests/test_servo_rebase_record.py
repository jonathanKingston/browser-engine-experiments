import copy
import gzip
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_rebase_record as recorder
import servo_score


class RebaseRecordTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.data, self.series = root / "servo", root / "series"
        for directory in ("history", "notes", "results/full", "patches"):
            (self.data / directory).mkdir(parents=True)
        (self.series / "patches").mkdir(parents=True)
        self.base = "0" * 40
        self.old = {"servo": "1" * 40, "stylo": "2" * 40, "wpt": "3" * 40, "patches": [
            {"name": "example",
             "files": {"servo": "patches/example.patch", "stylo": "patches/example-stylo.patch"},
             "trees": {"servo": "4" * 40, "stylo": "5" * 40}, "focused_sha256": "a" * 64},
        ]}
        self.new = copy.deepcopy(self.old)
        self.new["servo"] = "6" * 40
        self.new["patches"][0]["trees"] = {"servo": "7" * 40, "stylo": "8" * 40}
        del self.new["patches"][0]["files"]["stylo"]
        for directory, pins in ((self.data, self.old), (self.series, self.new)):
            (directory / "pins.json").write_text(json.dumps(pins))
        (self.data / "patches/example.patch").write_bytes(b"original")
        (self.data / "patches/example-stylo.patch").write_bytes(b"landed")
        (self.series / "patches/example.patch").write_bytes(b"refreshed")
        (self.data / "results/full/runs.json").write_text(json.dumps(
            [{"stage": "base"}, {"stage": "example"}, {"stage": "example", "build": "libwebrtc"}]))
        (self.data / "README.md").write_text(
            f"[current replay revision](https://github.com/servo/servo/tree/{self.old['servo']})")
        self.suite = "affected" + self.new["servo"][:10]
        self.report = {
            "sources": [servo_score.source_pins(pins)[name] for pins in (self.old, self.new)
                        for name in ("base", "example")],
            "wpt": self.old["wpt"], "platform": {"os": "linux", "processor": "x86_64"},
            "suites": {self.suite: [{"page": ["FAIL", []]}, {}, {}, {"page": ["PASS", []]}]},
        }
        for module in (servo_score, recorder):
            self.enterContext(patch.multiple(module, DATA=self.data, PINS=self.old, REBASES=[]))
        self.git = self.enterContext(patch.object(recorder, "git", side_effect=[self.base, ""]))
        self.run = self.enterContext(patch.object(recorder.subprocess, "run"))

    def record(self):
        path = self.series / "report.json.gz"
        path.write_bytes(gzip.compress(json.dumps(self.report).encode()))
        recorder.record(self.series, path, "Stylo now covers this.", self.base)

    def test_round_trip_preserves_original_measurements_and_patch_digests(self):
        self.record()
        entry, = json.loads((self.data / "rebases.json").read_text())
        self.assertEqual(entry["full_runs"], ["example"])
        self.assertEqual(json.loads((self.data / "pins.json").read_text()), self.new)
        self.assertEqual((self.data / "patches/example.patch").read_bytes(), b"refreshed")
        self.assertFalse((self.data / "patches/example-stylo.patch").exists())
        with patch.multiple(servo_score, PINS=self.new, REBASES=[entry], RESULTS=self.data / "results"):
            saved = servo_score.archived_pins(entry)
            self.assertEqual(saved["patch_commit"], self.base)
            self.assertEqual(saved["patches"], self.old["patches"])
            self.assertEqual(saved["patch_sha256"], {
                "patches/example.patch": hashlib.sha256(b"original").hexdigest(),
                "patches/example-stylo.patch": hashlib.sha256(b"landed").hexdigest(),
            })
            runs = dict(servo_score.rebase_runs(rebase=entry))[self.suite]
            self.assertEqual([run["page"][0] for run in runs], ["FAIL", "FAIL", "FAIL", "PASS"])
        self.assertIn(self.new["servo"], (self.data / "README.md").read_text())
        self.assertIn("Stylo now covers this.", next((self.data / "notes").glob("*.md")).read_text())
        self.assertEqual([call.args[0][1] for call in self.run.call_args_list],
                         ["scripts/servo_score.py", "scripts/servo_results.py"])

    def test_rejects_incomplete_or_relabelled_series(self):
        for pins in (self.old, {**self.new, "patches": []}, {**self.new, "wpt": "other"},
                     {**self.new, "patches": [{**self.new["patches"][0], "focused_sha256": "b" * 64}]}):
            with self.assertRaises(ValueError):
                recorder.check_series(pins)

    def test_crate_updates_preserve_unrelated_locks_and_require_both_pins(self):
        kept = {"usvg": {"version": "0.51.0", "checksum": "1" * 64}}
        self.old.update(mozjs="a" * 40, hyper="b" * 40, crates=kept)
        for pins in (self.old, self.new):
            pins["patches"][0]["files"].update(mozjs="patches/example-mozjs.patch",
                                               hyper="patches/example-hyper.patch")
        moved = {"mozjs": {"version": "153.9.0-1", "checksum": "2" * 64},
                 "hyper": {"version": "1.13.1", "checksum": "3" * 64}}
        self.new.update(mozjs="c" * 40, hyper="d" * 40, crates={**kept, **moved})
        recorder.check_series(self.new)
        for change in ({"mozjs": "a" * 40}, {"hyper": "bad"}, {"crates": moved},
                       {"crates": kept}, {"crates": {**kept, **moved, "extra": {}}}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                recorder.check_series({**self.new, **change})
        for change in ({"checksum": "bad"}, {"version": "bad"}, {"repo": "other"}):
            with self.subTest(change=change), patch.dict(moved["mozjs"], change), self.assertRaises(ValueError):
                recorder.check_series(self.new)

    def test_wrong_report_and_changed_checkout_stop_before_archiving(self):
        self.report["sources"].reverse()
        with self.assertRaisesRegex(ValueError, "wrong sources"):
            self.record()
        self.git.side_effect = [self.base, " M servo/pins.json"]
        with self.assertRaisesRegex(ValueError, "clean Servo"):
            self.record()
        self.assertFalse(list((self.data / "history").iterdir()))
        self.run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
