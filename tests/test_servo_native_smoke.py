from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import io
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_native_smoke as native


def example(*names):
    count = len(names)
    size = f"{count} test" + ("" if count == 1 else "s")
    listing = "".join(f"{name}: test\n" for name in names) + f"\n{size}, 0 benchmarks\n"
    rows = "".join(f"test {name} ... ok\n" for name in reversed(names))
    result = (f"\nrunning {size}\n{rows}\ntest result: ok. {count} passed; 0 failed; "
              "0 ignored; 0 measured; 0 filtered out; finished in 0.02s\n\n")
    return listing, result


def with_benchmark():
    listing, output = example("style", "bench::insert")
    listing = listing.replace("bench::insert: test", "bench::insert: benchmark")
    return listing.replace("2 tests, 0 benchmarks", "1 test, 1 benchmark"), output


def after_selectors():
    """Successful list and run outputs shared by the full runner fixtures."""
    return [*example("five"), *example("six"), *example("tests::conformance"), *with_benchmark(),
            *example("derive"), *example("xpath"), *example("url"), *example("base"), *example("profile"),
            *example("supported"), *example("tokens"), *example("colors"), *example("pixels"),
            *example("scroll"), *example("multipart"), *example("query"), *example("item"),
            *example("trim"), *example("indexeddb::test::test_as_singleton")]


class Results(unittest.TestCase):
    def test_requires_benchmarks_to_run_without_counting_them_as_unit_tests(self):
        listing, output = with_benchmark()
        self.assertEqual(native.checked_names(listing, output), ["style"])
        for pair in ((listing.replace("1 test, 1 benchmark", "2 tests, 0 benchmarks"), output),
                     (listing.replace("bench::insert", "style"), output),
                     (listing, example("style")[1]),
                     (listing, output.replace("bench::insert", "bench::other")),
                     (listing, output.replace("bench::insert ... ok", "bench::insert ... FAILED")),
                     (listing, output.replace("0 measured", "1 measured"))):
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                native.checked_names(*pair)

    def test_reports_failed_and_missing_benchmarks(self):
        listing, output = with_benchmark()
        row = "test bench::insert ... ok"
        for expected, result in (("FAILED", output.replace(row, "test bench::insert ... FAILED")),
                                 ("missing result for", output.replace(row, ""))):
            with redirect_stdout(io.StringIO()) as log:
                native.report_failure("style_tests/lib", listing, result)
            self.assertIn(f"style_tests/lib {expected} bench::insert", log.getvalue())

    def test_compares_names_without_relying_on_order(self):
        names = ("a::tests::one", "b::tests::two")
        self.assertEqual(native.checked_names(*example(*names)), list(names))
        listing, output = example("single")
        self.assertEqual(native.checked_names(listing, output.replace("; finished in 0.02s", "")), ["single"])

    def test_expected_panic_annotation_does_not_change_the_id(self):
        listing, output = example("tests::empty")
        output = output.replace(" ... ok", " - should panic ... ok")
        self.assertEqual(native.checked_names(listing, output), ["tests::empty"])
        for changed in (output.replace("should panic", "unknown"), output.replace("... ok", "... FAILED")):
            with self.assertRaises(ValueError):
                native.checked_names(listing, changed)

    def test_requires_unique_tests_and_complete_output(self):
        listing, output = example("first", "second")
        for pair in (example(), example("same", "same"), (listing, ""), (listing * 2, output),
                     (listing.replace("2 tests", "3 tests"), output), (listing, output * 2),
                     (listing, output.replace("second", "first")), (listing, output.replace("first", "other")),
                     (listing, output.replace("2 passed", "1 passed")), (listing, output.replace("ok", "FAILED")),
                     (listing, output.replace("0 ignored", "1 ignored")),
                     (listing, output.replace("0 filtered", "1 filtered"))):
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                native.checked_names(*pair)


class StyleFixture(unittest.TestCase):
    def setUp(self):
        self.engine = Path(self.enterContext(TemporaryDirectory()))
        self.path = self.engine / "tests/unit/style/stylist.rs"
        self.path.parent.mkdir(parents=True)
        self.original = b"            prefers_color_scheme: PrefersColorScheme::Light,\n"
        self.enterContext(mock.patch.object(native, "OLD_STYLIST", sha256(self.original).hexdigest()))

    def test_restores_the_mock_on_success_and_failure(self):
        field = b"            page_color_scheme: style::values::specified::color::ColorSchemeFlags::empty(),\n"
        expected = self.original + field
        self.path.write_bytes(self.original)
        with redirect_stdout(io.StringIO()) as log, native.style_fixture(self.engine):
            self.assertEqual(self.path.read_bytes(), expected)
        self.assertIn(sha256(expected).hexdigest(), log.getvalue())
        self.assertEqual(self.path.read_bytes(), self.original)
        with self.assertRaisesRegex(RuntimeError, "compile"), redirect_stdout(io.StringIO()):
            with native.style_fixture(self.engine):
                self.assertEqual(self.path.read_bytes(), expected)
                raise RuntimeError("compile")
        self.assertEqual(self.path.read_bytes(), self.original)

    def test_other_sources_run_intact(self):
        changed = self.original + b"            page_color_scheme: Default::default(),\n"
        self.path.write_bytes(changed)
        with native.style_fixture(self.engine):
            self.assertEqual(self.path.read_bytes(), changed)
        self.assertEqual(self.path.read_bytes(), changed)


class NativeSmoke(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.dict(native.os.environ, RUSTUP_TOOLCHAIN="1.99.1"))
        self.out = Path("replay").resolve()
        self.log = io.StringIO()
        self.enterContext(redirect_stdout(self.log))
        self.commands = self.enterContext(redirect_stderr(io.StringIO()))
        self.style = self.enterContext(mock.patch.object(native, "style_fixture"))
        self.verify = self.enterContext(mock.patch.object(native, "verify"))
        sources = self.enterContext(mock.patch.object(native, "local_sources"))
        self.context = sources.return_value
        self.config = self.out / "stylo.toml"
        self.context.__enter__.return_value = self.config
        self.enterContext(mock.patch.object(Path, "read_text", return_value='[toolchain]\nchannel = "1.99.1"'))
        self.run = self.enterContext(mock.patch.object(native.subprocess, "check_output"))

    def test_uses_complete_replay_and_each_locked_target(self):
        self.run.side_effect = ["rustc 1.99.1 (test)", "cargo 1.99.1", *example("one", "two"),
                                *example("three"), *example("four"), *example("one"), *after_selectors()]
        native.main(["--out", str(self.out)])
        trees = native.PINS["patches"][-1]["trees"]
        checks = [mock.call(self.out / key, native.PINS[key], tree) for key, tree in trees.items()]
        self.assertEqual(self.verify.call_args_list, checks * 2)
        self.context.__exit__.assert_called_once()
        self.style.assert_called_once_with(self.out / "servo")
        self.assertEqual(self.run.call_count, 48)
        calls = iter(self.run.call_args_list[2:])
        for package, target in (("servo-webvtt", ["--lib"]), ("servo-webvtt", ["--test", "cue"]),
                                ("servo-webvtt", ["--test", "parsing"]), ("selectors", ["--lib"]),
                                ("servo-config", ["--lib"]), ("servo-dom-struct", ["--lib"]),
                                ("vedro-sqlite", ["--lib"]), ("style_tests", ["--lib"]),
                                ("servo-deny-public-fields", ["--lib"]), ("servo-xpath", ["--lib"]),
                                ("servo-url", ["--test", "main"]), ("servo-base", ["--lib"]),
                                ("profile_tests", ["--lib"]),
                                ("servo-hyper-serde", ["--test", "supported"]),
                                ("servo-hyper-serde", ["--test", "tokens"]),
                                ("servo-pixels", ["--lib"]), ("servo-pixels", ["--test", "pixels"]),
                                ("servo-paint-api", ["--test", "scroll_tree"]),
                                ("servo-net-traits", ["--test", "multipart_image"]),
                                ("servo-net-traits", ["--test", "no_vary_search"]),
                                ("servo-net-traits", ["--test", "structured_field"]),
                                ("servo-net-traits", ["--test", "whitespace"]),
                                ("servo-storage-traits", ["--lib"])):
            for suffix in (["--list"], ["--test-threads", "2"]):
                args, kwargs = next(calls)
                self.assertEqual(list(args[0]), ["cargo", "test", "--locked", "--config", self.config,
                                                 "-j", "2", "-p", package, *target, "--",
                                                 "--color", "never", "--format", "pretty", *suffix])
                self.assertEqual(kwargs["cwd"], self.out / "servo")
                self.assertEqual(kwargs["env"]["RUSTUP_TOOLCHAIN"], "1.99.1")
                self.assertEqual(kwargs["env"]["CARGO_TARGET_DIR"], str(self.out / "native-smoke-target"))
        self.assertIn(sha256(b"one\ntwo\n").hexdigest(), self.log.getvalue())
        self.assertIn("servo-webvtt/lib 2 passed", self.log.getvalue())
        self.assertIn("selectors/lib 1 passed", self.log.getvalue())
        self.assertIn("vedro-sqlite/lib 1 passed", self.log.getvalue())
        test_hash = sha256(b"style\n").hexdigest()
        bench_hash = sha256(b"bench::insert\n").hexdigest()
        self.assertIn(f"style_tests/lib 1 passed, test IDs SHA-256 {test_hash}", self.log.getvalue())
        self.assertIn(f"style_tests/lib ran 1 benchmark once in test mode, SHA-256 {bench_hash}", self.log.getvalue())
        self.assertIn("servo-deny-public-fields/lib 1 passed", self.log.getvalue())
        self.assertIn("servo-xpath/lib 1 passed", self.log.getvalue())
        self.assertIn("servo-url/main 1 passed", self.log.getvalue())
        self.assertIn("servo-base/lib 1 passed", self.log.getvalue())
        self.assertIn("profile_tests/lib 1 passed", self.log.getvalue())
        self.assertIn("servo-hyper-serde/supported 1 passed", self.log.getvalue())
        self.assertIn("servo-hyper-serde/tokens 1 passed", self.log.getvalue())
        self.assertIn("servo-pixels/lib 1 passed", self.log.getvalue())
        self.assertIn("servo-pixels/pixels 1 passed", self.log.getvalue())
        self.assertIn("servo-paint-api/scroll_tree 1 passed", self.log.getvalue())
        for target in ("multipart_image", "no_vary_search", "structured_field", "whitespace"):
            self.assertIn(f"servo-net-traits/{target} 1 passed", self.log.getvalue())
        self.assertIn("servo-storage-traits/lib 1 passed", self.log.getvalue())
        self.assertIn("Passed 24 native tests across 23 targets", self.log.getvalue())
        commands = self.commands.getvalue()
        self.assertEqual(commands.count("cargo test --locked --config ../stylo.toml"), 46)
        self.assertIn("Native inventory for servo-webvtt/lib\none: test\ntwo: test", commands)

    def test_cli_groups_cover_the_targets_once_in_order(self):
        core = example("ordinary") * 17
        extra = example("ordinary") * 6
        self.run.side_effect = ["rustc 1.99.1", "cargo 1.99.1", *core,
                                "rustc 1.99.1", "cargo 1.99.1", *extra]
        for group in ("core", "scroll-data"):
            native.main(["--out", str(self.out), "--group", group])
        inventory = [line.removeprefix("Native inventory for ") for line in self.commands.getvalue().splitlines()
                     if line.startswith("Native inventory for ")]
        self.assertEqual(inventory, ["/".join(pair) for pair in native.TARGETS])
        self.assertIn("Passed 17 native tests across 17 targets", self.log.getvalue())
        self.assertIn("Passed 6 native tests across 6 targets", self.log.getvalue())
        self.assertEqual(self.verify.call_count, len(native.PINS["patches"][-1]["trees"]) * 4)

    def test_wrong_tree_stops_before_build(self):
        self.verify.side_effect = ValueError("wrong tree")
        with self.assertRaisesRegex(ValueError, "wrong tree"):
            native.smoke(self.out)
        self.run.assert_not_called()

    def test_wrong_toolchain_stops_before_lock_adjustment(self):
        self.run.return_value = "rustc 1.98.0"
        with self.assertRaisesRegex(ValueError, "Expected Rust"):
            native.smoke(self.out)
        self.context.__enter__.assert_not_called()

    def test_explicit_toolchain_mismatch_stops_before_rustup(self):
        with mock.patch.dict(native.os.environ, RUSTUP_TOOLCHAIN="1.98.0"), self.assertRaises(ValueError):
            native.smoke(self.out)
        self.run.assert_not_called()

    def test_cargo_failure_keeps_other_targets_and_restores_the_lock(self):
        output = "test tests::cue - should panic ... FAILED\ncaptured text\n"
        failure = subprocess.CalledProcessError(101, ["cargo"], output)
        self.run.side_effect = ["rustc 1.99.1", "cargo 1.99.1", *example("one"), example("tests::cue")[0], failure,
                                *example("three"), subprocess.CalledProcessError(1, ["cargo"]),
                                *after_selectors()]
        with self.assertRaises(subprocess.CalledProcessError) as caught:
            native.smoke(self.out)
        self.assertIs(caught.exception, failure)
        self.context.__exit__.assert_called_once()
        self.assertEqual(self.verify.call_count, len(native.PINS["patches"][-1]["trees"]) * 2)
        log = self.log.getvalue()
        self.assertIn("servo-webvtt/cue FAILED tests::cue", log)
        self.assertNotIn("captured text", log)
        self.assertIn("selectors/lib failed: cargo exited 1", log)
        self.assertIn("servo-dom-struct/lib 1 passed", log)
        self.assertIn("style_tests/lib 1 passed", log)
        self.assertIn("servo-xpath/lib 1 passed", log)
        self.assertIn("profile_tests/lib 1 passed", log)
        self.assertIn("servo-pixels/pixels 1 passed", log)
        self.assertIn("servo-storage-traits/lib 1 passed", log)
        self.assertNotIn("native tests across", log)

    def test_last_target_build_failure_prevents_a_pass_summary(self):
        previous = example("earlier") * (len(native.TARGETS) - 1)
        failure = subprocess.CalledProcessError(101, ["cargo"])
        self.run.side_effect = ["rustc 1.99.1", "cargo 1.99.1", *previous, failure]
        with self.assertRaises(subprocess.CalledProcessError) as caught:
            native.smoke(self.out)
        self.assertIs(caught.exception, failure)
        log = self.log.getvalue()
        self.assertIn("/".join(native.TARGETS[-2]) + " 1 passed", log)
        self.assertIn("/".join(native.TARGETS[-1]) + " failed: cargo exited 101", log)
        self.assertNotIn("native tests across", log)

    def test_target_mismatch_and_ignored_tests_are_not_successes(self):
        listing, output = example("missing", "skipped")
        changed = output.replace("missing", "extra").replace("skipped ... ok", "skipped ... ignored")
        self.run.side_effect = ["rustc 1.99.1", "cargo 1.99.1", *example("one"), *example("two"),
                                *example("three"), listing, changed, *after_selectors()]
        with self.assertRaises(ValueError):
            native.smoke(self.out)
        log = self.log.getvalue()
        self.assertIn("selectors/lib unexpected or repeated test extra", log)
        self.assertIn("selectors/lib missing result for missing", log)
        self.assertIn("selectors/lib ignored skipped", log)
        self.assertIn("servo-dom-struct/lib 1 passed", log)
        self.assertIn("style_tests/lib 1 passed", log)
        self.assertIn("servo-xpath/lib 1 passed", log)
        self.assertIn("profile_tests/lib 1 passed", log)
        self.assertIn("servo-pixels/pixels 1 passed", log)
        self.assertIn("servo-storage-traits/lib 1 passed", log)
        self.assertNotIn("native tests across", log)
