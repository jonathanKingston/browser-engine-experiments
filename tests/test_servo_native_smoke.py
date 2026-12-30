from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import io
from pathlib import Path
import subprocess
import sys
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


class Results(unittest.TestCase):
    def test_compares_names_without_relying_on_order(self):
        names = ("a::tests::one", "b::tests::two")
        self.assertEqual(native.checked_names(*example(*names)), list(names))
        listing, output = example("single")
        self.assertEqual(native.checked_names(listing, output.replace("; finished in 0.02s", "")), ["single"])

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


class NativeSmoke(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.dict(native.os.environ, RUSTUP_TOOLCHAIN="1.99.1"))
        self.out = Path("replay").resolve()
        self.log = io.StringIO()
        self.enterContext(redirect_stdout(self.log))
        self.commands = self.enterContext(redirect_stderr(io.StringIO()))
        self.verify = self.enterContext(mock.patch.object(native, "verify"))
        sources = self.enterContext(mock.patch.object(native, "local_sources"))
        self.context = sources.return_value
        self.config = self.out / "stylo.toml"
        self.context.__enter__.return_value = self.config
        self.enterContext(mock.patch.object(Path, "read_text", return_value='[toolchain]\nchannel = "1.99.1"'))
        self.run = self.enterContext(mock.patch.object(native.subprocess, "check_output"))

    def test_uses_complete_replay_and_each_locked_target(self):
        self.run.side_effect = ["rustc 1.99.1 (test)", "cargo 1.99.1", *example("one", "two"),
                                *example("three"), *example("four")]
        native.smoke(self.out)
        trees = native.PINS["patches"][-1]["trees"]
        checks = [mock.call(self.out / key, native.PINS[key], tree) for key, tree in trees.items()]
        self.assertEqual(self.verify.call_args_list, checks * 2)
        self.context.__exit__.assert_called_once()
        self.assertEqual(self.run.call_count, 8)
        calls = iter(self.run.call_args_list[2:])
        for target in (["--lib"], ["--test", "cue"], ["--test", "parsing"]):
            for suffix in (["--list"], ["--test-threads", "2"]):
                args, kwargs = next(calls)
                self.assertEqual(list(args[0]), ["cargo", "test", "--locked", "--config", self.config,
                                                 "-j", "2", "-p", "servo-webvtt", *target, "--",
                                                 "--color", "never", "--format", "pretty", *suffix])
                self.assertEqual(kwargs["cwd"], self.out / "servo")
                self.assertEqual(kwargs["env"]["RUSTUP_TOOLCHAIN"], "1.99.1")
                self.assertEqual(kwargs["env"]["CARGO_TARGET_DIR"], str(self.out / "native-smoke-target"))
        self.assertIn(sha256(b"one\ntwo\n").hexdigest(), self.log.getvalue())
        self.assertIn("WebVTT passed 4 tests", self.log.getvalue())
        commands = self.commands.getvalue()
        self.assertEqual(commands.count("cargo test --locked --config ../stylo.toml"), 6)
        self.assertIn("WebVTT inventory for lib\none: test\ntwo: test", commands)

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

    def test_cargo_failure_exits_lock_context_without_success(self):
        failure = subprocess.CalledProcessError(101, ["cargo"], "test tests::cue ... FAILED\n")
        self.run.side_effect = ["rustc 1.99.1", "cargo 1.99.1", *example("one"), example("tests::cue")[0], failure]
        with self.assertRaises(subprocess.CalledProcessError):
            native.smoke(self.out)
        self.context.__exit__.assert_called_once()
        self.assertIn("Failed WebVTT test tests::cue", self.log.getvalue())
        self.assertNotIn("WebVTT passed", self.log.getvalue())
