import gzip
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from land_servo import check, land, ordered, park
from servo_results import encode, save_pair
from servo_score import PINS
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
        for target in ("land_servo.DATA", "replay_servo.DATA"):
            self.enterContext(patch(target, self.data))
        self.enterContext(patch.dict(PINS, self.pins))
        del PINS["taffy"]
        self.enterContext(patch("land_servo.reference", return_value=({"case": "FAIL"}, {})))
        self.enterContext(patch("land_servo.render", return_value="table\n"))

    def append(self, name, repo, old, new, measured=True):
        """Add a stage to the series, as a branch does while it is being measured."""
        source = self.sources / repo
        path = source / "file"
        path.write_text(path.read_text().replace(old, new))
        file = f"patches/{name}.patch" if repo == "servo" else f"patches/{name}-{repo}.patch"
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
        land(out, ["left"], self.sources)
        stage = self.pins["patches"][-1]
        self.assertEqual((out / "servo/file").read_text(), "left\n" + "same\n" * 8 + "right\n")
        self.assertEqual(stage["recorded_sources"], {
            "sha256": stage["focused_sha256"], "stages": ["start", "left"],
            "before": self.pins["patches"][0]["trees"], "after": measured,
        })
        self.assertIn("2. **Right.** Changes servo.\n3. **Left.** Changes servo.\n\n## After",
                      (self.data / "README.md").read_text())
        with self.assertRaisesRegex(ValueError, "already landed"):
            park("left")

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


if __name__ == "__main__":
    unittest.main()
