import contextlib
import csv
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from burndown import coverage
from compare import (SAVED, STAGES, affected_reference, checks, compare, load_suite, losses, outcomes,
                     read_report, write_areas)
from replay_recovery import changes as recovery_changes
from run import FULL_QUARANTINE, runner_quarantine, suites_for
from setup import DATA, PINS, ROOT, affected


class BlitzTests(unittest.TestCase):
    def test_wpt_selects_upstream_directories_separately_from_table_samples(self):
        self.assertEqual(suites_for("wpt"), {"wpt": ["css", "svg"]})
        self.assertEqual(suites_for("full"), {"full": ["full"]})
        self.assertEqual(set(suites_for("all")), {"tables", "related"})
        self.assertEqual(suites_for("affected"), {"affected": affected()})

    def test_full_quarantine_only_applies_during_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = Path(tmp)
            file = engine / "wpt/runner/timeout-quarantine.txt"
            file.parent.mkdir(parents=True)
            original = "existing.html testdriver\n"
            entry = f"{FULL_QUARANTINE} unbounded-job-execution"
            file.write_text(original)
            for suite in ("full", "wpt"):
                meta = {"suites": suites_for(suite)}
                expected = original + (entry + "\n" if suite == "full" else "")
                with runner_quarantine(engine, meta):
                    self.assertEqual(file.read_text(), expected)
                    self.assertEqual(meta.get("quarantine", []), [entry] if suite == "full" else [])
                self.assertEqual(file.read_text(), original)
            file.write_text(original + entry + "\n")
            with runner_quarantine(engine, {"suites": suites_for("full")}):
                self.assertEqual(file.read_text(), original + entry + "\n")

    def test_saved_wpt_baseline(self):
        folder = SAVED / "wpt"
        meta = json.loads((folder / "run.json").read_text())
        self.assertEqual(meta["suites"], suites_for("wpt"))
        self.assertEqual(meta["blitz"], PINS["blitz"])
        self.assertEqual(meta["wpt"], PINS["wpt"])
        self.assertEqual(meta["calc_size"], PINS["calc_size"])
        for patch in PINS["patches"]:
            self.assertEqual(meta["trees"][patch["stage"]], patch["tree"])
        runs = load_suite(SAVED, "wpt", PINS)
        self.assertEqual(len(runs[0]), 38113)
        self.assertEqual(sum(p.startswith("css/") for p in runs[0]), 36487)
        self.assertEqual(sum(p.startswith("svg/") for p in runs[0]), 1626)
        self.assertEqual(set(affected()) - runs[0].keys(),
                         {"forced-colors-mode/forced-colors-mode-19.html"})
        self.assertEqual([sum(r[0] == "PASS" for r in run.values()) for run in runs],
                         [20398, 20448, 20633])
        with (folder / "changes.csv").open() as stream:
            changed = {row["test"] for row in csv.DictReader(stream)}
        self.assertEqual(changed, {p for p in runs[0] if any(r[p] != runs[0][p] for r in runs[1:])})
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(compare("wpt", runs, runs), [])
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "areas.csv"
            write_areas(file, runs)
            self.assertEqual(file.read_bytes(), (folder / "areas.csv").read_bytes())
            self.assertEqual(coverage(file), (folder / "coverage.md").read_text())

    def test_saved_full_baseline(self):
        folder = SAVED / "full"
        meta = json.loads((folder / "run.json").read_text())
        self.assertEqual(meta["suites"], suites_for("full"))
        self.assertEqual(meta["quarantine"], [FULL_QUARANTINE + " unbounded-job-execution"])
        ci = json.loads((SAVED / "wpt/run.json").read_text())
        for key in ("blitz", "wpt", "renderer", "trees", "calc_size"):
            self.assertEqual(meta[key], ci[key])

        runs = load_suite(SAVED, "full", PINS)
        self.assertEqual(len(runs[0]), 68026)
        omitted = set((folder / "omitted.txt").read_text().splitlines())
        self.assertTrue(omitted.isdisjoint(runs[0]))
        self.assertEqual(len(runs[0]) + len(omitted), 68140)
        with (folder / "changes.csv").open() as stream:
            changed = {row["test"] for row in csv.DictReader(stream)}
        self.assertEqual(changed, {p for p in runs[0] if any(r[p] != runs[0][p] for r in runs[1:])})
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(compare("full", runs, runs), [])

        # The candidate endpoints are evidence, outside the default patch replay.
        stages = [*STAGES, "0015", "0020"]
        for name in stages[len(STAGES):]:
            report = folder / meta["candidate_reports"][name]
            runs.append(read_report(report, PINS["blitz"], PINS["wpt"]))
        stages.append("recovered")
        runs.append(read_report(folder / "recovered.json.gz", PINS["blitz"], PINS["wpt"]))
        self.assert_recovery(runs[-2], runs[-1])
        self.assert_crash_replay(runs[-1])
        for run in runs:
            self.assertTrue(run.keys() == runs[0].keys())
            self.assertEqual(run[FULL_QUARANTINE][0], "SKIP")
            self.assertEqual(sum(row[0] != "SKIP" for row in run.values()), 65912)
        self.assert_burndown_scores(runs)
        subsets = [{p: v for p, v in r.items() if p.startswith(("css/", "svg/"))} for r in runs]
        self.assert_burndown_scores(subsets)
        self.assertTrue(subsets[-1] == subsets[-2])
        for actual, saved in zip(subsets, load_suite(SAVED, "wpt", PINS)):
            self.assertTrue(actual == saved)

        # Candidates can reach new assertions in tests that previously timed out.
        changes = []
        for path in sorted(runs[0]):
            if runs[2][path] == runs[3][path] == runs[4][path]:
                continue
            results = [dict(outcomes(path, run[path])) for run in runs[2:5]]
            for key in sorted(set().union(*results)):
                statuses = [result.get(key, "") for result in results]
                if len(set(statuses)) > 1:
                    changes.append([key[0], key[1], str(key[2]), *statuses])
        with (folder / "candidates.csv").open() as stream:
            self.assertEqual(list(csv.reader(stream))[1:], changes)

        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "areas.csv"
            write_areas(file, runs, stages)
            self.assertEqual(file.read_bytes(), (folder / "areas.csv").read_bytes())
            self.assertEqual(coverage(file, full=True), (folder / "coverage.md").read_text())

    def assert_recovery(self, baseline, recovered):
        with (SAVED / "full/recovery/changes.csv").open() as stream:
            expected = list(csv.reader(stream))[1:]
        self.assertEqual(list(recovery_changes(baseline, recovered)), expected)
        # Check the original regressions even if a later snapshot gains other passes.
        with (SAVED / "full/candidates.csv").open() as stream:
            losses = [r for r in csv.DictReader(stream)
                      if r["after_0002"] == "PASS" and r["after_0020"] != "PASS"]
        self.assertEqual(sum(row["instance"] == "0" for row in losses), 4)
        self.assertEqual(sum(row["instance"] != "0" for row in losses), 38)
        for row in losses:
            path = row["test"]
            key = (path, row["subtest"], int(row["instance"]))
            self.assertEqual(dict(outcomes(path, recovered[path]))[key], "PASS", key)

    def assert_crash_replay(self, recovered):
        folder = SAVED / "full/crashes"
        paths = (folder / "paths.txt").read_text().splitlines()
        fixed = read_report(folder / "fixed.json.gz", PINS["blitz"], PINS["wpt"])
        self.assertEqual(sorted(fixed), paths)
        with (SAVED / "full/recovery/changes.csv").open() as stream:
            gains = {r["test"] for r in csv.DictReader(stream)
                     if r["instance"] == "0" and r["after"] == "PASS"}
        self.assertTrue(gains.issubset(fixed))
        crashes = {p for p, row in recovered.items() if row[0] == "CRASH"}
        self.assertEqual({p for p in paths if fixed[p] != recovered[p]}, crashes)
        self.assertEqual(sorted(fixed[p][0] for p in crashes), ["FAIL", "PASS", "PASS"])
        delta = list(recovery_changes({p: recovered[p] for p in paths}, fixed))
        with (folder / "replay.csv").open() as stream:
            rows = list(csv.reader(stream))[1:]
        self.assertEqual(delta, sorted(row[1:] for row in rows))

    def test_recovery_cannot_trade_passes_or_drop_repeated_assertions(self):
        before = {"a": ("PASS", []), "b": ("FAIL", [("x", "FAIL"), ("x", "PASS")])}
        for after in ({"b": before["b"]},
                      dict(before, a=("FAIL", []), b=("PASS", [("x", "PASS"), ("x", "PASS")])),
                      dict(before, b=("FAIL", [("x", "PASS")]))):
            with self.assertRaises(ValueError):
                list(recovery_changes(before, after))

    def assert_burndown_scores(self, runs):
        readme = (ROOT / "README.md").read_text()
        previous = None
        for run in runs:
            passed = {path for path, row in run.items() if row[0] == "PASS"}
            changes = "—"
            if previous is not None:
                changes = f"{len(passed - previous):,} / {len(previous - passed):,}"
            previous = passed
            statuses = [s for row in run.values() for s in checks(row)]
            wins = statuses.count("PASS")
            self.assertIn(f"| {len(passed):,} / {len(run):,} | {len(passed) / len(run):.2%} | "
                          f"{changes} | {len(run) - len(passed):,} | "
                          f"{wins:,} / {len(statuses):,} ({wins / len(statuses):.2%}) |", readme)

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

    def test_full_coverage_keeps_directories_and_areas_separate(self):
        report = {"html/a.html": ("SKIP", []),
                  "html/forms/b.html": ("FAIL", [("x", "PASS"), ("x", "FAIL")]),
                  "dom/ranges/test.html": ("TIMEOUT", []),
                  "FileAPI/test.html": ("CRASH", [])}
        final = {**report, "html/forms/b.html": ("PASS", [("x", "PASS"), ("x", "PASS")])}
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "areas.csv"
            write_areas(file, [report, report, final])
            directories, areas = coverage(file, full=True).split("## Areas")
        total = "| **Total** | 3 / 4 | 0 | 0 | 1 | 25.00% | 3 | 2 / 5 |"
        self.assertIn(total, directories)
        self.assertIn(total, areas)
        self.assertIn("| `html` | 1 / 2 | 0 | 0 | 1 | 50.00% | 1 | 2 / 3 |", directories)
        self.assertIn("| `html` | 0 / 1 | 0 | 0 | 0 | 0.00% | 1 | 0 / 1 |", areas)
        self.assertIn("| `html/forms` | 1 / 1 | 0 | 0 | 1 | 100.00% | 0 | 2 / 2 |", areas)

    def test_saved_results_and_focused_selection(self):
        changed = set()
        upstream = {}
        for suite, total, expected in [("tables", 732, [347, 367, 439]),
                                       ("related", 1768, [954, 984, 1095])]:
            runs = load_suite(SAVED, suite, PINS)
            upstream.update(runs[0])
            self.assertEqual(len(runs[0]), total)
            if suite == "related":
                self.assertEqual(set(runs[0]), set((DATA / "related.txt").read_text().splitlines()))
            self.assertEqual([sum(r[0] == "PASS" for r in run.values()) for run in runs], expected)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(compare(suite, runs, runs), [])
            changed.update(p for p in runs[0] if not runs[0][p] == runs[1][p] == runs[2][p])
        controls = (DATA / "controls.txt").read_text().splitlines()
        self.assertEqual(len(controls), 82)
        self.assertEqual(len(set(controls)), len(controls))
        self.assertTrue(changed.isdisjoint(controls))
        extra = set(controls) - upstream.keys()
        self.assertEqual(len(extra), 14)
        for run in affected_reference():
            self.assertEqual(set(run), set(affected()))
            self.assertTrue(all(run[p][0] == "PASS" for p in extra))
        self.assertEqual(sum(upstream[p][0] == "PASS" for p in controls if p in upstream), 66)
        self.assertEqual(set(affected()), changed.union(controls))
        self.assertEqual(len(affected()), 325)

    def test_subtest_loss_in_failing_file_with_duplicate_names(self):
        before = ("FAIL", [("a", "FAIL"), ("a", "PASS")])
        after = ("FAIL", [("a", "PASS"), ("a", "FAIL")])
        issues = list(losses("test", before, after))
        self.assertEqual(issues, ["test [a #2] PASS -> FAIL"])

    def test_calc_size_table_arithmetic_passes_at_column_sizing(self):
        path = "css/css-values/calc-size/calc-size-table.html"
        name = "shrink-to-fit parent of a table with width: calc-size(min-content, size)"
        self.assertIn(path, affected())
        upstream, columns, borders = load_suite(SAVED, "related", PINS)
        self.assertIn((name, "PASS"), upstream[path][1])
        self.assertEqual(len(checks(upstream[path])), 6)
        self.assertEqual(checks(upstream[path]).count("PASS"), 2)
        expected = [(label, "PASS") for label, _ in upstream[path][1]]
        for run in (columns, borders):
            self.assertEqual(run[path], ("PASS", expected))
        before = ("FAIL", [(name, "PASS")])
        after = ("FAIL", [(name, "FAIL")])
        self.assertEqual(list(losses(path, before, after)), [f"{path} [{name} #1] PASS -> FAIL"])

    def test_fixed_layout_includes_the_new_calc_size_cases(self):
        path = "css/css-tables/fixed-layout-2.html"
        upstream, columns, borders = load_suite(SAVED, "tables", PINS)
        self.assertEqual(len(checks(upstream[path])), 10)
        for run in (columns, borders):
            self.assertEqual(checks(run[path]), ["PASS"] * 15)

    def test_new_subtests_do_not_hide_losses_or_reordering(self):
        before = ("FAIL", [("a", "FAIL"), ("b", "PASS")])
        added = ("FAIL", [("a", "FAIL"), ("new", "FAIL"), ("b", "PASS")])
        self.assertEqual(list(losses("test", before, added)), ["test [new #1] new FAIL"])
        after = ("FAIL", [("a", "FAIL"), ("new", "PASS"), ("b", "FAIL")])
        self.assertEqual(list(losses("test", before, after)), ["test [b #1] PASS -> FAIL"])
        with self.assertRaises(ValueError):
            list(losses("test", before, ("FAIL", after[1][::-1])))

    def test_missing_coverage_and_timeouts(self):
        with self.assertRaises(ValueError):
            list(losses("test", ("FAIL", [("a", "FAIL")]), ("FAIL", [])))
        with self.assertRaises(ValueError):
            compare("tables", [{"a": ("FAIL", [])}, {}, {}], [])
        self.assertTrue(list(losses("test", ("FAIL", []), ("TIMEOUT", []))))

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
            errors = compare("tables", [fixed] * 3, [fixed] * 3)
        self.assertEqual(len(errors), 2)
