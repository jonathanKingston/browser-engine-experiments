import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import blitz_overlap as overlap


class BlitzOverlapTests(unittest.TestCase):
    def test_selection_keeps_variants_and_requires_full_passes(self):
        report = {url: ("PASS", []) for url in ("a?x", "a?y", "b", "c", "d")}
        report["d"] = ("PASS", [("one", "PASS"), ("one", "FAIL")])
        nightly = {url: "FAIL" for url in report}
        nightly["c"] = "PASS"
        browsers = {"chrome": set(report), "safari": set(report) - {"b"}, "firefox": {"b"}}
        self.assertEqual(overlap.select(report, nightly, browsers), ({"a?x", "a?y", "b"}, {"a?x", "a?y"}))
        del nightly["a?y"]
        with self.assertRaisesRegex(ValueError, "missing"):
            overlap.select(report, nightly, browsers)

    def test_overlap_checks_each_url_and_browser(self):
        header = ["url", overlap.BASE, overlap.STAGE, "firefox_pass", "ladybird_pass"]
        row = ["a?x", "FAIL", "PASS", "1", "0"]
        browsers = {"firefox": {"a?x"}, "ladybird": set()}

        def read(*rows):
            return overlap.read_overlap(iter([header, *rows]), {"a?x"}, browsers,
                                        {"a?x": ["FAIL", []]}, {"a?x": ["PASS", []]})

        self.assertEqual(read(row), {"a?x": "PASS"})
        for rows in [[], [row, row], [["a?y", *row[1:]]], [[*row[:3], "0", "0"]],
                     [["a?x", "FAIL", "OK", "1", "0"]]]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                read(*rows)

    def test_later_measurements_include_losses(self):
        patches = [{"name": name} for name in (overlap.STAGE, "next", "full", "last")]
        old = {"a": "PASS", "b": "FAIL", "c": "FAIL"}
        rows = {"a": ["PASS", []], "b": ["PASS", []], "c": ["FAIL", []]}
        runs = [({"stage": "full"}, {}, rows)]
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "runs.json").write_text(json.dumps([{"stage": "full"}]))
            with patch.object(overlap, "FULL", path), patch.object(overlap, "PINS", {"patches": patches}), \
                    patch.object(overlap, "local_runs", return_value=runs), \
                    patch.object(overlap, "load_pair", return_value=({}, {"a": ["OK", []]})) as pair:
                latest = overlap.latest(old, old)
        pair.assert_called_once_with("full", patches[-1], old)
        self.assertEqual(latest, {"a": "OK", "b": "PASS", "c": "FAIL"})
        self.assertEqual(old["a"], "PASS")

    def test_saved_table(self):
        count, before, after, browsers, _ = overlap.snapshot()
        self.assertEqual((count, len(before), len(after)), (4105, 2267, 2267))
        self.assertEqual(sum("?" in url for url in after), 17)
        self.assertEqual(overlap.REPORT.read_text(), overlap.render(count, before, after, browsers))
