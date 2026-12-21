import contextlib
import csv
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from compare import (KNOWN, SAVED, STAGES, affected_reference, checks, compare, load_suite,
                     losses, write_areas)
from run import suites_for
from setup import DATA, PINS, WPT_STAGES, affected


class BlitzTests(unittest.TestCase):
    def test_wpt_selects_upstream_directories_separately_from_table_samples(self):
        self.assertEqual(suites_for("wpt"), {"wpt": ["css", "svg"]})
        self.assertEqual(set(suites_for("all")), {"tables", "related"})
        self.assertEqual(suites_for("affected"), {"affected": affected()})

    def test_saved_wpt_baseline(self):
        folder = SAVED / "wpt"
        meta = json.loads((folder / "run.json").read_text())
        self.assertEqual(meta["suites"], suites_for("wpt"))
        self.assertEqual(meta["blitz"], PINS["blitz"])
        self.assertEqual(meta["wpt"], PINS["wpt"])
        self.assertEqual(list(meta["trees"]), WPT_STAGES)
        self.assertEqual(STAGES[:len(WPT_STAGES)], WPT_STAGES)
        for patch in PINS["patches"][:len(WPT_STAGES) - 1]:
            self.assertEqual(meta["trees"][patch["stage"]], patch["tree"])
        runs = load_suite(SAVED, "wpt", PINS)
        self.assertEqual(len(runs[0]), 38113)
        self.assertEqual(sum(p.startswith("css/") for p in runs[0]), 36487)
        self.assertEqual(sum(p.startswith("svg/") for p in runs[0]), 1626)
        self.assertEqual(set(affected()) - runs[0].keys(),
                         {"forced-colors-mode/forced-colors-mode-19.html"})
        self.assertEqual([sum(r[0] == "PASS" for r in run.values()) for run in runs],
                         [20398, 20447, 20632])
        with (folder / "changes.csv").open() as stream:
            changed = {row["test"] for row in csv.DictReader(stream)}
        self.assertEqual(changed, {p for p in runs[0] if any(r[p] != runs[0][p] for r in runs[1:])})
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(compare("wpt", runs, runs), [])
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "areas.csv"
            write_areas(file, runs)
            self.assertEqual(file.read_bytes(), (folder / "areas.csv").read_bytes())

    def test_area_counts_preserve_variants_and_partial_results(self):
        report = {"css/css-grid/sub/a.html?x": ("FAIL", [("a", "FAIL"), ("a", "PASS")]),
                  "css/css-grid/sub/a.html?y": ("PASS", []),
                  "svg/test.html?path=a/b": ("SKIP", []),
                  "svg/types/test.html": ("TIMEOUT", [])}
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "areas.csv"
            write_areas(file, [report])
            with file.open() as stream:
                rows = {r["area"]: r for r in csv.DictReader(stream)}
        grid = rows["css/css-grid"]
        self.assertEqual([grid[k] for k in ("files", "pass", "fail", "checks", "checks_passed")],
                         ["2", "1", "1", "3", "2"])
        self.assertEqual(rows["svg"]["skip"], "1")
        self.assertEqual(rows["svg/types"]["timeout"], "1")

    def test_saved_results_and_focused_selection(self):
        changed = set()
        upstream = {}
        for suite, total, expected, passed_checks in [
            ("tables", 732,
             [347, 367, 439, 465, 610, 618, 622, 630, 636, 639, 641],
             [883, 1024, 1097, 1205, 1371, 1417, 1421, 1429, 1435, 1438, 1440]),
            ("related", 1768,
             [954, 983, 1094, 1110, 1202, 1203, 1203, 1232, 1232, 1232, 1232],
             [1577, 1605, 1718, 1738, 1868, 1869, 1869, 1898, 1898, 1898, 1898]),
        ]:
            runs = load_suite(SAVED, suite, PINS)
            upstream.update(runs[0])
            self.assertEqual(len(runs[0]), total)
            if suite == "related":
                self.assertEqual(set(runs[0]), set((DATA / "related.txt").read_text().splitlines()))
            self.assertEqual([sum(r[0] == "PASS" for r in run.values()) for run in runs], expected)
            self.assertEqual([sum(checks(r).count("PASS") for r in run.values()) for run in runs],
                             passed_checks)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(compare(suite, runs, runs), [])
            changed.update(p for p in runs[0] if any(run[p] != runs[0][p] for run in runs[1:]))
        controls = (DATA / "controls.txt").read_text().splitlines()
        self.assertEqual(len(controls), 85)
        self.assertEqual(len(set(controls)), len(controls))
        self.assertTrue(changed.isdisjoint(controls))
        extra = set(controls) - upstream.keys()
        self.assertEqual(len(extra), 17)
        for run in affected_reference():
            self.assertEqual(set(run), set(affected()))
            self.assertTrue(all(run[p][0] == "PASS" for p in extra))
        self.assertEqual(sum(upstream[p][0] == "PASS" for p in controls if p in upstream), 67)
        self.assertEqual(set(affected()), changed.union(controls))
        self.assertEqual(len(affected()), 678)

    def test_table_regressions_stay_fixed(self):
        paths = {
            "css/css-break/table/break-before-second-row.html",
            "css/css-multicol/table/balance-table-with-fractional-height-row.html",
            "css/css-text/wrap-inside/wrap-inside-avoid-inline-table-child.html",
        }
        self.assertTrue(paths.issubset(affected()))
        with (SAVED / "table-fixes.csv").open() as stream:
            evidence = {(row["stage"], row["test"]): row for row in csv.DictReader(stream)}
        for path in paths:
            self.assertEqual(evidence["unfixed", path]["status"], "FAIL")
            for stage, run in zip(STAGES, load_suite(SAVED, "related", PINS)):
                status, subs = run[path]
                self.assertEqual(status, "PASS", (stage, path))
                if stage in STAGES[:STAGES.index("anonymous")]:
                    continue
                item = evidence[stage, path]
                self.assertEqual(item["status"], "PASS")
                if "fractional-height" in path:
                    self.assertEqual(subs, [("If we have room for the line, we have room for all we need", "PASS")])
                    self.assertEqual(item["assertion"], "PASS")
                else:
                    self.assertTrue(item["test_png_sha256"])
                    self.assertEqual(item["test_png_sha256"], item["reference_png_sha256"])

    def test_anonymous_table_controls(self):
        runs = load_suite(SAVED, "tables", PINS)
        before, after = runs[STAGES.index("rows")], runs[STAGES.index("anonymous")]
        cases = [p for p in before if p.startswith("css/CSS2/tables/table-anonymous-objects-")]
        self.assertEqual(len(cases), 162)
        self.assertEqual(sum(before[p][0] == "PASS" for p in cases), 43)
        self.assertTrue(all(after[p][0] == "PASS" for p in cases))
        with (SAVED / "anonymous-images.csv").open() as stream:
            images = list(csv.DictReader(stream))
        self.assertEqual(len({r["Path"] for r in images}), 545)
        for r in images:
            self.assertEqual(before[r["Path"]][0], r["Rows"])
            self.assertEqual(after[r["Path"]][0], r["Full patch"])
            self.assertEqual(r["Width fix only"], r["Rows"])
        wins = [r for r in images if r["Rows"] == "FAIL" and r["Full patch"] == "PASS"]
        self.assertEqual(len(wins), 143)
        self.assertTrue(all(r["Bit-identical after"] == "True" for r in wins))
        self.assertEqual(sum(r["Without width fix"] == "PASS" for r in wins), 53)
        self.assertEqual(sum(r["Reference PNG changed"] == "True" for r in wins), 90)

    def test_track_and_cell_changes(self):
        with (SAVED / "track-images.csv").open() as stream:
            images = list(csv.DictReader(stream))
        self.assertEqual(len(images), 57)
        for suite, count in [("tables", 27), ("related", 30)]:
            runs = load_suite(SAVED, suite, PINS)
            before, after = runs[STAGES.index("anonymous")], runs[STAGES.index("rowspan")]
            wins = set()
            for path, row in before.items():
                self.assertEqual(list(losses("rowspan", path, row, after[path])), [])
                if row == ("FAIL", []) and after[path] == ("PASS", []):
                    wins.add(path)
            self.assertEqual(len(wins), count)
            self.assertEqual({r["Path"] for r in images if r["Suite"] == suite}, wins)
        for r in images:
            self.assertNotEqual(r["Test before"], r["Test after"])
            self.assertEqual(r["Test after"], r["Reference after"])
            self.assertEqual(r["Reference before"], r["Reference after"])

    def test_subtest_loss_in_failing_file_with_duplicate_names(self):
        before = ("FAIL", [("a", "FAIL"), ("a", "PASS")])
        after = ("FAIL", [("a", "PASS"), ("a", "FAIL")])
        issues = list(losses("columns", "test", before, after))
        self.assertEqual(issues, ["test [a #2] PASS -> FAIL"])

    def test_known_loss_is_specific_to_one_patch_and_one_assertion(self):
        _, path, name, _ = KNOWN
        left = ("FAIL", [(name, "PASS")])
        right = ("FAIL", [(name, "FAIL")])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(list(losses("columns", path, left, right)))
        self.assertTrue(list(losses("borders", path, left, right)))
        self.assertTrue(list(losses("columns", path, left, ("TIMEOUT", right[1]))))

    def test_missing_coverage_and_timeouts(self):
        with self.assertRaises(ValueError):
            list(losses("columns", "test", ("FAIL", [("a", "FAIL")]), ("FAIL", [])))
        with self.assertRaises(ValueError):
            compare("tables", [{"a": ("FAIL", [])}, {}, {}], [])
        self.assertTrue(list(losses("columns", "test", ("FAIL", []), ("TIMEOUT", []))))

    def test_new_wins_cannot_replace_saved_wins_or_move_them_to_a_later_patch(self):
        fail, passed = ("FAIL", []), ("PASS", [])
        base = dict.fromkeys(["first", "second", "extra", "last"], fail)
        columns = dict(base, first=passed)
        saved = [base, columns, dict(columns, second=passed)]
        runs = [base, dict(base, extra=passed), dict(columns, extra=passed, last=passed)]
        with contextlib.redirect_stdout(io.StringIO()):
            errors = compare("affected", runs, saved)
        self.assertEqual(errors, ["columns: missing saved gain for first",
                                  "borders: missing saved gain for second"])

    def test_saved_subtest_gains_are_checked_by_occurrence(self):
        base = {"test": ("FAIL", [("a", "FAIL"), ("a", "FAIL")])}
        saved = {"test": ("FAIL", [("a", "FAIL"), ("a", "PASS")])}
        other = {"test": ("FAIL", [("a", "PASS"), ("a", "FAIL")])}
        with contextlib.redirect_stdout(io.StringIO()):
            errors = compare("related", [base, other, other], [base, saved, saved])
        self.assertEqual(errors, ["columns: missing saved gain for test [a #2]"])

    def test_upstream_coverage_is_reported_and_missing_tests_need_review(self):
        base = {"fixed": ("FAIL", []), "gone": ("FAIL", [])}
        saved = dict.fromkeys(base, ("PASS", []))
        runs = [{"fixed": ("PASS", [])}] * 3
        with contextlib.redirect_stdout(io.StringIO()) as output:
            errors = compare("related", runs, [base, saved, saved])
        self.assertIn("Already passing upstream: fixed", output.getvalue())
        self.assertEqual(errors, ["columns: missing saved gain for gone"])

    def test_redundant_patches_are_flagged(self):
        fixed = {"test": ("PASS", [])}
        with contextlib.redirect_stdout(io.StringIO()):
            errors = compare("tables", [fixed] * len(STAGES), [fixed] * len(STAGES))
        self.assertEqual(len(errors), len(STAGES) - 1)
