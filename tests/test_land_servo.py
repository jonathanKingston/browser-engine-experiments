from contextlib import ExitStack, redirect_stderr
import gzip
import hashlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from land_servo import check, check_rooting, land, ordered, park
from replay_interop import status_digest
from replay_servo import prepare
from servo_pending import entries
from servo_results import encode, save_pair
from servo_score import PINS, focused_sources
from setup import git

TEXT = "one\n" + "same\n" * 8 + "two\n"


class LandTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.data = self.directory / "servo"
        self.sources = self.directory / "sources"
        for path in (self.data / "patches", self.data / "results/focused", self.sources):
            path.mkdir(parents=True)
        self.pins = {"patches": []}
        self.trees = {}
        for name in ("servo", "stylo"):
            repo = self.sources / name
            repo.mkdir()
            git(repo, "init", "-q")
            (repo / "file").write_text(TEXT)
            (repo / "rustfmt.toml").write_text("")
            git(repo, "add", ".")
            git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "-c", "commit.gpgsign=false", "commit", "-qm", "pin")
            self.pins[name] = git(repo, "rev-parse", "HEAD")
            self.trees[name] = git(repo, "write-tree")
        (self.data / "README.md").write_text("## Patch series\n\n## After\n")
        self.append("start", "stylo", "one", "start")
        # Like a crate that no stage patches yet.
        taffy = self.sources / "taffy"
        git(self.directory, "clone", "-q", str(self.sources / "servo"), str(taffy))
        mocks = ExitStack()
        self.addCleanup(mocks.close)
        for target in ("land_servo.DATA", "replay_servo.DATA", "servo_pending.DATA"):
            mocks.enter_context(patch(target, self.data))
        mocks.enter_context(patch.dict(PINS, self.pins))
        del PINS["taffy"]
        mocks.enter_context(patch("servo_score.REBASES", []))
        mocks.enter_context(patch("land_servo.reference", return_value=({"case": "FAIL"}, {})))
        mocks.enter_context(patch("land_servo.render", return_value="table\n"))

    def append(self, name, repo, old, new, measured=True, numbered=False):
        """Add a stage to the series, as a branch does while it is being measured."""
        source = self.sources / repo
        path = source / "file"
        path.write_text(path.read_text().replace(old, new))
        prefix = f"{len(self.pins['patches']) + 1:04d}-" if numbered else ""
        suffix = "" if repo == "servo" else f"-{repo}"
        file = f"patches/{prefix}{name}{suffix}.patch"
        (self.data / file).write_text(git(source, "diff", "--") + "\n")
        git(source, "add", "file")
        self.trees = {**self.trees, repo: git(source, "write-tree")}
        stages = self.pins["patches"]
        stage = {"name": name, "trees": self.trees, "files": {repo: file}}
        if measured:
            self.measure(stage, stages[-1]["name"] if stages else "base")
        stages.append(stage)
        readme = self.data / "README.md"
        note = f"{len(stages)}. **{name.title()}.** Changes {repo}.\n"
        readme.write_text(readme.read_text().replace("\n## After", note + "\n## After"))

    def add_taffy(self, name, old):
        PINS["taffy"] = self.pins["taffy"] = git(self.sources / "taffy", "rev-parse", "HEAD")
        self.append(name, "taffy", old, name)

    def measure(self, stage, base):
        reports = []
        for number, name in enumerate((base, stage["name"])):
            info = dict(product="servo", browser_version=name, revision=PINS["wpt"],
                        processor="aarch64", os="mac", os_version="27", debug=False)
            path = self.directory / f"{number}.json"
            path.write_text(json.dumps({"run_info": info, "results": [{"test": "/case", "status": "PASS"}]}))
            reports.append(path)
        raw = encode(save_pair(*reports, [base, stage["name"]]))
        path = self.data / "results/focused" / (stage["name"] + ".json.gz")
        path.write_bytes(gzip.compress(raw))
        stage["focused_sha256"] = hashlib.sha256(raw).hexdigest()

    def files(self):
        return {str(path.relative_to(self.data)): path.read_bytes()
                for path in self.data.rglob("*") if path.is_file()}

    def restart(self):
        """Return the sources to the end of the series, like a branch cut from main."""
        self.trees = self.pins["patches"][-1]["trees"]
        for repo, tree in self.trees.items():
            git(self.sources / repo, "read-tree", "-u", "--reset", tree)

    def out(self, name="out"):
        path = self.directory / name
        path.mkdir(exist_ok=True)
        return path

    def test_landing_on_the_measured_base_undoes_parking(self):
        self.append("first", "servo", "one", "first")
        self.append("second", "stylo", "two", "second")
        (self.data / "pins.json").write_text(json.dumps(PINS, indent=2) + "\n")
        (self.data / "results/focused.md").write_text("table\n")
        before = self.files()
        self.assertEqual(park("first"), ["first", "second"])
        self.assertEqual([stage["name"] for stage in self.pins["patches"]], ["start"])
        self.assertNotIn("**First", (self.data / "README.md").read_text())
        self.assertFalse(list((self.data / "patches").glob("first*")))
        # Follow the recorded order, whatever order the names are given in.
        self.assertEqual(land(self.out(), ["second", "first"], self.sources), ["first", "second"])
        self.assertEqual(self.files(), before)

    def test_independent_entries_keep_the_base_they_were_measured_on(self):
        self.append("left", "servo", "one", "left")
        measured = self.trees
        park("left")
        self.restart()
        self.append("right", "servo", "two", "right")
        park("right")
        out = self.out()
        land(out, ["right"], self.sources)
        self.assertNotIn("recorded_sources", self.pins["patches"][-1])
        warnings = io.StringIO()
        with redirect_stderr(warnings):
            land(out, ["left"], self.sources)
        self.assertIn("saved comparison start -> left", warnings.getvalue())
        self.assertIn("current replay right -> left", warnings.getvalue())
        stage = self.pins["patches"][-1]
        self.assertEqual((out / "servo/file").read_text(), "left\n" + "same\n" * 8 + "right\n")
        self.assertEqual(stage["recorded_sources"], {
            "sha256": stage["focused_sha256"], "stages": ["start", "left"],
            "before": self.pins["patches"][0]["trees"], "after": measured,
        })
        for previous in ("start", "right"):
            self.assertEqual(focused_sources(previous, "left"), (self.pins["patches"][0]["trees"], measured))
        with self.assertRaisesRegex(ValueError, "source record"):
            focused_sources("unrelated", "left")
        self.assertIn("2. **Right.** Changes servo.\n3. **Left.** Changes servo.\n\n## After",
                      (self.data / "README.md").read_text())
        with self.assertRaisesRegex(ValueError, "already landed"):
            park("left")

    def test_entry_keeps_its_comparison_when_its_base_is_dropped(self):
        self.append("first", "servo", "one", "first")
        self.append("second", "servo", "two", "second")
        park("first")
        self.restart()
        first, second = (self.data / "pending" / name for name in ("first", "second"))
        shutil.rmtree(first)
        path = second / "stage.json"
        entry = json.loads(path.read_bytes())
        patch = second / "servo.patch"
        patch.write_text(patch.read_text().replace(" first\n", " one\n"))
        entry["after"] = "start"
        path.write_text(json.dumps(entry))
        with self.assertRaisesRegex(ValueError, "stage order"):
            land(self.out(), ["second"], self.sources)
        record = {"sha256": entry["focused_sha256"], "stages": ["first", "second"],
                  "before": entry["before"], "after": entry["trees"]}
        path.write_text(json.dumps({**entry, "recorded_sources": record}))
        self.assertEqual(list(entries({"case": "FAIL"})), [("second", set(), set(), True)])
        with redirect_stderr(io.StringIO()):
            land(self.out(), ["second"], self.sources)
        self.assertEqual(self.pins["patches"][-1]["recorded_sources"], record)

    def test_legacy_entry_can_land_when_the_base_name_matches_but_trees_differ(self):
        self.append("first", "servo", "one", "first")
        digest = self.pins["patches"][-1]["focused_sha256"]
        park("first")
        path = self.data / "pending/first/stage.json"
        record = json.loads(path.read_bytes())
        del record["focused_sha256"]
        record["before"]["stylo"] = record["trees"]["stylo"] = "a" * 40
        path.write_text(json.dumps(record))
        self.assertEqual(list(entries({"case": "FAIL"})), [("first", set(), set(), True)])
        warnings = io.StringIO()
        with redirect_stderr(warnings):
            check(self.out(), ["first"], self.sources)
            self.assertEqual(json.loads(path.read_bytes()), record)
            land(self.out(), ["first"], self.sources)
        self.assertIn("before stylo: saved " + "a" * 40, warnings.getvalue())
        stage = self.pins["patches"][-1]
        self.assertEqual(stage["focused_sha256"], digest)
        self.assertEqual(stage["recorded_sources"]["after"], record["trees"])
        self.assertNotEqual(stage["trees"], record["trees"])

    def test_modified_patch_and_replaced_evidence_are_rejected(self):
        self.append("first", "servo", "one", "first")
        digest = self.pins["patches"][-1]["focused_sha256"]
        park("first")
        directory = self.data / "pending/first"
        self.assertEqual(json.loads((directory / "stage.json").read_text())["focused_sha256"], digest)
        patch_file = directory / "servo.patch"
        original = patch_file.read_text()
        patch_file.write_text(original.replace("+first", "+edited"))
        for command in (check, land):
            with self.assertRaisesRegex(ValueError, "Remeasure first"):
                command(self.out(), ["first"], self.sources)
        patch_file.write_text(original)
        saved = directory / "focused.json.gz"
        saved.write_bytes(gzip.compress(gzip.decompress(saved.read_bytes()) + b" "))
        with self.assertRaisesRegex(ValueError, "hash"):
            land(self.out(), ["first"], self.sources)

    def test_batch_checks_its_intermediate_trees_and_uses_the_original_base(self):
        self.append("middle", "servo", "one", "middle", measured=False)
        self.append("end", "stylo", "two", "end")
        for item in self.pins["patches"][-2:]:
            item["batch"] = "end"
        self.measure(self.pins["patches"][-1], "start")
        park("middle")
        self.assertEqual(check(self.out(), ["middle"], self.sources), ["middle", "end"])
        self.assertEqual(list(entries({"case": "FAIL"})), [("end", set(), set(), True)])
        metadata = self.data / "pending/middle/stage.json"
        previous = metadata.read_text()
        row = json.loads(previous)
        row["trees"]["servo"] = "a" * 40
        metadata.write_text(json.dumps(row))
        with self.assertRaisesRegex(ValueError, "predecessor"):
            list(entries({"case": "FAIL"}))
        with self.assertRaisesRegex(ValueError, "Remeasure end"):
            land(self.out(), ["end", "middle"], self.sources)
        metadata.write_text(previous)
        endpoint = self.data / "pending/end/stage.json"
        valid = endpoint.read_text()
        row = json.loads(valid)
        row["before"]["servo"] = "b" * 40
        endpoint.write_text(json.dumps(row))
        with self.assertRaisesRegex(ValueError, "predecessor"):
            land(self.out(), ["end", "middle"], self.sources)
        endpoint.write_text(valid)
        self.assertEqual(land(self.out(), ["end", "middle"], self.sources), ["middle", "end"])

    def test_destinations_cannot_collide_or_overwrite_existing_files(self):
        self.append("alpha", "stylo", "two", "first", numbered=True)
        self.append("alpha-stylo", "servo", "one", "second", numbered=True)
        park("alpha")
        before = self.files()
        for command in (check, land):
            with self.assertRaisesRegex(ValueError, "used twice"):
                command(self.out(), ["alpha", "alpha-stylo"], self.sources)
            self.assertEqual(self.files(), before)
        (self.data / "patches/alpha-stylo.patch").write_text("keep")
        before = self.files()
        with self.assertRaisesRegex(ValueError, "Destination already exists"):
            land(self.out(), ["alpha"], self.sources)
        self.assertEqual(self.files(), before)

    def test_only_an_incoming_comparison_reserves_its_destination(self):
        self.append("draft", "servo", "one", "draft", measured=False)
        self.append("later", "stylo", "two", "later")
        park("draft")
        # Old reports outside the pending directory do not measure this draft.
        saved = self.data / "results/focused/draft.json.gz"
        saved.write_bytes(b"keep")
        before = self.files()
        self.assertEqual(check(self.out(), ["later"], self.sources), ["draft", "later"])
        with self.assertRaisesRegex(ValueError, "draft has no saved comparison"):
            land(self.out(), ["draft"], self.sources)
        self.assertEqual(self.files(), before)
        saved.with_name("later.json.gz").write_bytes(b"keep this too")
        before = self.files()
        for command in (check, land):
            with self.assertRaisesRegex(ValueError, "Destination already exists.*later.json.gz"):
                command(self.out(), ["draft", "later"], self.sources)
            self.assertEqual(self.files(), before)

    def test_render_failure_restores_parked_and_landed_files(self):
        self.append("first", "servo", "one", "first")
        before = self.files()
        original = self.pins["patches"].copy()
        with patch("land_servo.render", side_effect=ValueError("bad table")):
            with self.assertRaisesRegex(ValueError, "bad table"):
                park("first")
        self.assertEqual(self.files(), before)
        self.assertEqual(self.pins["patches"], original)
        park("first")
        before = self.files()
        original = self.pins["patches"].copy()
        with patch("land_servo.render", side_effect=ValueError("bad table")):
            with self.assertRaisesRegex(ValueError, "bad table"):
                land(self.out(), ["first"], self.sources)
        self.assertEqual(self.files(), before)
        self.assertEqual(self.pins["patches"], original)

    def test_missing_later_file_does_not_consume_the_first_entry(self):
        self.append("first", "servo", "one", "first")
        self.append("second", "stylo", "two", "second")
        (self.data / "patches/second-stylo.patch").unlink()
        before = self.files()
        with self.assertRaises(FileNotFoundError):
            park("first")
        self.assertEqual(self.files(), before)
        self.assertFalse((self.data / "pending").exists())

    def test_final_replay_failure_restores_inputs_and_verified_checkout(self):
        self.append("first", "servo", "one", "first")
        self.append("second", "stylo", "two", "second")
        park("first")
        before = self.files()
        out = self.out()

        def fail_after_apply(*args):
            if prepare(*args) == "second":
                raise ValueError("injected replay failure")

        with patch("land_servo.prepare", side_effect=fail_after_apply):
            with self.assertRaisesRegex(ValueError, "injected replay failure"):
                land(out, ["first", "second"], self.sources)
        self.assertEqual(self.files(), before)
        self.assertEqual(prepare(out, self.sources), "start")
        self.assertEqual(land(out, ["first", "second"], self.sources), ["first", "second"])

    def test_check_reports_missing_repeated_assertion_and_new_timeout(self):
        self.append("first", "servo", "one", "first")
        stage = self.pins["patches"][-1]
        saved = self.data / "results/focused/first.json.gz"
        data = json.loads(gzip.decompress(saved.read_bytes()))
        data["before"] = {"case": ["OK", [["dup", "PASS"], ["dup", "PASS"], ["other", "FAIL"]]]}
        data["changed"] = {"case": ["OK", [["dup", "PASS"], ["other", "TIMEOUT"]]]}
        data["after_sha256"] = status_digest(data["changed"])
        raw = encode(data)
        stage["focused_sha256"] = hashlib.sha256(raw).hexdigest()
        saved.write_bytes(gzip.compress(raw))
        park("first")
        messages = io.StringIO()
        with redirect_stderr(messages):
            self.assertEqual(check(self.out(), ["first"], self.sources), ["first"])
        self.assertIn('["case", "dup", 2, "PASS", ""]', messages.getvalue())
        self.assertIn('["case", "other", 1, "FAIL", "TIMEOUT"]', messages.getvalue())

    def test_conflict_changes_nothing(self):
        self.append("left", "servo", "one", "left")
        park("left")
        self.restart()
        self.append("other", "servo", "one", "other")
        park("other")
        out = self.out()
        land(out, ["left"], self.sources)
        before = self.files()
        with self.assertRaisesRegex(ValueError, "other does not apply to servo"):
            land(out, ["other"], self.sources)
        self.assertEqual(self.files(), before)
        self.assertEqual(git(out / "servo", "write-tree"), self.pins["patches"][-1]["trees"]["servo"])

    def test_unmeasured_entry_can_wait_but_not_land(self):
        self.append("draft", "servo", "one", "draft", measured=False)
        self.append("later", "servo", "two", "later")
        park("draft")
        before = self.files()
        # The dependency comes along although only the later entry is named.
        self.assertEqual(check(self.out(), ["later"], self.sources), ["draft", "later"])
        with self.assertRaisesRegex(ValueError, "draft has no saved comparison"):
            land(self.out(), ["draft"], self.sources)
        with self.assertRaisesRegex(ValueError, "built on draft, which has not landed"):
            land(self.out(), ["later"], self.sources)
        self.assertEqual(self.files(), before)

    def test_rooting_is_checked_with_entries_but_not_landed(self):
        self.append("draft", "servo", "one", "draft", measured=False)
        self.append("later", "servo", "two", "later")
        park("draft")
        before = self.files()
        linted = []

        def lint(root, trees, jobs):
            text = (root / "servo/file").read_text()
            linted.append(("draft" in text, "later" in text, git(root / "servo", "write-tree") == trees["servo"]))

        with patch("land_servo.lint", lint):
            self.assertEqual(check_rooting(self.out(), ["later"], 1, self.sources), ["draft", "later"])
            # Without a name, a used directory goes back to the end of the series.
            self.assertEqual(check_rooting(self.out(), [], 1, self.sources), [])
        self.assertEqual(linted, [(True, True, True), (False, False, True)])
        self.assertEqual((self.out() / "servo/file").read_text(), TEXT)
        self.assertEqual(self.files(), before)

    def test_claimed_urls_are_checked_and_dropped_on_landing(self):
        self.append("draft", "servo", "one", "draft")
        park("draft")
        urls = self.data / "pending/draft/urls.txt"
        urls.write_text("+/unknown\n")
        with self.assertRaisesRegex(ValueError, "draft/urls.txt:1 names a URL outside"):
            check(self.out(), ["draft"], self.sources)
        urls.write_text("+/case\n")
        check(self.out(), ["draft"], self.sources)
        land(self.out(), ["draft"], self.sources)
        self.assertFalse(urls.parent.exists())

    def test_added_source_is_pinned_when_it_lands(self):
        self.add_taffy("crate", "one")
        self.append("later", "servo", "two", "later")
        (self.data / "pins.json").write_text(json.dumps(PINS, indent=2) + "\n")
        (self.data / "results/focused.md").write_text("table\n")
        before = self.files()
        revision = PINS["taffy"]
        park("crate")
        self.assertNotIn("taffy", PINS)
        entry = json.loads((self.data / "pending/crate/stage.json").read_text())
        self.assertEqual(entry["sources"], {"taffy": revision})
        self.assertEqual(check(self.out("check"), ["later"], self.sources), ["crate", "later"])
        self.assertNotIn("taffy", PINS)
        land(self.out(), ["crate", "later"], self.sources)
        self.assertEqual(self.files(), before)
        self.assertEqual((self.out() / "taffy/file").read_text(), "crate\n" + "same\n" * 8 + "two\n")

    def test_failure_partway_through_a_new_source_restores_both_pins_and_trees(self):
        self.append("first", "servo", "one", "first")
        self.add_taffy("crate", "one")
        self.append("later", "stylo", "two", "later")
        original = self.files()
        revision = PINS["taffy"]
        with patch("land_servo.render", side_effect=ValueError("bad table")):
            with self.assertRaisesRegex(ValueError, "bad table"):
                park("first")
        self.assertEqual(self.files(), original)
        self.assertEqual(PINS["taffy"], revision)
        names = park("first")
        before = self.files()
        out = self.out()

        def stop_after_crate(*args):
            if "taffy" in PINS:
                self.assertEqual(prepare(*args, through="crate"), "crate")
                raise ValueError("stopped partway")
            return prepare(*args)

        with patch("land_servo.prepare", side_effect=stop_after_crate):
            with self.assertRaisesRegex(ValueError, "stopped partway"):
                land(out, names, self.sources)
        self.assertEqual(self.files(), before)
        self.assertNotIn("taffy", PINS)
        self.assertEqual(prepare(out, self.sources), "start")
        self.assertEqual(git(out / "taffy", "write-tree"), git(out / "taffy", "rev-parse", "HEAD^{tree}"))
        self.assertEqual((out / "taffy/file").read_text(), TEXT)
        self.assertEqual(land(out, names, self.sources), names)
        self.assertEqual(PINS["taffy"], revision)

    def test_source_gained_since_measuring_needs_the_same_revision(self):
        self.add_taffy("left", "one")
        park("left")
        self.restart()
        git(self.sources / "taffy", "reset", "-q", "--hard")
        self.add_taffy("right", "two")
        park("right")
        out = self.out()
        land(out, ["right"], self.sources)
        path = self.data / "pending/left/stage.json"
        entry = json.loads(path.read_text())
        path.write_text(json.dumps({**entry, "sources": {"taffy": "0" * 40}}))
        with self.assertRaisesRegex(ValueError, "left pins taffy at 0{40}, not"):
            check(out, ["left"], self.sources)
        path.write_text(json.dumps(entry))
        land(out, ["left"], self.sources)
        self.assertEqual((out / "taffy/file").read_text(), "left\n" + "same\n" * 8 + "right\n")
        # The measured build used the crate before any patch.
        self.assertNotIn("taffy", self.pins["patches"][-1]["recorded_sources"]["before"])
        path.parent.mkdir()
        saved = self.data / "results/focused/left.json.gz"
        path.with_name("focused.json.gz").write_bytes(saved.read_bytes())
        for name in ("sources", "trees"):
            path.write_text(json.dumps({**entry, name: entry["before"] if name == "trees" else {}}))
            with self.assertRaisesRegex(ValueError, "left must patch each source it adds"):
                check(out, ["left"], self.sources)

    def test_unexpected_files_and_notes_are_reported(self):
        self.append("draft", "servo", "one", "draft")
        park("draft")
        entry = self.data / "pending/draft"
        (entry / "taffy.patch").write_text("")
        with self.assertRaisesRegex(ValueError, "Unexpected files in draft: taffy.patch"):
            check(self.out(), ["draft"], self.sources)
        (entry / "taffy.patch").unlink()
        (entry / "note.md").write_text("No title\n")
        with self.assertRaisesRegex(ValueError, "note on one line"):
            check(self.out(), ["draft"], self.sources)

    def test_batches_stay_together(self):
        entries = [{"name": name, "after": after} for name, after in (
            ("c", "b"), ("other", "main"), ("a", "main"), ("b", "a"))]
        self.assertEqual([entry["name"] for entry in ordered(entries, ["main"])], ["other", "a", "b", "c"])
        with self.assertRaisesRegex(ValueError, "already in the series"):
            ordered(entries, ["main", "a"])

    def test_lands_after_orders_entries_measured_apart(self):
        entries = [{"name": "a", "after": "main", "lands_after": "c"},
                   {"name": "b", "after": "main"}, {"name": "c", "after": "b"}]
        self.assertEqual([entry["name"] for entry in ordered(entries, ["main"])], ["b", "c", "a"])
        with self.assertRaisesRegex(ValueError, "a was built on c, which has not landed"):
            ordered(entries[:2], ["main"])
        entries = [{"name": "a", "after": "b", "lands_after": "main"}, {"name": "b", "after": "main"}]
        self.assertEqual([entry["name"] for entry in ordered(entries, ["main"])], ["b", "a"])

    def test_check_includes_the_entry_to_land_after(self):
        self.append("first", "servo", "two", "first")
        self.append("second", "servo", "first", "second", measured=False)
        park("first")
        path = self.data / "pending/second/stage.json"
        entry = json.loads(path.read_text())
        path.write_text(json.dumps({**entry, "after": "start", "lands_after": "first"}))
        self.assertEqual(check(self.out(), ["second"], self.sources), ["first", "second"])
    def test_an_entry_built_inside_a_batch_waits_for_its_end(self):
        entries = [{"name": "other", "after": "a"}, {"name": "a", "after": "main", "batch": "b"},
                   {"name": "b", "after": "a"}]
        self.assertEqual([entry["name"] for entry in ordered(entries, ["main"])], ["a", "b", "other"])


if __name__ == "__main__":
    unittest.main()
