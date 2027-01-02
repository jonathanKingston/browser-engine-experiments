import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_drift
from replay_servo import CRATES, locked_crate, prepare
from servo_drift import (
    changed, changed_urls, crate_revision, crate_targets, expectation_changes, fetch, locked,
    materialize, render, replay,
    save_resolved, saved_rows, toolchain, write_series,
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


class Fixture(unittest.TestCase):
    """A short series, and an upstream that it merges with, conflicts with and has landed in."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.sources = self.directory / "sources"
        servo, stylo = self.sources / "servo", self.sources / "stylo"
        for repo in (servo, stylo):
            repo.mkdir(parents=True)
            git(repo, "init", "-q")
        write(servo, {"merged": "".join(LINES), "clash": "".join(LINES), "gone": "old\n",
                      "kept": "old\n", "already": "old\n", "rustfmt.toml": "",
                      "rust-toolchain.toml": '[toolchain]\nchannel = "1.0"\n'})
        write(stylo, {"style": "old\n", "rustfmt.toml": ""})
        self.pins = {"patches": []}
        for name, repo in (("servo", servo), ("stylo", stylo)):
            self.pins[name] = commit(repo, "pin")
            git(repo, "branch", "pin")
        self.patches = {}
        for stage, files, style in (
            ("plain", {"kept": "new\n"}, None),
            # Upstream changes line 4, inside this patch's context.
            ("near", {"merged": edited(6, "ours")}, None),
            ("both", {"kept": "newer\n"}, {"style": "new\n"}),
            ("same", {"clash": edited(11, "ours")}, None),
            ("next", {"clash": edited(11, "ours again")}, None),
            ("deleted", {"gone": "new\n"}, None),
            ("landed", {"already": "new\n"}, None),
            ("last", {"kept": "newest\n"}, None),
        ):
            entry = {"name": stage, "files": {}, "trees": {}}
            for name, repo, change in (("servo", servo, files), ("stylo", stylo, style)):
                if change:
                    file = f"patches/{stage}{'-stylo' * (name == 'stylo')}.patch"
                    write(repo, change)
                    diff = git(repo, "diff", "--cached", "--full-index").encode() + b"\n"
                    self.patches[file] = f"Subject: [PATCH] {name}: {stage}\n\n".encode() + diff
                    entry["files"][name] = file
                    commit(repo, stage)
                entry["trees"][name] = git(repo, "rev-parse", "HEAD^{tree}")
            self.pins["patches"].append(entry)
        git(servo, "checkout", "-q", "-b", "upstream", self.pins["servo"])
        write(servo, {"merged": edited(4, "theirs"), "clash": edited(11, "theirs"), "gone": None,
                      "already": "new\n", "added": "new\n",
                      "rust-toolchain.toml": '[toolchain]\nchannel = "1.1"\n'})
        self.head = {"servo": commit(servo, "upstream"), "stylo": self.pins["stylo"]}
        # Only the fetched commits are present, as in the nightly check.
        self.repos = {name: self.directory / name for name in ("servo", "stylo")}
        for name, repo in self.repos.items():
            fetch(repo, self.sources / name, self.pins[name], self.head[name])
        self.work = self.directory / "index"
        self.series = self.directory / "series"
        materialize(self.repos, self.pins, self.work, self.patches.__getitem__)

    def replay(self, revisions, **options):
        return replay(self.repos, self.pins, revisions, self.work, read=self.patches.__getitem__,
                      **options)

    def write_series(self, revisions, results):
        kept = write_series(self.series, self.repos, self.pins, revisions, results,
                            self.patches.__getitem__)
        return kept, json.loads((self.series / "pins.json").read_text())

    def outcomes(self, results):
        return [{key: value for key, value in entry.items() if key not in ("trees", "marked")}
                for entry in results]


class CrateTargetsTests(unittest.TestCase):
    def package(self, crate, path, git, copies=1):
        data = json.dumps({"git": git, "path_in_vcs": path}).encode()
        archive = io.BytesIO()
        with tarfile.open(fileobj=archive, mode="w:gz") as bundle:
            member = tarfile.TarInfo(f"{crate.package}-{crate.version}/.cargo_vcs_info.json")
            member.size = len(data)
            for _ in range(copies):
                bundle.addfile(member, io.BytesIO(data))
        raw = archive.getvalue()
        return crate._replace(checksum=hashlib.sha256(raw).hexdigest()), raw

    def targets(self, old, new, archives):
        def lock(crates):
            stylo = f'[[package]]\nname = "stylo"\nsource = "git+https://github.com/servo/stylo?rev={STYLO}#{STYLO}"\n'
            return stylo.encode() + b"".join(b"[[package]]" + c.header() + c.source() for c in crates)

        pins = {"servo": "1" * 40, "patches": [{"files": {"hyper": "", "mozjs": "", "gif": ""}}]}
        with patch.object(servo_drift, "PINS", pins), patch.object(servo_drift, "fetch"), \
                patch.object(servo_drift, "show", side_effect=[lock(old), lock(new)]), \
                patch.object(servo_drift, "urlopen", side_effect=lambda url, timeout: io.BytesIO(archives[url])):
            return crate_targets(Path("drift"), "2" * 40)

    def test_moves_root_and_workspace_crates_and_ignores_a_locally_added_crate(self):
        old = [CRATES["hyper"], CRATES["mozjs"]]
        self.assertEqual(self.targets(old, old, {}), {})
        one, first = self.package(old[0]._replace(version="1.13.1"), "", {"sha1": "a" * 40})
        two, second = self.package(old[1]._replace(version="153.9.0-1"), "mozjs-sys",
                                   {"sha1": "b" * 40, "dirty": False})
        versions = self.targets(old, [one, two], {
            "https://static.crates.io/crates/hyper/hyper-1.13.1.crate": first,
            "https://static.crates.io/crates/mozjs_sys/mozjs_sys-153.9.0-1.crate": second})
        self.assertEqual(versions, {
            "hyper": {"version": one.version, "checksum": one.checksum, "revision": "a" * 40},
            "mozjs": {"version": two.version, "checksum": two.checksum, "revision": "b" * 40}})

    def test_missing_ambiguous_or_unverified_packages_stop_the_move(self):
        old = CRATES["hyper"]
        new = old._replace(version="1.13.1")
        for crates in ([], [new, new], [new._replace(checksum="")]):
            with self.assertRaises(ValueError):
                self.targets([old], crates, {})
        with patch.object(servo_drift, "urlopen", return_value=io.BytesIO(b"other")):
            with self.assertRaisesRegex(ValueError, "checksum"):
                crate_revision(new)
        for directory, source, copies in [("other", {"sha1": STYLO}, 1), ("", {"sha1": "short"}, 1),
                                          ("", {"sha1": STYLO, "dirty": True}, 1),
                                          ("", {"sha1": STYLO}, 2), ("", {}, 0)]:
            crate, raw = self.package(new, directory, source, copies)
            with patch.object(servo_drift, "urlopen", return_value=io.BytesIO(raw)):
                with self.assertRaises(ValueError):
                    crate_revision(crate)


class PinWatchTests(unittest.TestCase):
    def test_metadata_keeps_pending_and_active_separate(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory)
            for name in ("one", "two"):
                entry = data / "pending" / name
                entry.mkdir(parents=True)
                (entry / "servo.patch").write_bytes(b"diff --git a/src/a b/src/a\n")
            (entry / "stylo.patch").write_bytes(b"diff --git a/src/b b/src/b\n")
            (entry / "taffy.patch").write_bytes(b"diff --git a/src/c b/src/c\n")
            (data / "harness").mkdir()
            (data / "harness/h2flow.json").write_text(json.dumps({"wpt": "a" * 40}))
            (data / "mozjs-library.json").write_text(json.dumps({"tree": "b" * 40, "system": "test"}))
            crate = locked_crate("mozjs")
            lock = crate.header() + crate.source()
            with patch.object(servo_drift, "DATA", data), patch("servo_releases.tags",
                    return_value={"v0.9.9", "v0.10.0", "v1.0.0-rc1", "nightly"}):
                watch = servo_drift.pin_watch(lock, {"servo": {"src/a": "M"}, "stylo": {}})
        self.assertEqual(watch["release"], "v0.10.0")
        self.assertEqual(watch["pending_overlap"], {"servo": {"src/a": ["one", "two"]}})
        self.assertEqual(watch["pending_unexamined"], {"taffy": ["two"]})
        self.assertTrue(watch["crates"]["mozjs"]["exact_in_upstream_lock"])
        self.assertFalse(watch["crates"]["taffy"]["exact_in_upstream_lock"])
        report = {"pin_watch": watch, "toolchain": ["1.0", "1.1"], "upstream": {"servo": "e" * 40},
                  "pins": {"wpt": "d" * 40}}
        lines = "\n".join(servo_drift.render_watch(report))
        for expected in ("v0.10.0", "one, two", "No path comparison for taffy",
                         "No new browser results", "differs from", "mozjs_sys", "1.1"):
            self.assertIn(expected, lines)

    def test_lock_identity_and_local_build_inputs(self):
        crate = locked_crate("mozjs")
        for version in (crate._replace(checksum="0" * 64), crate._replace(version="0.0.0")):
            with patch("servo_releases.tags", return_value=set()):
                watch = servo_drift.pin_watch(version.header() + version.source(), {})
            self.assertFalse(watch["crates"]["mozjs"]["exact_in_upstream_lock"])
            self.assertIsNone(watch["release"])
            self.assertEqual(watch["crates"]["mozjs"]["revision"], servo_drift.PINS["mozjs"])
            self.assertEqual(watch["inventory_sha256"], servo_drift.PINS["inventory_sha256"])


class DriftTests(Fixture):
    def test_series_on_its_own_pins_is_unchanged(self):
        results = self.replay(self.pins)
        self.assertEqual({entry["result"] for entry in results}, {"clean"})
        kept, pins = self.write_series(self.pins, results)
        self.assertEqual((kept, pins), (8, self.pins))
        for file, raw in self.patches.items():
            self.assertEqual((self.series / file).read_bytes(), raw)
        self.assertFalse((self.series / "conflict").exists())

    def add_taffy(self):
        source = self.sources / "taffy"
        source.mkdir()
        git(source, "init", "-q")
        write(source, {"lib": "".join(LINES), "rustfmt.toml": ""})
        self.pins["taffy"] = commit(source, "pin")
        write(source, {"lib": edited(6, "ours")})
        diff = git(source, "diff", "--cached", "--full-index").encode() + b"\n"
        # The first two stages do not patch the crate, so they record no tree for it.
        stages = self.pins["patches"]
        stages[2]["files"]["taffy"] = "patches/both-taffy.patch"
        self.patches["patches/both-taffy.patch"] = b"Subject: [PATCH] taffy: both\n\n" + diff
        commit(source, "both")
        for stage in stages[2:]:
            stage["trees"]["taffy"] = git(source, "rev-parse", "HEAD^{tree}")

    def test_resolution_for_a_crate_still_on_the_same_pin(self):
        self.add_taffy()
        self.pins["wpt"] = self.pins["stylo"]
        fetch(self.directory / "wpt", self.sources / "stylo", self.pins["wpt"])
        (self.directory / "patches").mkdir()
        for name, raw in self.patches.items():
            (self.directory / name).write_bytes(raw)
        resolved = self.directory / "resolved"
        resolved.mkdir()
        source = self.sources / "taffy"
        fetch(self.directory / "taffy", source, self.pins["taffy"])
        git(source, "checkout", "-q", "--detach", self.pins["taffy"])
        write(source, {"lib": edited(6, "fixed")})
        expected = git(source, "write-tree")
        replacement = git(source, "diff", "--cached", "--full-index").encode() + b"\n"
        crate = CRATES["taffy"]
        lock = crate.header() + crate.source()
        files = servo_drift.patched_files(self.pins, self.patches.__getitem__)

        def survey(moved=None):
            with patch.multiple(servo_drift, PINS=self.pins, DATA=self.directory,
                                upstream_lock=lambda *_: (lock, self.head["stylo"], moved or {}),
                                patched_files=lambda: files, reference=lambda: ({}, {}), pairs=lambda _: []):
                revisions = {**self.head, "wpt": self.pins["wpt"]}
                return servo_drift.survey(self.directory, revisions, resolved)[0]

        self.assertNotIn("taffy", survey()["upstream"])
        (resolved / "both-taffy.patch").write_bytes(replacement)
        report = survey()
        self.assertIn({"position": 3, "name": "both", "result": "resolved"}, report["stages"])
        self.assertEqual(report["upstream"]["taffy"], self.pins["taffy"])
        pins = json.loads((self.series / "pins.json").read_text())
        self.assertNotIn("crates", pins)
        self.assertEqual(pins["patches"][2]["trees"]["taffy"], expected)
        self.assertIn(b"+fixed", (self.series / "patches/both-taffy.patch").read_bytes())
        self.assertEqual(survey({"taffy": ["0.18.0"]})["series"]["stages"], 2)
        lock = b""
        with self.assertRaisesRegex(ValueError, "does not lock taffy"):
            survey()

    def test_patched_crate_moves_with_the_target(self):
        self.add_taffy()
        source = self.sources / "taffy"
        git(source, "checkout", "-q", "-b", "upstream", self.pins["taffy"])
        write(source, {"lib": edited(4, "theirs")})
        self.head["taffy"] = commit(source, "upstream")
        self.repos["taffy"] = self.directory / "taffy"
        fetch(self.repos["taffy"], source, self.pins["taffy"], self.head["taffy"])
        materialize(self.repos, self.pins, self.work, self.patches.__getitem__)

        results = self.replay(self.head)
        self.assertEqual(results[2]["result"], "merged")
        self.pins["crates"] = {"usvg": {"version": "0.51.0", "checksum": "1" * 64}}
        target = {"revision": self.head["taffy"], "version": "99.0.0", "checksum": "0" * 64}
        kept = write_series(self.series, self.repos, self.pins, self.head, results,
                            self.patches.__getitem__, crates={"taffy": target})
        pins = json.loads((self.series / "pins.json").read_text())
        self.assertEqual((kept, pins["taffy"]), (3, self.head["taffy"]))
        self.assertEqual(pins["crates"]["usvg"], self.pins["crates"]["usvg"])
        self.assertNotIn("taffy", pins["patches"][1]["trees"])
        self.assertEqual(pins["patches"][2]["trees"], results[2]["trees"])
        crate = locked_crate("taffy", pins)
        self.assertEqual((crate.version, crate.checksum), ("99.0.0", "0" * 64))
        self.assertEqual(crate.package, CRATES["taffy"].package)
        self.assertEqual(locked_crate("taffy", self.pins), CRATES["taffy"])

    def test_crate_replacement_with_an_extra_upstream_assertion(self):
        repo = self.sources / "servo"
        base = self.pins["servo"]
        git(repo, "checkout", "-q", "--detach", base)
        write(repo, {"kept": "value\ncopy\n"})
        ours = commit(repo, "fix")
        write(repo, {"kept": "assertion\nvalue\ncopy\n"})
        upstream = commit(repo, "upstream fix")
        self.assertTrue(servo_drift.already_replaced(repo, base, ours, upstream))
        write(repo, {"kept": "assertion\nvalue\nwrong\n"})
        wrong = commit(repo, "different replacement")
        self.assertFalse(servo_drift.already_replaced(repo, base, ours, wrong))
        write(repo, {"kept": "value\ncopy\n", "another": "also needed\n"})
        more = commit(repo, "another file")
        self.assertFalse(servo_drift.already_replaced(repo, base, more, upstream))

    def test_series_merges_or_reports_each_conflict(self):
        results = self.replay(self.head)
        self.assertEqual(self.outcomes(results), [
            {"name": "plain", "result": "clean"},
            {"name": "near", "result": "merged"},
            {"name": "both", "result": "clean"},
            {"name": "same", "result": "conflict", "files": ["servo:clash"]},
            {"name": "next", "result": "conflict", "files": ["servo:clash"], "follows": "same"},
            {"name": "deleted", "result": "conflict", "files": ["servo:gone"]},
            {"name": "landed", "result": "landed", "files": ["servo"]},
            {"name": "last", "result": "clean"},
        ])
        # Conflicting stages leave nothing behind.
        show = lambda path: git(self.repos["servo"], "cat-file", "-p",
                                f"{results[-1]['trees']['servo']}:{path}") + "\n"
        self.assertEqual(show("clash"), edited(11, "theirs"))
        self.assertEqual(show("merged"), edited(4, "theirs", edited(6, "ours").splitlines(True)))
        self.assertEqual(show("kept"), "newest\n")

        kept, pins = self.write_series(self.head, results)
        self.assertEqual(kept, 3)
        self.assertEqual({name: pins[name] for name in self.repos}, self.head)
        self.assertEqual([stage["name"] for stage in pins["patches"]], ["plain", "near", "both"])
        self.assertEqual(pins["patches"][2]["trees"], results[2]["trees"])
        self.assertEqual(sorted(path.name for path in (self.series / "patches").iterdir()),
                         ["both-stylo.patch", "both.patch", "near.patch", "plain.patch"])
        near = (self.series / "patches/near.patch").read_bytes()
        self.assertNotEqual(near, self.patches["patches/near.patch"])
        self.assertTrue(near.startswith(b"Subject: [PATCH] servo: near\n\ndiff --git a/merged"))
        self.assertIn(b"\n theirs\n line 5\n-line 6\n+ours\n", near)
        self.assertEqual((self.series / "patches/both-stylo.patch").read_bytes(),
                         self.patches["patches/both-stylo.patch"])
        conflict = (self.series / "conflict/patches/same.patch").read_bytes()
        self.assertTrue(conflict.startswith(b"Subject: [PATCH] servo: same\n\ndiff --git a/clash"))
        for marker in (b"\n+<<<<<<< ", b"\n theirs\n", b"\n+=======\n+ours\n", b"\n+>>>>>>> "):
            self.assertIn(marker, conflict)
        # The replay script checks out the new revisions and reaches the same trees.
        out = self.directory / "replay"
        out.mkdir()
        self.assertEqual(prepare(out, self.sources, pins=pins, data=self.series), "both")
        self.assertEqual(git(out / "servo", "write-tree"), results[2]["trees"]["servo"])

    def test_resolved_patches_replace_a_conflicting_stage(self):
        resolved = self.directory / "resolved"
        resolved.mkdir()
        for line, name in ((b"-theirs\n+ours\n", "same.patch"), (b"-missing\n+ours\n", "last.patch")):
            (resolved / name).write_bytes(
                b"diff --git a/clash b/clash\n--- a/clash\n+++ b/clash\n@@ -10,3 +10,3 @@\n"
                b" line 10\n" + line + b" line 12\n")
        (resolved / "deleted.patch").write_bytes(
            b"diff --git a/kept b/kept\n--- a/kept\n+++ b/kept\n@@ -1 +1,5 @@\n-newer\n"
            b"+<<<<<<< 0\n+newer\n+=======\n+other\n+>>>>>>> 1\n")
        results = self.replay(self.head, resolved=resolved)
        self.assertEqual(self.outcomes(results)[3:], [
            {"name": "same", "result": "resolved"},
            {"name": "next", "result": "clean"},
            {"name": "deleted", "result": "conflict",
             "files": ["servo: deleted.patch still has conflict markers"]},
            {"name": "landed", "result": "landed", "files": ["servo"]},
            {"name": "last", "result": "conflict", "files": ["servo: last.patch does not apply"]},
        ])
        kept, pins = self.write_series(self.head, results)
        self.assertEqual(kept, 5)
        same = (self.series / "patches/same.patch").read_bytes()
        self.assertTrue(same.startswith(b"Subject: [PATCH] servo: same\n\ndiff --git a/clash"))
        self.assertIn(b"\n-theirs\n+ours\n", same)
        # A failed resolution has no merge to save.
        self.assertFalse((self.series / "conflict").exists())

    def test_saved_checkout_changes_become_resolved_patches(self):
        # The source checkout stands in for a replayed one, on the upstream revision.
        servo, resolved = self.sources / "servo", self.directory / "resolved"
        stage = self.pins["patches"][2]
        (servo / "clash").write_text(edited(2, "<<<<<<< 0"))
        with self.assertRaisesRegex(ValueError, "servo still has conflict markers"):
            save_resolved(self.sources, stage, resolved, self.patches.__getitem__)
        self.assertFalse(resolved.exists())
        (servo / "clash").write_text(edited(2, "resolved", edited(11, "theirs").splitlines(True)))
        (servo / "extra").write_text("new\n")
        saved = save_resolved(self.sources, stage, resolved, self.patches.__getitem__)
        self.assertEqual(saved, ["both-stylo.patch", "both.patch"])
        # The checkout keeps its index, so the changes stay unstaged.
        self.assertEqual(git(servo, "status", "--short"), "M clash\n?? extra")
        both = (resolved / "both.patch").read_bytes()
        self.assertTrue(both.startswith(b"Subject: [PATCH] servo: both\n\ndiff --git a/clash"))
        self.assertIn(b"\n+resolved\n", both)
        self.assertIn(b"diff --git a/extra b/extra\nnew file mode", both)
        self.assertEqual((resolved / "both-stylo.patch").read_bytes(),
                         b"Subject: [PATCH] stylo: both\n\n")

        # A patch with no diff drops that file from the stage.
        results = self.replay(self.head, resolved=resolved)
        self.assertEqual(self.outcomes(results)[2:4], [
            {"name": "both", "result": "resolved", "dropped": ["stylo"]},
            {"name": "same", "result": "conflict", "files": ["servo:clash"]},
        ])
        kept, pins = self.write_series(self.head, results)
        self.assertEqual(kept, 3)
        self.assertEqual(pins["patches"][2]["files"], {"servo": "patches/both.patch"})
        self.assertEqual(pins["patches"][2]["trees"]["stylo"],
                         git(self.repos["stylo"], "rev-parse", self.head["stylo"] + "^{tree}"))
        self.assertFalse((self.series / "patches/both-stylo.patch").exists())
        out = self.directory / "replayed"
        out.mkdir()
        self.assertEqual(prepare(out, self.sources, pins=pins, data=self.series), "both")
        self.assertEqual((out / "servo/extra").read_text(), "new\n")
        self.assertEqual((out / "stylo/style").read_text(), "old\n")

    def test_moved_crate_blocks_its_stages(self):
        last = self.pins["patches"][-1]
        self.pins["patches"].append({"name": "crate", "trees": last["trees"],
                                     "files": {"taffy": "patches/crate-taffy.patch"}})
        self.patches["patches/crate-taffy.patch"] = b"diff --git a/src/lib.rs b/src/lib.rs\n"
        self.assertEqual(self.outcomes(self.replay(self.pins, moved=["taffy"]))[-1], {
            "name": "crate", "result": "conflict",
            "files": ["taffy: taffy 0.17.0 is no longer locked"]})
        results = self.replay(self.pins)
        self.assertEqual(self.outcomes(results)[-1], {"name": "crate", "result": "clean"})
        self.assertEqual(self.write_series(self.pins, results)[0], 9)
        self.assertEqual((self.series / "patches/crate-taffy.patch").read_bytes(),
                         self.patches["patches/crate-taffy.patch"])

    def test_pinned_trees(self):
        # Every tree is present, so nothing is applied again.
        materialize(self.repos, self.pins, self.work, read=None)
        self.pins["patches"][1]["trees"]["servo"] = self.pins["patches"][0]["trees"]["stylo"]
        with self.assertRaisesRegex(ValueError, "does not apply to its own pins at near"):
            materialize(self.repos, self.pins, self.work, self.patches.__getitem__)
        with self.assertRaisesRegex(ValueError, "Missing servo revision"):
            self.replay({**self.head, "servo": "0" * 40})

    def test_changed_paths_and_toolchain(self):
        repo, pin, head = self.repos["servo"], self.pins["servo"], self.head["servo"]
        self.assertEqual(changed(repo, pin, head), {
            "added": "A", "already": "M", "clash": "M", "gone": "D", "merged": "M",
            "rust-toolchain.toml": "M"})
        self.assertEqual(changed(repo, pin, pin), {})
        self.assertEqual([toolchain(repo, revision) for revision in (pin, head)], ["1.0", "1.1"])
        git(self.sources / "servo", "rm", "-q", "rust-toolchain.toml")
        removed = commit(self.sources / "servo", "removed")
        fetch(repo, self.sources / "servo", removed)
        self.assertEqual(toolchain(repo, removed), "")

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
                {"position": 5, "name": "landed", "result": "landed", "files": ["servo"]},
                {"position": 6, "name": "fixed", "result": "resolved"},
            ],
            "series": {"stages": 2, "conflict": True},
            "overlap": {"servo": {"clash": ["same", "next"]}, "stylo": {}},
            "expectations": [{"url": "a.html", "change": "now passes", "status": "PASS",
                              "stages": ["one", "two..three"]}],
            "tests": rows,
            "inventory": {"urls": 128648, "changed": 1500},
        }
        text = render(report, ["a.html"] * 2345, 8)
        for line in (
            "| servo | `aaaaaaaaaa` | `dddddddddd` | 1,234 | 1 |",
            "| wpt | `cccccccccc` | `eeeeeeeeee` | 56 |  |",
            "The Rust toolchain moved from `1.0` to `1.1`.",
            "`taffy` 0.17.0 is no longer locked. Upstream has 0.18.0. The 3 stages that patch it "
            "were left out.",
            "3 of 8 stages apply unchanged and 1 need a three-way merge. 1 use a resolved patch. "
            "Upstream already has 1. 1 conflict with upstream. 1 more fail after them, on a file "
            "that a conflicting stage left out.",
            "| Position | Stage | Already upstream in |",
            "| 5 | landed | servo |",
            "| 3 | same | servo:clash |",
            "`series` holds the first 2 stages on the new revisions. It stops before `same`. "
            "`series/conflict` holds that stage with its conflict markers.",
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

        landed = {**report, "stages": report["stages"][3:], "series": {"stages": 4, "conflict": False}}
        self.assertIn("It stops before `landed`.\n", render(landed, [], 8))
        quiet = {**report, "toolchain": ["1.0", "1.0"], "crates": {}, "stages": [],
                 "series": {"stages": 8, "conflict": False}, "expectations": [], "tests": []}
        text = render(quiet, [], 8)
        self.assertIn("8 of 8 stages apply unchanged and 0 need a three-way merge. 0 conflict", text)
        self.assertIn("`series` holds all 8 stages on the new revisions.", text)
        for absent in ("toolchain", "no longer locked", "| Position |", "resolved", "already has",
                       "## Servo expectations", "| URL |"):
            self.assertNotIn(absent, text)


if __name__ == "__main__":
    unittest.main()
