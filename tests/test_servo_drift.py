from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from replay_servo import CRATES
from servo_drift import (
    changed, changed_urls, expectation_changes, fetch, locked, render, replay, saved_rows,
    toolchain,
)
from setup import git

LINES = [f"line {number}\n" for number in range(1, 13)]
STYLO = "0123456789abcdef0123456789abcdef01234567"


def write(repo, files):
    for name, text in files.items():
        if text is None:
            (repo / name).unlink()
        else:
            (repo / name).write_text(text)
    git(repo, "add", "-A")


def commit(repo, message):
    git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
        "-c", "commit.gpgsign=false", "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD")


def edited(number, text, lines=LINES):
    return "".join(lines[:number - 1] + [text + "\n"] + lines[number:])


class DriftTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.source = self.directory / "source"
        self.source.mkdir()
        git(self.source, "init", "-q")
        write(self.source, {"merged": "".join(LINES), "clash": "".join(LINES), "gone": "old\n",
                            "kept": "old\n", "rust-toolchain.toml": '[toolchain]\nchannel = "1.0"\n'})
        self.pin = commit(self.source, "pin")
        git(self.source, "branch", "pin")
        self.patches = {}
        self.stages = []
        for name, files in (
            ("plain", {"kept": "new\n"}),
            # Upstream changes line 4, inside this patch's context.
            ("near", {"merged": edited(6, "ours")}),
            ("same", {"clash": edited(11, "ours")}),
            ("next", {"clash": edited(11, "ours again")}),
            ("deleted", {"gone": "new\n"}),
            ("last", {"kept": "newer\n"}),
        ):
            write(self.source, files)
            self.patches[name] = git(self.source, "diff", "--cached", "--full-index").encode() + b"\n"
            self.stages.append({"name": name, "files": {"servo": name, "stylo": "unused"}})
            commit(self.source, name)
        self.tree = git(self.source, "rev-parse", "HEAD^{tree}")
        git(self.source, "checkout", "-q", "-b", "upstream", self.pin)
        write(self.source, {"merged": edited(4, "theirs"), "clash": edited(11, "theirs"),
                            "gone": None, "added": "new\n",
                            "rust-toolchain.toml": '[toolchain]\nchannel = "1.1"\n'})
        self.head = commit(self.source, "head")
        # Only the two fetched commits are present, as in the nightly check.
        self.repo = self.directory / "servo"
        fetch(self.repo, self.source, self.pin, self.head)

    def replay(self, revision, name):
        return replay({"servo": self.repo}, {"servo": revision}, self.stages,
                      self.directory / name, self.patches.__getitem__)

    def test_series_merges_or_reports_each_conflict(self):
        pinned, trees = self.replay(self.pin, "pinned")
        self.assertEqual({entry["result"] for entry in pinned}, {"clean"})
        self.assertEqual(trees, {"servo": self.tree})

        results, trees = self.replay(self.head, "upstream")
        self.assertEqual(results, [
            {"name": "plain", "result": "clean"},
            {"name": "near", "result": "merged"},
            {"name": "same", "result": "conflict", "files": ["servo:clash"]},
            {"name": "next", "result": "conflict", "files": ["servo:clash"], "follows": "same"},
            {"name": "deleted", "result": "conflict",
             "files": ["servo: error: gone: does not exist in index"]},
            {"name": "last", "result": "clean"},
        ])
        # Conflicting stages leave nothing behind.
        show = lambda path: git(self.repo, "cat-file", "-p", f"{trees['servo']}:{path}") + "\n"
        self.assertEqual(show("clash"), edited(11, "theirs"))
        self.assertEqual(show("merged"), edited(4, "theirs", edited(6, "ours").splitlines(True)))
        self.assertEqual(show("kept"), "newer\n")
        self.assertEqual(git(self.repo, "status", "--porcelain", "--untracked-files=no"), "")

    def test_missing_revision(self):
        with self.assertRaisesRegex(ValueError, "Missing servo revision"):
            self.replay("0" * 40, "missing")

    def test_changed_paths_and_toolchain(self):
        self.assertEqual(changed(self.repo, self.pin, self.head), {
            "added": "A", "clash": "M", "gone": "D", "merged": "M", "rust-toolchain.toml": "M"})
        self.assertEqual(changed(self.repo, self.pin, self.pin), {})
        self.assertEqual([toolchain(self.repo, revision) for revision in (self.pin, self.head)],
                         ["1.0", "1.1"])
        git(self.source, "rm", "-q", "rust-toolchain.toml")
        removed = commit(self.source, "removed")
        fetch(self.repo, self.source, removed)
        self.assertEqual(toolchain(self.repo, removed), "")

    def test_locked_sources(self):
        taffy = CRATES["taffy"]
        stylo = f'source = "git+https://github.com/servo/stylo?rev={STYLO}#{STYLO}"\n'.encode()
        lock = b'\nname = "stylo"\nversion = "0.1.0"\n' + stylo + taffy.header() + taffy.source()
        self.assertEqual(locked(lock, ["taffy"]), (STYLO, {}))
        newer = lock.replace(b'"0.17.0"', b'"0.18.0"')
        self.assertEqual(locked(newer, ["taffy"]), (STYLO, {"taffy": ["0.18.0"]}))
        self.assertEqual(locked(lock.replace(taffy.header(), b""), ["taffy"]), (STYLO, {"taffy": []}))
        branch = lock.replace(b"?rev=" + STYLO.encode(), b"?branch=main")
        self.assertEqual(locked(branch, []), (STYLO, {}))
        with self.assertRaisesRegex(ValueError, "Unexpected locked Stylo"):
            locked(lock + stylo.replace(b"#0", b"#1"), [])
        with self.assertRaisesRegex(ValueError, "Unexpected locked Stylo"):
            locked(b"", [])

    def test_changed_tests_and_expectations(self):
        tests = {"a.any.js": ["a.any.html", "a.any.worker.html"], "b.html": ["b.html"],
                 "c.html": ["c.html?one"], "d.html": ["d.html"]}
        self.assertEqual(list(changed_urls({"a.any.js": "M", "b.html": "D", "new.html": "A"}, tests)),
                         [("a.any.html", "changed"), ("a.any.worker.html", "changed"),
                          ("b.html", "removed")])
        changes = {
            "tests/wpt/meta/a.any.js.ini": "D",
            "tests/wpt/meta/b.html.ini": "D", "tests/wpt/tests/b.html": "D",
            "tests/wpt/meta/c.html.ini": "A", "tests/wpt/meta/d.html.ini": "M",
            "tests/wpt/meta/__dir__.ini": "M", "tests/wpt/meta/MANIFEST.json": "M",
            "tests/wpt/mozilla/meta/d.html.ini": "D",
        }
        found = list(expectation_changes(changes, tests))
        self.assertEqual(found, [
            ("a.any.html", "now passes"), ("a.any.worker.html", "now passes"),
            ("b.html", "test removed"), ("c.html?one", "added"), ("d.html", "changed")])
        index = {
            "a.any.html": [(["one"], "FAIL", "PASS", True), (["two", "three"], "PASS", "PASS", False)],
            "d.html": [(["one"], "FAIL", "FAIL", False)],
        }
        self.assertEqual(saved_rows(found, index), [
            {"url": "a.any.html", "change": "now passes", "status": "PASS", "stages": ["one"]},
            {"url": "d.html", "change": "changed", "status": "FAIL", "stages": []}])

    def test_report(self):
        rows = [{"url": f"{number}.html", "change": "changed", "status": "PASS",
                 "stages": ["one"] * (number == 39)} for number in range(40)]
        report = {
            "pins": {"servo": "a" * 40, "stylo": "b" * 40, "wpt": "c" * 40},
            "upstream": {"servo": "d" * 40, "wpt": "e" * 40, "stylo": "b" * 40},
            "files": {"servo": 1234, "stylo": 0, "wpt": 56},
            "toolchain": ["1.0", "1.1"],
            "crates": {"taffy": {"pinned": "0.17.0", "upstream": ["0.18.0"], "stages": 3}},
            "stages": [
                {"position": 2, "name": "near", "result": "merged"},
                {"position": 3, "name": "same", "result": "conflict", "files": ["servo:clash"]},
                {"position": 4, "name": "next", "result": "conflict", "files": ["servo:clash"],
                 "follows": "same"},
            ],
            "overlap": {"servo": {"clash": ["same", "next"]}, "stylo": {}},
            "expectations": [{"url": "a.html", "change": "now passes", "status": "PASS",
                              "stages": ["one", "two..three"]}],
            "tests": rows,
            "inventory": {"urls": 128648, "changed": 1500},
        }
        text = render(report, ["a.html"] * 2345, 6)
        for line in (
            "| servo | `aaaaaaaaaa` | `dddddddddd` | 1,234 | 1 |",
            "| wpt | `cccccccccc` | `eeeeeeeeee` | 56 |  |",
            "The Rust toolchain moved from `1.0` to `1.1`.",
            "`taffy` 0.17.0 is no longer locked. Upstream has 0.18.0. 3 stages patch it and were "
            "not tried on the new version.",
            "3 of 6 stages apply unchanged and 1 need a three-way merge. 1 conflict with upstream. "
            "1 more fail after them, on a file that a conflicting stage left out.",
            "| 3 | same | servo:clash |",
            "expectation file for 1, so it expects them to pass in full.",
            "| `a.html` | now passes | PASS | one, two..three |",
            "1,500 of the 128,648 inventory URLs have a changed or removed test file. Saved "
            "comparisons ran 40 of them.",
            "10 more rows are in `drift.json`.",
            "`affected.txt` lists 2,345 URLs to run again.",
        ):
            self.assertIn(line, text)
        self.assertNotIn("| 4 | next |", text)
        # Rows that a stage changed come first.
        self.assertLess(text.index("| `39.html` |"), text.index("| `0.html` |"))
        self.assertNotIn("| `30.html` |", text)

        quiet = {**report, "toolchain": ["1.0", "1.0"], "crates": {}, "stages": [],
                 "expectations": [], "tests": []}
        text = render(quiet, [], 6)
        self.assertIn("6 of 6 stages apply unchanged and 0 need a three-way merge. 0 conflict", text)
        for absent in ("toolchain", "no longer locked", "| Position |", "## Servo expectations", "| URL |"):
            self.assertNotIn(absent, text)


if __name__ == "__main__":
    unittest.main()
