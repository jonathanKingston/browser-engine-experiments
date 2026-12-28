from contextlib import redirect_stderr, redirect_stdout
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from parity import changes
from replay_servo import (
    CRATES, SOURCES, STYLO, build, engine_compilers, engine_variables, local_gstreamer, local_lock, locked_crate, prepare, verify,
)
from servo_results import HEADER, comparisons, encode, load_pair, main, read, render, save_pair, summary
from servo_score import DATA, PINS, REBASES, RESULTS, archived_pins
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

    def test_compare_effective_browser_settings(self):
        rows = [{"test": "/page", "status": "PASS"}]
        stages = ["base", "multiprocessdefault"]
        old = self.report("base", rows, isolated=False, process_mode="single-process", process_flag=None)
        new = self.report(stages[1], rows, isolated=False, process_mode="single-process",
                          process_flag="--single-process", multiprocess=False)
        host = save_pair(old, new, stages)["platform"]
        self.assertIs(host["multiprocess"], False)
        self.assertIs(host["isolated"], False)
        self.assertNotIn("process_flag", host)
        for settings in (dict(isolated=True, multiprocess=False), dict(isolated=False, multiprocess=True),
                         dict(isolated=False), dict(multiprocess=False)):
            with self.subTest(settings=settings), self.assertRaisesRegex(ValueError, "platforms"):
                save_pair(old, self.report(stages[1], rows, **settings), stages)

        a = self.report("base", rows, isolated=True, multiprocess=True)
        b = self.report(stages[1], rows, isolated=True, multiprocess=True,
                        process_mode="process-per-site", process_flag="--multiprocess")
        self.assertTrue(save_pair(a, b, stages)["platform"]["isolated"])
        legacy = save_pair(self.report("base", rows), self.report(stages[1], rows), stages)
        self.assertNotIn("isolated", legacy["platform"])
        self.assertNotIn("multiprocess", legacy["platform"])

    def test_read_checks_each_report_without_a_requested_mode(self):
        rows = [{"test": "/one", "status": "PASS"}]
        a = self.report("base", rows, isolated=False, multiprocess=False)
        for settings in (dict(process_mode="single-process", process_flag="--single-process"),
                         dict(process_mode="single-process", process_flag=None, multiprocess=True),
                         dict(process_mode="process-per-site", process_flag="--multiprocess"),
                         dict(process_mode="single-process"), dict(process_flag=None),
                         dict(process_mode="other", process_flag=None), dict(isolated=1), dict(multiprocess=0)):
            with self.subTest(settings=settings):
                bad = self.report("selectors", rows, **settings)
                with self.assertRaises(ValueError):
                    read([bad], "selectors")
                with self.assertRaises(ValueError):
                    save_pair(a, bad, ["base", "selectors"])
        second = self.directory / "second.json"
        for isolate in (False, True):
            data = json.loads(a.read_text())
            data["run_info"]["isolated"] = isolate
            data["results"][0]["test"] = "/two"
            second.write_text(json.dumps(data))
            if isolate:
                with self.assertRaisesRegex(ValueError, "platforms"):
                    read([a, second], "base")
            else:
                self.assertEqual(len(read([a, second], "base")[0]), 2)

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

    def test_batch_comparison_uses_the_last_measured_build(self):
        stages = [{"name": "solo"}, {"name": "first", "batch": "last"},
                  {"name": "last", "batch": "last"}, {"name": "next"}]
        self.assertEqual(list(comparisons(stages)), [
            ("base", stages[:1]), ("solo", stages[1:3]), ("last", stages[3:]),
        ])
        with self.assertRaisesRegex(ValueError, "Unfinished"):
            list(comparisons(stages[:2]))
        with self.assertRaisesRegex(ValueError, "Discontinuous"):
            list(comparisons([stages[1], stages[3]]))
        stages[1]["focused_sha256"] = "unexpected"
        with self.assertRaisesRegex(ValueError, "intermediate"):
            list(comparisons(stages))

    def test_pair_names_the_two_measured_builds(self):
        def pair(*args):
            out = io.StringIO()
            with patch("sys.argv", ["servo_results.py", "--pair", *args]), redirect_stdout(out):
                main()
            return out.getvalue()

        stages = [{"name": "solo"}, {"name": "first", "batch": "last"},
                  {"name": "last", "batch": "last"}]
        with patch.dict(PINS, patches=stages), \
                patch("servo_results.focused_stages", return_value=stages):
            self.assertEqual(pair(), "solo last\n")
            self.assertEqual(pair("solo"), "base solo\n")
            for name in ("first", "unknown"):
                with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    pair(name)

    def test_cross_base_pair_identifies_the_saved_and_replay_builds(self):
        record = {"stages": ["a", "c"], "sha256": "digest",
                  "before": {"servo": "original"}, "after": {"servo": "measured"}}
        stages = [{"name": "a", "trees": record["before"]},
                  {"name": "b", "trees": {"servo": "later"}},
                  {"name": "c", "trees": {"servo": "replayed"},
                   "recorded_sources": record, "focused_sha256": "digest"}]
        with patch.dict(PINS, patches=stages), patch("servo_results.focused_stages", return_value=stages):
            for flag, expected in (("--pair", "b c"), ("--measured-pair", "a c")):
                out, warnings = io.StringIO(), io.StringIO()
                with patch("sys.argv", ["servo_results.py", flag, "c"]), redirect_stdout(out), \
                        redirect_stderr(warnings):
                    main()
                self.assertEqual(out.getvalue().strip(), expected)
                self.assertIn("saved comparison a -> c", warnings.getvalue())
                self.assertIn("current replay b -> c", warnings.getvalue())
                self.assertIn("after servo: saved measured, replay replayed", warnings.getvalue())

    def test_focused_pair_requires_valid_record_and_standard_settings(self):
        rows = [{"test": "/case?x", "status": "PASS"}]
        raw = encode(save_pair(self.report("a", rows), self.report("c", rows), ["a", "c"]))
        path = self.directory / "pair.json.gz"
        path.write_bytes(gzip.compress(raw))
        stage = {"name": "c", "focused_sha256": hashlib.sha256(raw).hexdigest()}
        with self.assertRaisesRegex(ValueError, "stage order"):
            load_pair("b", stage, {"case?x": "PASS"}, path)
        record = {"stages": ["a", "c"], "sha256": stage["focused_sha256"],
                  "before": {"servo": "original"}, "after": {"servo": "measured"}}
        stage["recorded_sources"] = record
        load_pair("b", stage, {"case?x": "PASS"}, path)
        for key, value in (("stages", ["a", "d"]), ("sha256", "another"), ("before", {})):
            with patch.dict(record, {key: value}), self.assertRaisesRegex(ValueError, "source record"):
                load_pair("b", stage, {"case?x": "PASS"}, path)
        del stage["recorded_sources"]
        control = {**json.loads(raw), "extra_args": ["--pref=dom_webrtc_enabled=true"]}
        raw = encode(control)
        stage["focused_sha256"] = hashlib.sha256(raw).hexdigest()
        path.write_bytes(gzip.compress(raw))
        with self.assertRaisesRegex(ValueError, "nonstandard"):
            load_pair("a", stage, {"case?x": "PASS"}, path)

    def test_crash_counts_are_distinct_from_passing_urls(self):
        before = {"a": ["CRASH", []], "b": ["CRASH", []], "c": ["FAIL", []]}
        after = {"a": ["TIMEOUT", []], "b": ["FAIL", []], "c": ["CRASH", []]}
        row = summary("set", before, after, set())
        self.assertTrue(row.endswith(" | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 1 | 1 | 0 |"))

    def test_new_timeouts_and_errors_have_their_own_columns(self):
        # None of these pages passed before, so no URL or subtest column moves.
        before = {"a": ["OK", [["one", "FAIL"]]], "b": ["FAIL", []], "c": ["TIMEOUT", []], "d": ["ERROR", []],
                  "e": ["TIMEOUT", []]}
        after = {"a": ["TIMEOUT", [["one", "FAIL"]]], "b": ["ERROR", []], "c": ["TIMEOUT", []], "d": ["TIMEOUT", []],
                 "e": ["FAIL", []]}
        row = summary("set", before, after, set())
        self.assertTrue(row.endswith(" | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 1 |"), row)
        self.assertEqual(len(row.split("|")), len(HEADER[0].split("|")))

    def test_saved_series(self):
        self.assertEqual(render(), (RESULTS / "focused.md").read_text())
        previous = None
        seen = {"base"}
        sources = set(SOURCES)
        # A rebase can drop the patch of a stage that upstream made unnecessary.
        archived = {stage["name"] for rebase in REBASES for stage in archived_pins(rebase)["patches"]}
        for stage in PINS["patches"]:
            self.assertNotIn(stage["name"], seen)
            seen.add(stage["name"])
            sources.update(CRATES.keys() & stage["files"].keys())
            self.assertEqual(set(stage["trees"]), sources)
            self.assertTrue(stage["files"] or stage["name"] in archived)
            for repo, tree in stage["trees"].items():
                self.assertRegex(tree, r"^[0-9a-f]{40}$")
                if previous:
                    self.assertEqual(previous["trees"].get(repo) != tree, repo in stage["files"])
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

    def test_lock_requires_exact_packages_only_for_local_overrides(self):
        rev = PINS["stylo"]
        stylo = f'source = "git+https://github.com/servo/stylo?rev={rev}#{rev}"\n'.encode()
        prefix = stylo * len(STYLO)
        for key in CRATES:
            crate = locked_crate(key)
            with self.subTest(key=key):
                # The parts of a crate lose their source with it.
                parts = [f'\nname = "{part}"\nversion = "1.0.0"\n'.encode() for part in crate.parts]
                package = crate.header() + crate.source() + b"".join(part + crate.source() for part in parts)
                local = crate.header() + b"".join(parts)
                other = b'\nname = "example"\nversion = "1.0.0"\n' + crate.source()
                self.assertEqual(local_lock(prefix + package + other), package + other)
                self.assertEqual(local_lock(prefix + package + other, [key]), local + other)
                for invalid in (b"", package * 2, package.replace(crate.version.encode(), b"wrong"),
                                package.replace(b"checksum", b"unexpected")):
                    with self.assertRaisesRegex(ValueError, crate.package):
                        local_lock(prefix + invalid, [key])

    def test_engine_is_compiled_with_clang_on_linux(self):
        with patch("replay_servo.newest_clang", return_value="-19") as clang, \
                patch("replay_servo.platform.system", return_value="Linux") as system, \
                patch.dict(os.environ, clear=True):
            self.assertEqual(engine_compilers(), {"CC": "clang-19", "CXX": "clang++-19"})
            with patch.dict(os.environ, CC="gcc"):
                self.assertEqual(engine_compilers(), {})
            system.return_value = "Darwin"
            self.assertEqual(engine_compilers(), {})
            system.return_value, clang.return_value = "Linux", ""
            self.assertEqual(engine_compilers(), {})

    def test_engine_library_needs_the_same_patches_and_system(self):
        out = self.directory
        self.assertEqual(engine_variables(out, ["usvg"]), {})
        raw = b"library"
        library = {"tree": "patched", "system": "x86_64-Linux", "url": "https://example.org/library",
                   "sha256": hashlib.sha256(raw).hexdigest()}
        path = out / "mozjs-library" / f"{library['sha256']}.tar.gz"
        with patch("replay_servo.DATA", out), patch("replay_servo.git", return_value="patched") as tree, \
                patch("replay_servo.platform.machine", return_value="x86_64"), \
                patch("replay_servo.newest_clang", return_value=""), \
                patch("replay_servo.platform.system", return_value="Linux") as system, \
                patch("replay_servo.urlopen", side_effect=lambda url: io.BytesIO(raw)) as fetch:
            self.assertEqual(engine_variables(out, ["mozjs"]), {"MOZJS_FROM_SOURCE": "1"})
            (out / "mozjs-library.json").write_text(json.dumps(library))
            for _ in range(2):
                self.assertEqual(engine_variables(out, ["mozjs"]), {"MOZJS_ARCHIVE": str(path)})
            self.assertEqual(path.read_bytes(), raw)
            fetch.assert_called_once_with(library["url"])
            tree.return_value = "other"
            self.assertEqual(engine_variables(out, ["mozjs"]), {"MOZJS_FROM_SOURCE": "1"})
            tree.return_value, system.return_value = "patched", "Darwin"
            self.assertEqual(engine_variables(out, ["mozjs"]), {"MOZJS_FROM_SOURCE": "1"})
            system.return_value, raw = "Linux", b"changed"
            path.unlink()
            with self.assertRaisesRegex(ValueError, "hash"):
                engine_variables(out, ["mozjs"])
            self.assertFalse(path.exists())

    def test_build_uses_nested_crate_paths_and_restores_lock(self):
        out = self.directory
        (out / "servo").mkdir()
        lock = out / "servo/Cargo.lock"
        rev = PINS["stylo"]
        stylo = f'source = "git+https://github.com/servo/stylo?rev={rev}#{rev}"\n'.encode()
        keys = {"taffy": "taffy", "xml5ever": "xml5ever/xml5ever", "usvg": "usvg/crates/usvg"}
        headers = b"".join(locked_crate(k).header() for k in keys)
        original = stylo * len(STYLO) + b"".join(locked_crate(k).header() + locked_crate(k).source() for k in keys)
        lock.write_bytes(original)

        def check_build(args, **kwargs):
            self.assertIn("--locked", args)
            self.assertEqual("libwebrtc" in args[:args.index("--")], webrtc == "libwebrtc")
            self.assertEqual(kwargs["env"].get("CARGO_PROFILE_RELEASE_OPT_LEVEL"), level)
            config = (out / "stylo.toml").read_text()
            for key, directory in keys.items():
                self.assertIn(f"{key} = {{ path = {json.dumps(str(out / directory))} }}", config)
            self.assertNotIn("keyboard-types", config)
            self.assertEqual(lock.read_bytes(), headers)
            raise RuntimeError("stopped build")

        # A quick build lowers the optimization level. An optimized one leaves Servo's settings alone.
        for optimized, level, webrtc in ((False, "1", "rtc"), (True, None, "libwebrtc")):
            with patch("replay_servo.source_pins", return_value={"nested": keys}), \
                    patch("replay_servo.subprocess.run", side_effect=check_build), \
                    patch.dict("os.environ", clear=True):
                with self.assertRaisesRegex(RuntimeError, "stopped build"):
                    build(out, "nested", 1, optimized=optimized, webrtc=webrtc)
            self.assertEqual(lock.read_bytes(), original)

    def test_a_gstreamer_copy_is_only_named_during_the_build(self):
        path = self.directory / "python/servo/platform/macos.py"
        path.parent.mkdir(parents=True)
        original = 'GSTREAMER_ROOT = "/Library/Frameworks/GStreamer.framework/Versions/1.0"\nOTHER = 1\n'
        path.write_text(original)
        with local_gstreamer(self.directory, Path("/copy")):
            self.assertEqual(path.read_text(), 'GSTREAMER_ROOT = "/copy"\nOTHER = 1\n')
        self.assertEqual(path.read_text(), original)
        with local_gstreamer(self.directory, None):
            self.assertEqual(path.read_text(), original)
        path.write_text("")
        with self.assertRaisesRegex(ValueError, "GStreamer"), local_gstreamer(self.directory, Path("/copy")):
            pass

    def test_replay_refuses_markers_that_a_later_stage_removes(self):
        sources = self.directory / "sources"
        pins, base = {}, {}
        for name in ("servo", "stylo"):
            source = sources / name
            source.mkdir(parents=True)
            git(source, "init", "-q")
            (source / "file").write_text("base\n")
            git(source, "add", "file")
            git(source, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "-c", "commit.gpgsign=false", "commit", "-qm", "pin")
            pins[name] = git(source, "rev-parse", "HEAD")
            base[name] = git(source, "write-tree")
        source = sources / "servo"
        stages = []
        for name, text in (("marked", "<<<<<<< ours\nbase\n=======\nother\n>>>>>>> theirs\n"),
                           ("resolved", "other\n")):
            (source / "file").write_text(text)
            diff = self.directory / (name + ".patch")
            diff.write_text(git(source, "diff", "--") + "\n")
            git(source, "add", "file")
            trees = {**base, "servo": git(source, "write-tree")}
            stages.append(dict(name=name, trees=trees, files={"servo": diff}))
        out = self.directory / "out"
        out.mkdir()
        with patch.dict(PINS, patches=stages, **pins):
            # Retry both at the rejected stage and through the patch that removes the markers.
            for through in (None, "marked", "resolved"):
                with self.subTest(through=through):
                    with self.assertRaisesRegex(ValueError, "file:1: leftover conflict marker"):
                        prepare(out, sources, through)
                    self.assertEqual(git(out / "servo", "write-tree"), stages[0]["trees"]["servo"])

    def test_resume_with_new_dependency(self):
        repo = self.directory / "sources"
        out = self.directory / "out"
        repo.mkdir()
        out.mkdir()
        pins = {}
        trees = {}
        stages = []
        for name in ("servo", "stylo", "taffy"):
            source = repo / name
            source.mkdir()
            git(source, "init", "-q")
            path = source / "file"
            path.write_text("base\n")
            git(source, "add", "file")
            git(source, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "-c", "commit.gpgsign=false", "commit", "-qm", "pin")
            pins[name] = git(source, "rev-parse", "HEAD")
            trees[name] = git(source, "write-tree")
            if name == "servo":
                continue
            path.write_text("changed\n")
            diff = self.directory / (name + ".patch")
            diff.write_text(git(source, "diff", "--") + "\n")
            git(source, "add", "file")
            trees[name] = git(source, "write-tree")
            stages.append(dict(name=name, trees=trees.copy(), files={name: diff}))
        with patch.dict(PINS, patches=stages, **pins):
            # A bad intermediate pin for an untouched repo must fail even
            # when the last stage has the right tree again.
            invalid = self.directory / "invalid"
            invalid.mkdir()
            with patch.dict(stages[0]["trees"], servo=trees["stylo"]):
                with self.assertRaisesRegex(ValueError, "Wrong staged tree after stylo"):
                    prepare(invalid, repo)
            self.assertEqual((invalid / "taffy/file").read_text(), "base\n")
            self.assertEqual(prepare(out, repo, "stylo"), "stylo")
            self.assertFalse((out / "taffy").exists())
            self.assertEqual(prepare(out, repo), "taffy")
            self.assertEqual(prepare(out, repo), "taffy")
            (out / "taffy/file").write_text("local edit")
            with self.assertRaisesRegex(ValueError, "Unstaged"):
                prepare(out, repo)
