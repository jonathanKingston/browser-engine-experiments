import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_patch_format import PINS, ROOT, check_series, edits, introduced, parity_patches
from setup import git


class PatchFormatTests(unittest.TestCase):
    def test_series_cover_every_patch(self):
        servo = {path for stage in PINS["patches"] for path in stage["files"].values()}
        self.assertEqual(servo, {"patches/" + p.name for p in (ROOT / "servo/patches").glob("*.patch")})
        self.assertEqual(set(parity_patches()), {p.name for p in (ROOT / "stylo/patches").glob("*.patch")})

    def test_inherited_suggestion_follows_untouched_lines(self):
        before = edits("a\nb\nlet x=1;\n", "a\nb\nlet x = 1;\n")
        after = edits("a\nb\nx\ny\nlet x=1;\n", "a\nb\nx\ny\nlet x = 1;\n")
        self.assertEqual(list(introduced(before, after, "@@ -2,0 +3,2 @@")), [])
        self.assertEqual(list(introduced(after, before, "@@ -3,2 +2,0 @@")), [])
        self.assertEqual(list(introduced(before, {}, "")), [])

    def test_identical_fault_in_another_function_is_new(self):
        issue = ("    let x=1;\n", "    let x = 1;\n")
        diff = "@@ -2 +2 @@ fn a() {\n@@ -6 +6 @@ fn b() {\n"
        self.assertEqual(list(introduced({(1, 2): issue}, {(5, 6): issue}, diff)), [(5, issue)])
        self.assertEqual(list(introduced({(1, 2): issue}, {(1, 2): issue}, diff)), [(1, issue)])

    @patch("check_patch_format.format_source")
    def test_intermediate_regression_and_private_index(self, formatter):
        # The Python suite runs before rustfmt is installed in the Blitz job.
        formatter.side_effect = lambda code, *_: code.replace("fn  f()", "fn f()")
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            git(repo, "init", "-q")
            (repo / "rustfmt.toml").write_text('edition = "2024"\n')
            source = repo / "lib.rs"
            source.write_text("fn f() {}\n")
            git(repo, "add", "lib.rs", "rustfmt.toml")
            base = git(repo, "write-tree")
            source.write_text("fn  f() {}\n")
            git(repo, "add", "lib.rs")
            broken = git(repo, "write-tree")
            source.write_text("fn unrelated() {}\n")
            series = []
            for name, start, end in (("bad", base, broken), ("fixed", broken, base)):
                path = repo / (name + ".patch")
                path.write_text(git(repo, "diff", start, end) + "\n")
                series.append((path, end))
            messages = io.StringIO()
            with contextlib.redirect_stdout(messages):
                self.assertEqual(check_series(repo, base, series), 1)
                with self.assertRaisesRegex(ValueError, "Unexpected tree"):
                    check_series(repo, base, [(series[0][0], base)])
            self.assertIn("bad.patch", messages.getvalue())
            self.assertNotIn("fixed.patch", messages.getvalue())
            self.assertEqual(git(repo, "write-tree"), broken)
            self.assertEqual(source.read_text(), "fn unrelated() {}\n")
