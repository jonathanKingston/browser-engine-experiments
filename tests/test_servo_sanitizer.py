import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_fuzz
import servo_sanitizer as sanitizer
from replay_servo import sanitizer_compilers

ASAN = """Loading page
=================================================================
==71==ERROR: AddressSanitizer: heap-use-after-free on address 0x502000000010 at pc 0x55 bp 0x7f sp 0x7e
READ of size 8 at 0x502000000010 thread T12 (Script#1)
    #0 0x5581 in __asan_memcpy /rustc/llvm/asan_interceptors_memintrinsics.cpp:63:3
    #1 0x5582 in read<u64> /x/lib/rustlib/src/rust/library/core/src/ptr/mod.rs:1:1
    #2 0x5583 in script::dom::node::Node::remove::h0123456789abcdef /x/servo/components/script/dom/node.rs:10:5
    #3 0x5584 in script::dom::element::Element::clear /x/servo/components/script/dom/element.rs:20:5

0x502000000010 is located 0 bytes inside of 16-byte region
freed by thread T12 (Script#1) here:
    #0 0x5585 in free /rustc/llvm/asan_malloc_linux.cpp:52:3

SUMMARY: AddressSanitizer: heap-use-after-free /x/servo/components/script/dom/node.rs:10:5 in remove
==71==ABORTING
"""
LEAK = """==9==ERROR: LeakSanitizer: detected memory leaks

Direct leak of 24 byte(s) in 1 object(s) allocated from:
    #0 0x1 in malloc /rustc/llvm/asan_malloc_linux.cpp:69:3
    #1 0x2 in hb_blob_create /x/registry/src/index-1/hb-blob.cc:5

Indirect leak of 8 byte(s) in 1 object(s) allocated from:
    #0 0x1 in malloc /rustc/llvm/asan_malloc_linux.cpp:69:3
    #1 0x3 in hb_face_create /x/registry/src/index-1/hb-face.cc:5

SUMMARY: AddressSanitizer: 32 byte(s) leaked in 2 allocation(s).
"""
LOCKS = """WARNING: ThreadSanitizer: lock-order-inversion (potential deadlock) (pid=5)
  Mutex M1 acquired here while holding mutex M0 in thread T1:
    #0 pthread_mutex_lock /rustc/llvm/sanitizer_common_interceptors.inc:4481:3 (servoshell+0x1)
    #1 <surfman::Context>::new::hfedcba9876543210 (.llvm.162636257186) /x/registry/src/index-1/surfman-0.14.0/src/context.rs:9:1 (servoshell+0x2)
"""
RACE = """WARNING: ThreadSanitizer: data race (pid=5)
  Write of size 8 at 0x7b by thread T1:
    #0 layout::flow::run /x/servo/components/layout/flow.rs:3:1 (servoshell+0x12)
"""


class SanitizerTest(unittest.TestCase):
    def save_result(self, saved, servo="servo-new", wpt="wpt-new", sanitizer_kind="asan"):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            result = directory / "sanitizer.json"
            result.write_text(json.dumps(saved))
            (directory / "runs.jsonl").write_text(json.dumps({"kind": "dom", "seed": 0}) + "\n")
            with patch.object(sanitizer, "SAVED", result), \
                    patch.object(sanitizer, "PINS", {"servo": servo, "wpt": wpt, "patches": []}), \
                    patch.object(sys, "argv", ["servo_sanitizer.py", "--stage", "base", "--sanitizer",
                                              sanitizer_kind, "--fuzz", str(directory), "--save"]), \
                    patch("builtins.print"):
                sanitizer.main()
            return json.loads(result.read_text())

    def test_saving_with_a_new_servo_pin_archives_the_complete_previous_snapshot(self):
        previous = {"servo": "servo-old", "wpt": "wpt-new", "builds": {"base-asan": {"pages": {"fuzz": 5}}},
                    "platform": {"os": "Linux", "architecture": "x86_64"}, "notes": ["partial coverage"]}
        saved = self.save_result(previous)
        self.assertEqual(saved["history"], [previous])
        self.assertEqual((saved["servo"], saved["wpt"]), ("servo-new", "wpt-new"))
        self.assertEqual(saved["builds"], {"base-asan": {"pages": {"fuzz": 1}, "kinds": {}, "reports": {}}})
        self.assertNotIn("platform", saved)

    def test_saving_with_a_new_wpt_pin_archives_the_previous_snapshot(self):
        previous = {"servo": "servo-new", "wpt": "wpt-old", "builds": {"base-tsan": {"pages": {"fuzz": 5}}}}
        saved = self.save_result(previous)
        self.assertEqual(saved["history"], [previous])
        self.assertEqual(saved["wpt"], "wpt-new")
        self.assertEqual(set(saved["builds"]), {"base-asan"})

    def test_saving_for_the_same_sources_merges_builds_and_keeps_history(self):
        previous = {"servo": "servo-new", "wpt": "wpt-new",
                    "builds": {"base-asan": {"pages": {"fuzz": 5}}, "base-tsan": {"pages": {"fuzz": 2}}},
                    "notes": ["partial coverage"],
                    "history": [{"servo": "servo-old", "wpt": "wpt-old", "builds": {}}]}
        saved = self.save_result(previous, sanitizer_kind="tsan")
        self.assertEqual(saved["builds"]["base-asan"], previous["builds"]["base-asan"])
        self.assertEqual(saved["builds"]["base-tsan"], {"pages": {"fuzz": 1}, "kinds": {}, "reports": {}})
        self.assertEqual(saved["notes"], previous["notes"])
        self.assertEqual(saved["history"], previous["history"])

    def test_saving_multiple_generations_keeps_a_flat_complete_history(self):
        oldest = {"servo": "servo-0", "wpt": "wpt-0", "builds": {}, "notes": ["original"]}
        first = {"servo": "servo-1", "wpt": "wpt-1", "builds": {"base-asan": {"pages": {"fuzz": 5}}},
                 "notes": ["first refresh"], "history": [oldest]}
        second = self.save_result(first, servo="servo-2", wpt="wpt-2")
        third = self.save_result(second, servo="servo-3", wpt="wpt-2")
        self.assertEqual(third["history"], [oldest, {k: v for k, v in first.items() if k != "history"},
                                          {k: v for k, v in second.items() if k != "history"}])
        self.assertTrue(all("history" not in snapshot for snapshot in third["history"]))
        self.assertEqual((third["servo"], third["wpt"]), ("servo-3", "wpt-2"))

    def test_the_first_save_does_not_archive_an_empty_snapshot(self):
        saved = self.save_result({})
        self.assertEqual(saved.get("history", []), [])
        self.assertEqual(set(saved["builds"]), {"base-asan"})

    def test_a_report_is_named_by_its_first_frames_in_browser_code(self):
        [report] = sanitizer.reports(ASAN)
        self.assertEqual(report["kind"], "use after free")
        self.assertEqual(len(report["frames"]), 4)  # Without the stack that freed the memory.
        self.assertEqual(sanitizer.name(report),
                         "heap-use-after-free: script::dom::node::Node::remove (components/script/dom/node.rs)"
                         " < script::dom::element::Element::clear (components/script/dom/element.rs)")

    def test_a_lock_order_report_is_named_the_same_in_every_build(self):
        [report] = sanitizer.reports(LOCKS)
        self.assertEqual((report["kind"], sanitizer.name(report)),
                         ("lock order", "lock-order-inversion (potential deadlock): "
                                        "<surfman::Context>::new (surfman-0.14.0/src/context.rs)"))

    def test_each_kind_of_report_is_recognized(self):
        self.assertEqual([(r["kind"], sanitizer.name(r)) for r in sanitizer.reports(LEAK)],
                         [("leak", "Direct leak: hb_blob_create (hb-blob.cc)"), ("leak", "Indirect leak: hb_face_create (hb-face.cc)")])
        [race] = sanitizer.reports(RACE)
        self.assertEqual((race["kind"], sanitizer.name(race)), ("data race", "data race: layout::flow::run (components/layout/flow.rs)"))
        self.assertEqual(sanitizer.reports("index out of bounds (thread Script#1, at a.rs:5)\n"), [])

    def test_the_fuzzer_buckets_on_the_report(self):
        self.assertTrue(servo_fuzz.signature(ASAN).startswith("heap-use-after-free: script::"))

    def test_only_the_target_is_instrumented_and_the_newest_clang_is_used(self):
        with tempfile.TemporaryDirectory() as directory:
            bin = Path(directory) / "bin"
            bin.mkdir()
            for compiler in ("clang", "clang++", "clang-19", "clang++-19", "clang-20", "clang++-20", "clang-21"):
                (bin / compiler).write_text(
                    f'#!/bin/bash\n[ "$1" = -print-resource-dir ] && echo /llvm/{compiler}/lib/clang/20 ||'
                    f' echo {compiler} "$@"\n')
                (bin / compiler).chmod(0o755)
            with patch.dict(os.environ, PATH=f"{bin}:/usr/bin:/bin", clear=True), \
                    patch("shutil.which", lambda name: str(bin / name) if (bin / name).exists() else None):
                compilers = sanitizer_compilers(Path(directory), "x86_64-unknown-linux-gnu")
                shown = [subprocess.check_output([compilers["CC_x86_64_unknown_linux_gnu"], "-g", "-fsanitize=address", "a b"],
                                                 env={**os.environ, "OUT_DIR": out}, text=True)
                         for out in ("/t/release/build/x/out", "/t/x86_64-unknown-linux-gnu/release/build/x/out")]
        self.assertEqual((Path(compilers["CLANG_PATH"]).name, compilers["LIBCLANG_PATH"]),
                         ("clang-20", "/llvm/clang-20/lib"))
        # clang-21 has no C++ compiler beside it.
        self.assertEqual(shown, ["clang-20 -g a b\n", "clang-20 -g -fsanitize=address a b\n"])

    def test_bindgen_overrides_do_not_change_the_native_sanitizer_compilers(self):
        with tempfile.TemporaryDirectory() as directory:
            bin = Path(directory) / "bin"
            bin.mkdir()
            for compiler in ("clang-23", "clang++-23", "clang-bindings"):
                resources = "/binding/lib/clang/21" if compiler == "clang-bindings" else "/native/lib/clang/23"
                (bin / compiler).write_text(
                    f'#!/bin/bash\n[ "$1" = -print-resource-dir ] && echo {resources} ||'
                    f' echo {compiler} "$@"\n')
                (bin / compiler).chmod(0o755)
            binding = str(bin / "clang-bindings")
            cases = [({"CLANG_PATH": binding, "LIBCLANG_PATH": "/caller/lib"}, binding, "/caller/lib"),
                     ({"CLANG_PATH": binding}, binding, "/binding/lib"),
                     ({"LIBCLANG_PATH": "/caller/lib"}, str(bin / "clang-23"), "/caller/lib")]
            for overrides, expected_compiler, expected_library in cases:
                with self.subTest(overrides=overrides), \
                        patch.dict(os.environ, {"PATH": f"{bin}:/usr/bin:/bin", **overrides}, clear=True), \
                        patch("shutil.which", lambda name: str(bin / name) if (bin / name).exists() else None):
                    compilers = sanitizer_compilers(Path(directory), "aarch64-apple-darwin")
                    self.assertEqual((compilers["CLANG_PATH"], compilers["LIBCLANG_PATH"]),
                                     (expected_compiler, expected_library))
                    for variable, compiler in (("CC", "clang-23"), ("CXX", "clang++-23")):
                        shown = [subprocess.check_output(
                            [compilers[f"{variable}_aarch64_apple_darwin"], "-g", "-fsanitize=thread", "a b"],
                            env={**os.environ, "OUT_DIR": out}, text=True)
                            for out in ("/t/release/build/x/out", "/t/aarch64-apple-darwin/release/build/x/out")]
                        self.assertEqual(shown, [f"{compiler} -g a b\n", f"{compiler} -g -fsanitize=thread a b\n"])

    def test_the_fuzzer_waits_for_the_whole_report(self):
        with tempfile.TemporaryDirectory() as directory:
            first, rest = ASAN.split("    #2 ")
            browser = Path(directory) / "browser"
            # The page finishes on another thread before the sanitizer has printed its stack.
            browser.write_text(f"#!/bin/bash\ncat <<'E'\n{first}{servo_fuzz.DONE}\nE\nsleep .5\ncat <<'E'\n    #2 {rest}E\nexit 1\n")
            browser.chmod(0o755)
            outcome, signature, _ = servo_fuzz.run(browser, "", 10)
        self.assertEqual(outcome, "PANIC")
        self.assertIn("script::dom::node::Node::remove", signature)

    def test_the_callers_options_win(self):
        options = sanitizer.environment({"ASAN_OPTIONS": "detect_leaks=1"})["ASAN_OPTIONS"].split(":")
        self.assertLess(options.index("detect_leaks=0"), options.index("detect_leaks=1"))

    def test_the_page_lists_take_crash_tests_and_one_bad_page_of_each_directory(self):
        rows = {"a/crashtests/x.html": ["PASS"], "a/y-crash.html": ["TIMEOUT"], "a/b/1.html": ["TIMEOUT"],
                "a/b/2.html": ["CRASH"], "a/b/3.html": ["OK"], "c/4.html": ["TIMEOUT"]}
        lists = sanitizer.choose(rows)
        self.assertEqual(lists["crash"], ["a/crashtests/x.html", "a/y-crash.html"])
        self.assertEqual([page[:4] for page in lists["timeout"]], ["a/b/", "c/4."])

    def test_pages_of_both_runs_count_once_for_each_report(self):
        with tempfile.TemporaryDirectory() as directory:
            fuzz = Path(directory)
            (fuzz / "runs.jsonl").write_text("".join(
                json.dumps({"kind": "layout", "seed": seed}) + "\n" for seed in range(3)))
            (fuzz / "layout-1.log").write_text(ASAN)
            raw = fuzz / "wpt.raw"
            # The report belongs to the page that runs when it begins, even if the page ends first.
            begun, *stack = ({"action": "process_output", "process": 71, "data": line}
                             for line in ASAN.splitlines()[2:])
            events = [{"action": "test_start", "test": "/a.html"}, {"action": "test_end", "test": "/a.html"},
                      {"action": "test_start", "test": "/b.html"},
                      begun, {"action": "test_end", "test": "/b.html"}, *stack,
                      {"action": "test_start", "test": "/c.html"}, {"action": "test_end", "test": "/c.html"}]
            raw.write_text("".join(json.dumps(event) + "\n" for event in events))
            pages, found = sanitizer.count([("fuzz", sanitizer.fuzz_logs(fuzz)), ("wpt", sanitizer.wpt_logs(raw))])
        self.assertEqual(pages, {"fuzz": 3, "wpt": 3})
        [(title, report)] = found.items()
        self.assertIn("script::dom::node::Node::remove", title)
        self.assertEqual(report, {"kind": "use after free", "pages": ["layout-1", "/b.html"]})


if __name__ == "__main__":
    unittest.main()
