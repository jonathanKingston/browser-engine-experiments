import ast
import contextlib
import io
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_patch_format
from check_patch_format import PINS, ROOT, SERVO_CONFIG, check_series, crate_edition, edits, format_source, introduced, parity_patches
from setup import git


def series(repo, steps):
    """Commit nothing: stage each step, and return its patch with the tree it gives."""
    git(repo, "init", "-q")
    (repo / "rustfmt.toml").write_text('edition = "2024"\n')
    trees, patches = [], []
    for name, files in steps:
        for path, text in files.items():
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(text)
        git(repo, "add", "-A")
        trees.append(git(repo, "write-tree"))
        if len(trees) > 1:
            path = repo.parent / (name + ".patch")
            path.write_text(git(repo, "diff", trees[-2], trees[-1]) + "\n")
            patches.append((path, trees[-1]))
    return trees[0], patches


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
            # A tree that neither call writes, so a checker using the real index would replace it.
            source.write_text("fn staged() {}\n")
            git(repo, "add", "lib.rs")
            staged = git(repo, "write-tree")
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
            self.assertEqual(git(repo, "write-tree"), staged)
            self.assertEqual(source.read_text(), "fn unrelated() {}\n")

    @patch("check_patch_format.format_source")
    def test_only_new_differences_are_reported_in_changed_and_added_files(self, formatter):
        formatter.side_effect = lambda code, *_: code.replace("fn  ", "fn ")
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            base, patches = series(repo, [
                ("base", {"lib.rs": "fn  old() {}\nfn a() {}\nfn b() {}\n"}),
                ("touch", {"lib.rs": "fn  old() {}\nfn a() {}\nfn c() {}\n"}),
                ("worse", {"lib.rs": "fn  old() {}\nfn a() {}\nfn c() {}\nfn  new() {}\n"}),
                ("added", {"new.rs": "fn  f() {}\n"}),
                ("template", {"x.mako.rs": "fn  f() {}\n"}),
                ("clean", {"new.rs": "fn f() {}\n", "notes.txt": "fn  f()\n"}),
            ])
            messages = io.StringIO()
            with contextlib.redirect_stdout(messages):
                self.assertEqual(check_series(repo, base, patches), 2)
        reported = re.findall(r"^(\S+) introduces a rustfmt change in (\S+)$", messages.getvalue(), re.M)
        self.assertEqual(reported, [("worse.patch", "lib.rs:4"), ("added.patch", "new.rs:1")])
        self.assertIn("repo: 4 Rust file changes, 2 failures", messages.getvalue())

    def test_lines_are_counted_as_git_counts_them(self):
        # A form feed, a next-line character and a line separator are not line ends in a hunk header.
        source = "// a\x0c b\x85 c\u2028 d\nlet x=1;\n"
        self.assertEqual(list(edits(source, source.replace("x=1", "x = 1"))), [(1, 2)])

    def test_each_file_is_formatted_with_its_crates_edition(self):
        manifests = {
            "Cargo.toml": '[workspace]\nmembers = ["old", "shared"]\n[workspace.package]\nedition = "2024"\n',
            "old/Cargo.toml": '[package]\nname = "old"\nedition = "2018"\n',
            "shared/Cargo.toml": '[package]\nname = "shared"\nedition.workspace = true\n',
            "first/Cargo.toml": '[package]\nname = "first"\n',
        }
        found = {path: crate_edition(path, manifests.get) for path in (
            "old/src/a/lib.rs", "shared/lib.rs", "first/build.rs", "tools/loose.rs")}
        self.assertEqual(found, {"old/src/a/lib.rs": "2018", "shared/lib.rs": "2024", "first/build.rs": "2015",
                                 "tools/loose.rs": "2024"})

    @patch("check_patch_format.format_source")
    def test_the_series_reads_editions_from_the_patched_tree(self, formatter):
        seen = {}
        formatter.side_effect = lambda code, directory, servo, edition: seen.setdefault(code, edition) and code
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            base, patches = series(repo, [
                ("base", {"Cargo.toml": '[package]\nname = "root"\nedition = "2024"\n', "lib.rs": "// root\n"}),
                ("crate", {"old/Cargo.toml": '[package]\nname = "old"\nedition = "2021"\n', "old/lib.rs": "// old\n",
                           "lib.rs": "// root 2\n"}),
            ])
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(check_series(repo, base, patches), 0)
        self.assertEqual(seen, {"// old\n": "2021", "// root 2\n": "2024"})

    def test_rustfmt_gets_the_edition_and_servos_options(self):
        with patch("subprocess.check_output", return_value="") as run:
            format_source("", ".", True, "2021")
            servo = run.call_args.args[0]
            format_source("", ".", False, "2018")
            plain = run.call_args.args[0]
        self.assertEqual(servo[servo.index("--edition") + 1], "2021")
        self.assertEqual(plain[plain.index("--edition") + 1], "2018")
        for value in SERVO_CONFIG:
            self.assertIn(value, servo)
            self.assertNotIn(value, plain)

    @patch("check_patch_format.format_source")
    def test_a_rustfmt_failure_names_the_patch_and_file(self, formatter):
        formatter.side_effect = subprocess.CalledProcessError(1, "rustfmt")
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            base, patches = series(repo, [("base", {"lib.rs": "fn a() {}\n"}), ("broken", {"lib.rs": "fn a( {}\n"})])
            with self.assertRaisesRegex(ValueError, "lib.rs at broken.patch"):
                check_series(repo, base, patches)

    def test_new_differences_fail_the_command(self):
        with patch.object(sys, "argv", ["check_patch_format.py", "--sources", "unused"]), \
                patch("check_patch_format.check_series", return_value=1) as check:
            with self.assertRaisesRegex(SystemExit, "New rustfmt differences in 4 file changes"):
                check_patch_format.main()
            check.return_value = 0
            check_patch_format.main()
        # Servo's own options are for the Servo series only.
        self.assertEqual([call.args[3:] for call in check.call_args_list[:4]], [(True,), (False,), (), ()])

    def test_the_workflow_runs_for_every_script_the_checker_imports(self):
        scripts = ROOT / "scripts"
        found, queue = set(), ["check_patch_format"]
        while queue:
            name = queue.pop()
            if name in found or not (scripts / f"{name}.py").exists():
                continue
            found.add(name)
            for node in ast.walk(ast.parse((scripts / f"{name}.py").read_text())):
                if isinstance(node, ast.ImportFrom):
                    queue.append(node.module)
                elif isinstance(node, ast.Import):
                    queue.extend(alias.name for alias in node.names)
        workflow = (ROOT / ".github/workflows/patch-format.yml").read_text()
        self.assertEqual(set(re.findall(r"'scripts/(\w+)\.py'", workflow)), found)
