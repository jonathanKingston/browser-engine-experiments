import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from parity import changes
from replay_servo import SOURCES, STYLO, local_lock, verify
from servo_results import read, render, save_pair
from servo_score import DATA, PINS, RESULTS
from setup import git


class ServoResultsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)

    def report(self, name, rows, **overrides):
        info = dict(product="servo", browser_version=name, revision=PINS["wpt"],
                    processor="aarch64", os="mac", os_version="27", debug=False)
        info.update(overrides)
        path = self.directory / (name + ".json")
        path.write_text(json.dumps({"run_info": info, "results": rows}))
        return path

    def test_pair_preserves_lost_repeated_assertion(self):
        subs = [{"name": "one", "status": "FAIL"}, {"name": "one", "status": "PASS"}]
        a = self.report("a", [{"test": "/case?x", "status": "OK", "subtests": subs}])
        b = self.report("b", [{"test": "/case?x", "status": "OK", "subtests": subs[:1]}])
        pair = save_pair(a, b, ["a", "b"])
        self.assertEqual(list(changes(pair["before"], pair["changed"])),
                         [("case?x", "one", 2, "PASS", "")])

    def test_reject_mismatches(self):
        rows = [{"test": "/case?x", "status": "PASS"}]
        a = self.report("a", rows)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            read([a, a], "a")
        with self.assertRaisesRegex(ValueError, "stage"):
            read([a], "b")
        with self.assertRaisesRegex(ValueError, "Empty"):
            read([self.report("b", [])], "b")
        for field in ("revision", "product"):
            with self.assertRaisesRegex(ValueError, "revision"):
                read([self.report("b", rows, **{field: "other"})], "b")
        with self.assertRaisesRegex(ValueError, "platforms"):
            save_pair(a, self.report("b", rows, os="linux"), ["a", "b"])
        with self.assertRaisesRegex(ValueError, "URL inventory"):
            b = self.report("b", [{"test": "/case?y", "status": "PASS"}])
            save_pair(a, b, ["a", "b"])

    def test_saved_series(self):
        self.assertEqual(render(), (RESULTS / "focused.md").read_text())
        previous = None
        seen = {"base"}
        for stage in PINS["patches"]:
            self.assertNotIn(stage["name"], seen)
            seen.add(stage["name"])
            self.assertEqual(set(stage["trees"]), set(SOURCES))
            self.assertTrue(stage["files"])
            for repo, tree in stage["trees"].items():
                self.assertRegex(tree, r"^[0-9a-f]{40}$")
                if previous:
                    self.assertEqual(previous["trees"][repo] != tree, repo in stage["files"])
            for patch in stage["files"].values():
                self.assertTrue((DATA / patch).is_file())
            previous = stage

    def test_verify_refuses_edits_and_wrong_pin(self):
        git(self.directory, "init", "-q")
        path = self.directory / "file"
        path.write_text("pinned")
        git(self.directory, "add", "file")
        git(self.directory, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
            "-c", "commit.gpgsign=false", "commit", "-qm", "pin")
        head = git(self.directory, "rev-parse", "HEAD")
        tree = git(self.directory, "write-tree")
        verify(self.directory, head, tree)
        with self.assertRaisesRegex(ValueError, "revision"):
            verify(self.directory, "other", tree)
        path.write_text("new")
        with self.assertRaisesRegex(ValueError, "Unstaged"):
            verify(self.directory, head, tree)
        git(self.directory, "add", "file")
        with self.assertRaisesRegex(ValueError, "tree"):
            verify(self.directory, head, tree)
        self.assertEqual(path.read_text(), "new")

    def test_lock_keeps_unrelated_git_sources(self):
        rev = PINS["stylo"]
        source = f'source = "git+https://github.com/servo/stylo?rev={rev}#{rev}"\n'.encode()
        other = b'source = "git+https://example.org/other"\n'
        self.assertEqual(local_lock(source * len(STYLO) + other), other)
        with self.assertRaisesRegex(ValueError, "Stylo"):
            local_lock(other)
