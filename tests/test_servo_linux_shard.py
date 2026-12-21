import csv
import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_linux_shard import BASE, FINAL, BATCHES, inspect
from servo_score import PINS


class LinuxShardTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.run_dir = Path(temp.name)
        select = patch("servo_linux_shard.selection", return_value={"a?q", "b"})
        select.start()
        self.addCleanup(select.stop)
        stages = [dict(stage=s, input_commit=s, binary_sha256=s) for s in (BASE, FINAL)]
        inputs = dict(wpt=PINS["wpt"], processes=12, builds=stages)
        (self.run_dir / "builds.json").write_text(json.dumps(inputs))
        (self.run_dir / "series.json").write_text("{}")
        self.host = dict(os="linux", os_version="13", processor="x86_64", debug=False)
        reports = {batch: {BASE: {}} for batch in BATCHES}
        reports["objects"][BASE]["a?q"] = ["PASS", []]
        reports["losses1"] = reports["objects"]
        focused = dict(wpt=PINS["wpt"], platform=self.host, reports=reports)
        (self.run_dir / "focused.json.gz").write_bytes(gzip.compress(json.dumps(focused).encode()))

    def report(self, stage, rows, ends=2):
        directory = self.run_dir / stage
        directory.mkdir()
        info = dict(self.host, product="servo", browser_version=stage, revision=PINS["wpt"])
        (directory / "shard-1.json").write_text(json.dumps(dict(run_info=info, results=rows)))
        log = " 0:01.10 SUITE_START: web-platform-test - running 2 tests\n"
        if stage == FINAL:
            log += "thread 'script' panicked at file.rs:1\n"
        (directory / "shard-1.log").write_text(log + " 1:00.25 TEST_END: ...\n" * ends)

    def cases(self, name):
        with (self.run_dir / name).open(newline="") as stream:
            return list(csv.DictReader(stream, delimiter="\t"))

    def test_two_phases(self):
        self.report(FINAL, [dict(test="/a?q", status="ERROR"), dict(test="/b", status="CRASH")])
        inspect(self.run_dir, FINAL, 1)
        self.assertEqual(self.cases("regressions.tsv"), [])
        self.assertEqual([r["url"] for r in self.cases("screen.tsv")], ["/a?q"])
        observations = self.cases("observations.tsv")
        self.assertEqual([r["after"] for r in observations], ["ERROR", "CRASH", FINAL])
        self.assertTrue(all(r["before"] == "UNPAIRED" and r["owner"] for r in observations))
        directory = self.run_dir / "ledger/shard-1"
        self.assertEqual((directory / "priority.txt").read_text(), "/a?q\n/b\n")
        self.report(BASE, [dict(test="/a?q", status="ERROR"), dict(test="/b", status="FAIL")])
        inspect(self.run_dir, BASE, 1)
        self.assertEqual([r["url"] for r in self.cases("regressions.tsv")], ["/b", ""])
        self.assertEqual((directory / "matched/repeat.txt").read_text(), "/b\n")
        self.assertEqual(self.cases("observations.tsv"), observations)
        with self.assertRaises(FileExistsError):
            inspect(self.run_dir, FINAL, 1)

    def test_different_query_is_incomplete(self):
        self.report(FINAL, [dict(test="/a", status="PASS"), dict(test="/b", status="PASS")])
        with self.assertRaisesRegex(ValueError, "inventory"):
            inspect(self.run_dir, FINAL, 1)
        evidence = self.run_dir / FINAL / "shard-1.incomplete.json"
        self.assertEqual(json.loads(evidence.read_bytes()), {"missing": ["a?q"], "extra": ["a"]})
        self.assertFalse((self.run_dir / "regressions.tsv").exists())

    def test_truncated_log_does_not_advance(self):
        self.report(FINAL, [dict(test="/a?q", status="PASS"), dict(test="/b", status="PASS")], 1)
        with self.assertRaisesRegex(ValueError, "Log inventory"):
            inspect(self.run_dir, FINAL, 1)
        self.assertFalse((self.run_dir / FINAL / "shard-1.checked").exists())
