import hashlib
import json
import lzma
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from parity import changes
from servo_full import compare, record, since
from servo_results import encode
from servo_score import PINS, full_scores, local_runs, run_name


class FullRunTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        inventory = "".join(f"/{i}\n" for i in range(6))
        pins = patch.dict(PINS, inventory_sha256=hashlib.sha256(inventory.encode()).hexdigest())
        pins.start()
        self.addCleanup(pins.stop)

    def reports(self, name, count=2, os="mac", **extra):
        paths = []
        for i in range(6):
            path = self.folder / f"{name}-{i}.json"
            info = dict(product="servo", browser_version=name, revision=PINS["wpt"],
                        processor="aarch64", os=os, os_version="27", debug=False, **extra)
            sub = {"name": "repeated", "status": "PASS"}
            row = {"test": f"/{i}", "status": "OK", "subtests": [sub] * (count if i == 1 else 2)}
            path.write_text(json.dumps({"run_info": info, "results": [row]}))
            paths.append(path)
        return paths

    def test_new_measurements_use_the_replayed_sources(self):
        from servo_score import full_sources
        record("base", self.reports("base"), self.folder)
        record("gridaxes", self.reports("gridaxes"), self.folder)
        data = json.loads(lzma.decompress((self.folder / "gridaxes.json.xz").read_bytes()))
        self.assertEqual(data["sources"], full_sources()["gridaxes"])
        self.assertEqual(len(list(local_runs(self.folder))), 2)

    def test_changed_rows_keep_repeated_checks(self):
        record("base", self.reports("base"), self.folder)
        record("selectors", self.reports("selectors", count=1), self.folder)
        base, current = list(local_runs(self.folder))
        self.assertEqual(list(changes(base[2], current[2])), [("1", "repeated", 2, "PASS", "")])
        path = self.folder / "selectors.json.xz"
        data = json.loads(lzma.decompress(path.read_bytes()))
        self.assertEqual(list(data["rows"]), ["1"])
        data["parent"] = None
        raw = encode(data)
        path.write_bytes(lzma.compress(raw))
        with self.assertRaisesRegex(ValueError, "hash"):
            list(local_runs(self.folder))
        index = self.folder / "runs.json"
        records = json.loads(index.read_text())
        records[-1]["sha256"] = hashlib.sha256(raw).hexdigest()
        index.write_text(json.dumps(records))
        with self.assertRaisesRegex(ValueError, "parent"):
            list(local_runs(self.folder))

    def test_the_webrtc_backend_can_change_between_runs(self):
        record("base", self.reports("base"), self.folder)
        record("selectors", self.reports("selectors", webrtc="libwebrtc"), self.folder)
        platforms = [platform for _, platform, _ in local_runs(self.folder)]
        self.assertEqual([p.get("webrtc") for p in platforms], [None, "libwebrtc"])
        shards = self.reports("gridaxes", webrtc="libwebrtc")
        report = json.loads(shards[0].read_text())
        del report["run_info"]["webrtc"]
        shards[0].write_text(json.dumps(report))
        with self.assertRaisesRegex(ValueError, "platforms"):
            record("gridaxes", shards, self.folder)

    def test_a_stage_can_run_again_with_another_setup(self):
        record("base", self.reports("base"), self.folder)
        record("selectors", self.reports("selectors"), self.folder)
        with self.assertRaisesRegex(ValueError, "order"):
            record("selectors", self.reports("selectors", count=1), self.folder)
        record("selectors", self.reports("selectors", webrtc="libwebrtc"), self.folder)
        both = dict(webrtc="libwebrtc", media="gstreamer")
        record("selectors", self.reports("selectors", count=1, **both), self.folder)
        with self.assertRaisesRegex(ValueError, "order"):
            record("selectors", self.reports("selectors", **both), self.folder)
        both["multiprocess"] = True
        record("selectors", self.reports("selectors", **both), self.folder)
        record("gridaxes", self.reports("gridaxes", **both), self.folder)
        runs = list(local_runs(self.folder))
        self.assertEqual([run_name(entry) for entry, _, _ in runs],
                         ["base", "selectors", "selectors-libwebrtc", "selectors-gstreamer", "selectors-multiprocess",
                          "gridaxes"])
        self.assertEqual([len(rows["1"][1]) for _, _, rows in runs], [2, 2, 2, 1, 2, 2])

    def test_the_default_process_mode_is_the_one_that_scores(self):
        default = patch("servo_score.MULTIPROCESS_STAGE", "selectors")
        default.start()
        self.addCleanup(default.stop)
        record("base", self.reports("base"), self.folder)
        full_scores({}, self.folder)
        record("selectors", self.reports("selectors"), self.folder)
        with self.assertRaisesRegex(ValueError, "Repeat selectors with --multiprocess"):
            full_scores({}, self.folder)
        with self.assertRaisesRegex(ValueError, "Repeat selectors with --multiprocess"):
            record("gridaxes", self.reports("gridaxes", multiprocess=True), self.folder)
        record("selectors", self.reports("selectors", multiprocess=True), self.folder)
        self.assertIn("selectors-multiprocess", full_scores({}, self.folder)[-1][0])
        with self.assertRaisesRegex(ValueError, "Run gridaxes with --multiprocess"):
            record("gridaxes", self.reports("gridaxes"), self.folder)
        record("gridaxes", self.reports("gridaxes", multiprocess=True), self.folder)
        self.assertEqual(len(full_scores({}, self.folder)), 5)

    def test_an_archive_must_name_the_pinned_sources(self):
        record("base", self.reports("base"), self.folder)
        record("selectors", self.reports("selectors", count=1), self.folder)
        path = self.folder / "selectors.json.xz"
        data = json.loads(lzma.decompress(path.read_bytes()))
        # Another tree with a matching digest: only the comparison with the pins can tell.
        data["sources"] = {**data["sources"], "servo": "1" * 40}
        raw = encode(data)
        path.write_bytes(lzma.compress(raw))
        index = self.folder / "runs.json"
        records = json.loads(index.read_text())
        records[-1]["sha256"] = hashlib.sha256(raw).hexdigest()
        index.write_text(json.dumps(records))
        with self.assertRaisesRegex(ValueError, "sources"):
            list(local_runs(self.folder))

    def test_reject_wrong_shards_or_stage(self):
        parts = self.reports("base")
        with self.assertRaisesRegex(ValueError, "base"):
            record("selectors", parts, self.folder)
        with self.assertRaisesRegex(ValueError, "six"):
            record("base", parts[:-1], self.folder)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            record("base", parts[:-1] + [parts[0]], self.folder)
        parts[-1].write_text(parts[-1].read_text().replace("/5", "/6"))
        with self.assertRaisesRegex(ValueError, "inventory"):
            record("base", parts, self.folder)
        record("base", self.reports("base"), self.folder)
        with self.assertRaisesRegex(ValueError, "platforms"):
            record("selectors", self.reports("selectors", os="linux"), self.folder)
        with self.assertRaisesRegex(ValueError, "order"):
            record("base", parts, self.folder)

    def write(self, name, stage, pages, **extra):
        """Write a report from each page's status and its assertions' statuses."""
        info = dict(product="servo", browser_version=stage, revision=PINS["wpt"], processor="x86_64",
                    os="linux", os_version="24.04", debug=False, **extra)
        rows = [{"test": f"/{page}", "status": status, "subtests": [{"name": "check", "status": sub} for sub in subs]}
                for page, (status, *subs) in pages.items()]
        path = self.folder / f"{name}.json"
        path.write_text(json.dumps({"run_info": info, "results": rows}))
        return path

    def test_compare_marks_the_losses_that_repeat(self):
        passing = {page: ("OK", "PASS") for page in range(6)}
        after = {**passing, 1: ("OK", "FAIL"), 2: ("CRASH",), 3: ("OK", "FAIL"), 4: ("OK", "PASS", "PASS")}
        for shard in range(1, 7):
            page = shard - 1
            self.write(f"selectors-{shard}", "selectors", {page: passing[page]})
            self.write(f"gridaxes-{shard}", "gridaxes", {page: after[page]})
        for page in (1, 2, 3):
            self.write(f"selectors-{page + 1}-again", "selectors", {page: passing[page]})
            # The third loss does not happen again.
            again = passing if page == 3 else after
            self.write(f"gridaxes-{page + 1}-again", "gridaxes", {page: again[page]})
        before, _, found = compare(["selectors", "gridaxes"], self.folder)
        self.assertEqual(len(before), 6)
        self.assertEqual({(test, occurrence): row for test, _, occurrence, *row in found}, {
            ("1", 0): ["PASS", "OK", True], ("1", 1): ["PASS", "FAIL", True],
            ("2", 0): ["PASS", "CRASH", True], ("2", 1): ["PASS", "", True],
            ("3", 0): ["PASS", "OK", False], ("3", 1): ["PASS", "FAIL", False],
        })
        (self.folder / "gridaxes-4-again.json").unlink()
        (self.folder / "selectors-4-again.json").unlink()
        with self.assertRaisesRegex(ValueError, "repeats"):
            compare(["selectors", "gridaxes"], self.folder)
        (self.folder / "gridaxes-6.json").unlink()
        (self.folder / "selectors-6.json").unlink()
        with self.assertRaisesRegex(ValueError, "inventory"):
            compare(["selectors", "gridaxes"], self.folder)

    def test_lost_prints_the_pages_to_repeat(self):
        before = self.write("before", "selectors", {"a": ("OK", "PASS"), "b": ("OK", "FAIL"), "c": ("OK", "FAIL")})
        after = self.write("after", "gridaxes", {"a": ("OK", "PASS"), "b": ("TIMEOUT", "FAIL"), "c": ("OK", "PASS")})
        script = Path(__file__).parents[1] / "scripts/servo_full.py"

        def lost(*reports):
            command = [sys.executable, script, "--lost", "selectors", "gridaxes", *reports]
            return subprocess.check_output(command, text=True)

        self.assertEqual(lost(before, after), "/b\n")
        same = self.write("same", "gridaxes", {"a": ("OK", "PASS"), "b": ("OK", "FAIL"), "c": ("OK", "FAIL")})
        self.assertEqual(lost(before, same), "")

    def test_require_the_requested_mode_even_if_both_builds_agree(self):
        stages = ["base", "multiprocessdefault"]
        single = dict(process_mode="single-process", process_flag=None)
        for stage, flag in zip(stages, (None, "--single-process")):
            setup = dict(single, process_flag=flag)
            for page in range(6):
                status = "FAIL" if page == 1 and stage != "base" else "PASS"
                self.write(f"{stage}-{page + 1}", stage, {page: ("OK", status)}, **setup)
            self.write(stage + "-2-again", stage, {1: ("OK", "PASS")}, isolated=True, **setup)
        compare(stages, self.folder, "single-process")
        for path in self.folder.glob("*-[1-6].json"):
            report = json.loads(path.read_text())
            report["run_info"].update(isolated=False, multiprocess=False)
            path.write_text(json.dumps(report))
        compare(stages, self.folder, "single-process")
        with self.assertRaisesRegex(ValueError, "process-per-site"):
            compare(stages, self.folder, "process-per-site")
        self.write("base-2-again", "base", {1: ("OK", "PASS")}, **single)
        with self.assertRaisesRegex(ValueError, "fresh browser"):
            compare(stages, self.folder, "single-process")
        for wrong in ({}, dict(single, multiprocess=True), dict(single, process_flag="--multiprocess")):
            self.write("base-2-again", "base", {1: ("OK", "PASS")}, **wrong)
            with self.assertRaisesRegex(ValueError, "single-process"):
                compare(stages, self.folder, "single-process")

    def test_lost_rejects_a_silent_single_process_fallback(self):
        script = Path(__file__).parents[1] / "scripts/servo_full.py"
        reports = [self.write(stage, stage, {"a": ("OK", "PASS")}) for stage in ("base", "selectors")]
        done = subprocess.run([sys.executable, script, "--process-mode", "process-per-site",
                               "--lost", "base", "selectors", *reports], text=True, capture_output=True)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("Expected process-per-site", done.stderr)

    def test_workflow_uses_one_mode_for_both_passes_and_comparisons(self):
        workflow = (Path(__file__).parents[1] / ".github/workflows/servo-full.yml").read_text()
        commands = workflow.replace("\\\n", " ").splitlines()
        for option in ("--check-process-mode", "--shard", "--urls", "--lost", "--compare"):
            command, = [line for line in commands if f" {option}" in line]
            self.assertIn('--process-mode "$PROCESS_MODE"', command)
            if option == "--urls":
                self.assertIn("--isolate", command)

    def test_since_skips_stages_that_the_series_dropped(self):
        def pins(*names):
            return {"patches": [{"name": name} for name in names]}

        new = pins("one", "two", "three")
        self.assertEqual(since(pins("one", "two"), new), ("two", "three"))
        self.assertEqual(since(pins("one", "dropped"), new), ("one", "three"))
        self.assertEqual(since(pins("dropped"), new), ("base", "three"))
        self.assertEqual(since(new, new), ("three", "three"))


class ServoRebaseTests(unittest.TestCase):
    def test_formatting_only_maps_the_named_archive_and_tree(self):
        from servo_score import PREVIOUS, first_rebase_pins, full_sources, recorded_sources, source_pins
        comparison = PREVIOUS["comparison"]
        current = {**full_sources(), comparison: source_pins(first_rebase_pins())[comparison]}
        for name, entry in PREVIOUS["formatted_sources"].items():
            with self.subTest(name=name):
                digest = entry["sha256"]
                pins = current[name].copy()
                pins.update({repo: trees["formatted"] for repo, trees in entry["trees"].items()})
                original = recorded_sources(name, pins, digest)
                self.assertEqual(recorded_sources(name, current[name], digest), original)
                self.assertEqual(recorded_sources(name, original, digest), original)
                self.assertEqual(recorded_sources(name, pins, "another report"), pins)
                self.assertEqual(recorded_sources("base", pins, digest), pins)
                self.assertEqual(original.keys(), pins.keys())
                for repo, tree in pins.items():
                    if repo not in entry["trees"]:
                        self.assertEqual(original[repo], tree)
                        continue
                    self.assertEqual(original[repo], entry["trees"][repo]["recorded"])
                    self.assertNotEqual(original[repo], tree)
                    with self.assertRaisesRegex(ValueError, "formatted"):
                        recorded_sources(name, {**pins, repo: "unrelated"}, digest)

    def test_measured_trees_stand_beside_the_pinned_ones(self):
        from servo_score import DATA, PREVIOUS, full_sources
        readme = (DATA / "README.md").read_text()
        sources = full_sources()
        measured = {name: entry["measured"] for name, entry in PREVIOUS["formatted_sources"].items() if "measured" in entry}
        # The runs whose README section names a tree that the result file does not.
        self.assertEqual(set(measured), {"canvasmath", "svgsubpixels"})
        for name, trees in measured.items():
            for repo, tree in trees.items():
                with self.subTest(name=name, repo=repo):
                    self.assertRegex(tree, "^[0-9a-f]{40}$")
                    self.assertIn(f"`{tree}`", readme)
                    self.assertNotEqual(tree, sources[name][repo])

    def test_replay_pins_are_distinct_and_full_history_keeps_its_sources(self):
        from servo_score import PREVIOUS, first_rebase_pins, full_sources, previous_pins, source_pins
        historical = previous_pins()
        stage = PREVIOUS["comparison"]
        old = source_pins(historical)
        new = source_pins(first_rebase_pins())
        self.assertNotEqual(old[stage]["servo"], new[stage]["servo"])
        self.assertEqual(old[stage]["stylo"], new[stage]["stylo"])
        self.assertEqual(old[stage]["taffy"], new[stage]["taffy"])
        for name in PREVIOUS["full_runs"]:
            self.assertEqual(full_sources()[name], old[name])
        self.assertEqual(full_sources()[PREVIOUS["through"]], new[PREVIOUS["through"]])

    def test_rebase_preserves_each_selection_and_separates_changes(self):
        from servo_score import rebase_runs
        runs = dict(rebase_runs())
        for name, (base, patched, upstream, rebased) in runs.items():
            with self.subTest(name=name):
                self.assertEqual(base.keys(), patched.keys())
                self.assertEqual(base.keys(), upstream.keys())
                self.assertEqual(base.keys(), rebased.keys())
                self.assertEqual(list(changes(base, patched)), list(changes(upstream, rebased)))
                self.assertEqual(list(changes(base, upstream)), list(changes(patched, rebased)))
        self.assertTrue(list(changes(*runs["pincontrol"][:2])))
        self.assertTrue(list(changes(*runs["rtcconfig"][::2])))
