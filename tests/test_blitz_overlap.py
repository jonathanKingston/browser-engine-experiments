import json
from pathlib import Path
import sys
import tempfile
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
        with patch.object(overlap, "PINS", {"patches": patches}), \
                patch.object(overlap, "focused_stages", return_value=patches), \
                patch.object(overlap, "local_runs", return_value=runs), \
                patch.object(overlap, "load_pair", return_value=({}, {"a": ["OK", []]})) as pair:
            latest, history = overlap.progress(old, old)
        pair.assert_called_once_with("full", patches[-1], old)
        self.assertEqual(latest, {"a": "OK", "b": "PASS", "c": "FAIL"})
        self.assertEqual(old["a"], "PASS")
        self.assertEqual(history, [
            ("full", 3, 1, 0, "2 / 3 (66.67%)"),
            ("last", 1, 0, 1, "1 / 3 (33.33%)"),
        ])

    def test_full_runs_replace_estimates_through_the_saved_build(self):
        patches = [{"name": name} for name in (overlap.STAGE, "partial", "full", "saved", "future")]
        old = {"a?x": "PASS", "a?y": "FAIL"}
        first = {"a?x": ["TIMEOUT", []], "a?y": ["PASS", []]}
        runs = [
            ({"stage": "full"}, {}, first),
            ({"stage": "saved"}, {}, {**first, "a?x": ["PASS", []]}),
            ({"stage": "future"}, {}, first),
        ]
        with patch.object(overlap, "PINS", {"patches": patches}), \
                patch.object(overlap, "focused_stages", return_value=patches), \
                patch.object(overlap, "local_runs", return_value=runs), \
                patch.object(overlap, "load_pair") as pair:
            latest, history = overlap.progress(old, old, "saved")
        pair.assert_not_called()
        self.assertEqual(latest, {"a?x": "PASS", "a?y": "PASS"})
        self.assertEqual(history, [
            ("full", 2, 1, 1, "1 / 2 (50.00%)"),
            ("saved", 2, 1, 0, "2 / 2 (100.00%)"),
        ])

    def test_focused_history_counts_retests_once_and_stops_at_published_build(self):
        patches = [{"name": name} for name in (overlap.STAGE, "text", "grid", "future")]
        old = {"a?x": "FAIL", "a?y": "PASS", "b": "TIMEOUT"}
        pairs = [
            ({}, {"a?x": ["PASS", []], "b": ["FAIL", []], "extra": ["PASS", []]}),
            ({}, {"a?x": ["PASS", []], "a?y": ["TIMEOUT", []]}),
        ]
        with patch.object(overlap, "PINS", {"patches": patches}), \
                patch.object(overlap, "focused_stages", return_value=patches), \
                patch.object(overlap, "local_runs", return_value=[]), \
                patch.object(overlap, "load_pair", side_effect=pairs) as pair:
            latest, history = overlap.progress(old, old, "grid")
        self.assertEqual(pair.call_count, 2)
        self.assertEqual(history, [
            ("text", 2, 1, 0, "2 / 3 (66.67%)"),
            ("grid", 2, 0, 1, "1 / 3 (33.33%)"),
        ])
        self.assertEqual(latest, {"a?x": "PASS", "a?y": "TIMEOUT", "b": "FAIL"})

    def test_saved_table(self):
        count, before, after, browsers, nightly = overlap.snapshot()
        self.assertEqual((count, len(before), len(after)), (4105, 2267, 2267))
        self.assertEqual(sum("?" in url for url in after), 17)
        # The report ends at the newest full run, whichever that is.
        latest = json.loads((overlap.FULL / "runs.json").read_text())[-1]["stage"]
        report = overlap.render(count, before, after, browsers, nightly, overlap.report_through())
        self.assertIn("| `gridaxes` | 2,267 | 75 | 0 | 1,133 / 2,267 (49.98%) |", report)
        self.assertRegex(report, rf"Servo passed \*\*[\d,]+ / 2,267 \([\d.]+%\)\*\* at `{latest}`, the latest build")
        self.assertEqual(overlap.REPORT.read_text(), report)

    def test_report_ends_at_the_newest_full_run(self):
        with tempfile.TemporaryDirectory() as directory:
            runs = Path(directory) / "runs.json"
            runs.write_text(json.dumps([{"stage": "base"}, {"stage": "one"}]))
            with patch.object(overlap, "FULL", Path(directory)):
                self.assertEqual(overlap.report_through(), "one")
                runs.write_text(json.dumps([{"stage": "base"}, {"stage": "one"}, {"stage": "two"}]))
                self.assertEqual(overlap.report_through(), "two")
