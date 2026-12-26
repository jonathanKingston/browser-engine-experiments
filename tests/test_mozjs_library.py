import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mozjs_library import patches, record, tag  # noqa: E402
from replay_servo import engine_variables  # noqa: E402


class LibraryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.data = Path(directory.name)

    def entry(self, name, before, after, **sources):
        path = self.data / "pending" / name
        path.mkdir(parents=True)
        (path / "mozjs.patch").touch()
        stage = {"before": {"mozjs": before} if before else {}, "trees": {"mozjs": after}, "sources": sources}
        (path / "stage.json").write_text(json.dumps(stage))
        return path / "mozjs.patch"

    def test_patches_follow_their_trees(self):
        last, first = self.entry("a", "one", "two"), self.entry("b", None, "one", mozjs="revision")
        self.assertEqual(patches({"patches": []}, self.data), ("revision", [(first, "one"), (last, "two")]))

    def test_pending_patches_follow_the_landed_ones(self):
        pins = {"mozjs": "pinned", "patches": [
            {"files": {"mozjs": "patches/x-mozjs.patch"}, "trees": {"mozjs": "one"}},
            {"files": {"servo": "patches/y.patch"}, "trees": {"mozjs": "one"}}]}
        landed = self.data / "patches/x-mozjs.patch", "one"
        self.assertEqual(patches(pins, self.data), ("pinned", [landed]))
        path = self.entry("a", "one", "two")
        self.assertEqual(patches(pins, self.data), ("pinned", [landed, (path, "two")]))

    def test_only_pending_chains_from_an_archived_revision_are_left_out(self):
        pins = {"mozjs": "new", "patches": [
            {"files": {"mozjs": "patches/fix.patch"}, "trees": {"mozjs": "current"}}]}
        old = {"mozjs": "old", "patches": [{"trees": {"mozjs": "previous"}}]}
        self.entry("a", "previous", "second")
        self.entry("b", "second", "third")
        with patch("mozjs_library.REBASES", [{}]), patch("mozjs_library.archived_pins", return_value=old):
            self.assertEqual(patches(pins, self.data), ("new", [(self.data / "patches/fix.patch", "current")]))
            self.entry("unknown", "unrelated", "other")
            with self.assertRaisesRegex(ValueError, "Not based.*unknown"):
                patches(pins, self.data)

    def test_patches_must_form_one_series(self):
        with self.assertRaisesRegex(ValueError, "No patch"):
            patches({"patches": []}, self.data)
        self.entry("a", None, "one", mozjs="revision")
        self.entry("b", "other", "two")
        with self.assertRaisesRegex(ValueError, "Not based.*b"):
            patches({"patches": []}, self.data)
        self.entry("c", "other", "three")
        with self.assertRaisesRegex(ValueError, "same source"):
            patches({"patches": []}, self.data)

    def test_a_build_accepts_the_record(self):
        raw, tree = b"library", "0123456789abcdef"
        with patch("mozjs_library.urlopen", side_effect=lambda url: io.BytesIO(raw)) as fetch, patch("builtins.print"):
            record(tree, self.data / "mozjs-library.json")
        [url] = fetch.call_args.args
        self.assertIn(f"/{tag(tree)}/", url)
        with patch("replay_servo.DATA", self.data), patch("replay_servo.git", return_value=tree), \
                patch("replay_servo.platform.machine", return_value="x86_64"), \
                patch("replay_servo.platform.system", return_value="Linux"), \
                patch("replay_servo.urlopen", side_effect=lambda url: io.BytesIO(raw)) as fetch:
            archive = Path(engine_variables(self.data, ["mozjs"])["MOZJS_ARCHIVE"])
            fetch.assert_called_once_with(url)
        self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(), archive.name.removesuffix(".tar.gz"))


if __name__ == "__main__":
    unittest.main()
