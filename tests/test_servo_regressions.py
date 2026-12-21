import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_regressions import PANIC, compare, record, selection
from servo_score import PINS


class RegressionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def report(self, stage, tests, platform="linux", log=""):
        info = dict(product="servo", browser_version=stage, revision=PINS["wpt"],
                    processor="x86_64", os=platform, os_version="13", debug=False)
        path = self.root / (stage + ".json")
        path.write_text(json.dumps({"run_info": info, "results": tests}))
        path.with_suffix(".log").write_text(log)
        return stage, path

    def test_gains_do_not_hide_missing_assertions_and_new_crashes(self):
        before = {"a?x": ["OK", [["same", "FAIL"], ["same", "PASS"], ["gone", "FAIL"]]],
                  "a?y": ["FAIL", []], "b": ["PASS", []], "c": ["FAIL", []]}
        after = {"a?x": ["OK", [["same", "FAIL"]]], "a?y": ["PASS", []],
                 "b": ["TIMEOUT", []], "c": ["CRASH", []]}
        stats, flags = compare(before, after, set(before))
        self.assertEqual((stats["gains"], stats["losses"], stats["net"]), (1, 1, 0))
        self.assertEqual((stats["assertion_losses"], stats["missing_assertions"]), (1, 2))
        self.assertEqual(flags, [
            ("a?x", "gone", 1, "FAIL", ""), ("a?x", "same", 2, "PASS", ""),
            ("b", "", 0, "PASS", "TIMEOUT"), ("c", "", 0, "FAIL", "CRASH"),
        ])

    def test_matching_incomplete_reports_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "inventory"):
            compare({"a": ["PASS", []]}, {"a": ["PASS", []]}, {"a", "b"})

    def test_duplicate_and_platform_mismatch_leave_no_totals(self):
        row = {"test": "/a", "status": "PASS"}
        baseline = self.report("before", [row])
        directory = self.root / "result"
        for candidate in (self.report("other", [row], "mac"), self.report("duplicate", [row, row])):
            with self.assertRaises(ValueError):
                record(directory, "1", "owner", "pr", baseline, candidate, {"a"})
            self.assertFalse(directory.exists())

    def test_servo_panic_hook_includes_location(self):
        self.assertTrue(PANIC.search("pid:123 missing entry (thread Script#4, at path/file.rs:191)"))
        self.assertFalse(PANIC.search("pid:123 1: servoshell::panic_hook::panic_hook"))

    def test_panic_is_recorded_even_with_identical_statuses(self):
        row = {"test": "/a", "status": "FAIL"}
        baseline = self.report("before", [row])
        candidate = self.report("after", [row], log="thread 'script' panicked at x:1")
        directory = self.root / "result"
        record(directory, "1", "owner", "pr", baseline, candidate, {"a"})
        with (directory / "regressions.tsv").open() as stream:
            [panic] = csv.DictReader(stream, delimiter="\t")
        self.assertEqual((panic["owner"], panic["assertion"]), ("owner", "panic"))
        with self.assertRaises(FileExistsError):
            record(directory, "1", "owner", "pr", baseline, candidate, {"a"})

    def test_exact_shard_ids_and_url_variants(self):
        with patch("servo_regressions.reference", return_value=({"a?x": 1, "a?y": 2}, {})):
            shards = [selection(None, n) for n in range(1, 7)]
            self.assertEqual(set.union(*shards), {"a?x", "a?y"})
            self.assertEqual(sum(map(len, shards)), 2)
            urls = self.root / "focus.txt"
            urls.write_text("/a?x\n/a?x\n")
            with self.assertRaises(ValueError):
                selection(urls, None)
