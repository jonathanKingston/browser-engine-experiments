import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import servo_fuzz as fuzz

# Stands in for servoshell. The first one started finishes its page; the others record their
# process and directory, then hang.
BROWSER = """#!/usr/bin/env python3
import os, sys, time
if "--help" in sys.argv:
    sys.exit()
here = os.path.dirname(os.path.abspath(__file__))
try:
    os.close(os.open(os.path.join(here, "first"), os.O_CREAT | os.O_EXCL))
    print("FUZZ-DONE", flush=True)
except FileExistsError:
    with open(os.path.join(here, "hung.tmp"), "w") as out:
        out.write(f"{os.getpid()} {sys.argv[sys.argv.index('--config-dir') + 1]}")
    os.rename(os.path.join(here, "hung.tmp"), os.path.join(here, "hung"))
time.sleep(60)
"""


def browser(directory, name="servoshell", text=BROWSER):
    path = Path(directory) / name
    path.write_text(text)
    path.chmod(0o755)
    return path


def fuzzer(*args, **kwargs):
    return subprocess.Popen([sys.executable, str(SCRIPTS / "servo_fuzz.py"), *map(str, args)],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, **kwargs)


class FuzzTests(unittest.TestCase):
    def test_seed_reproduces_page(self):
        for kind in fuzz.KINDS:
            pages = [fuzz.render(fuzz.Gen(7, kind).lines()) for _ in range(2)]
            self.assertEqual(*pages)

    def test_panics_share_a_signature_across_values_and_paths(self):
        logs = [f"index out of bounds: the len is {n} but the index is 8 (thread Script#1, at {root}/servo/a.rs:5)\n"
                for n, root in ((5, "/x"), (6, "/home/y"))]
        self.assertEqual(*map(fuzz.signature, logs))
        self.assertIsNone(fuzz.signature(f"{fuzz.DONE}\n"))

    def test_reduce_keeps_only_lines_that_fail(self):
        page = {"css": ["a{}", "b{}"], "body": ["<p>", "</p>"], "steps": ["one()", "bad()", "two()"]}
        self.assertEqual(fuzz.reduce(page, False, lambda html: "bad()" in html),
                         {"css": [], "body": [], "steps": ["bad()"]})

    def test_svg_and_mathml_trees_start_in_their_namespace(self):
        for kind, root in (("svg", "svg"), ("mathml", "math")):
            for seed in range(40):
                gen = fuzz.Gen(seed, kind)
                for _ in range(3):
                    self.assertRegex(next(gen.node(4)), f"^<{root} ")
        # A tree embedded in an HTML page needs the root too, and its children do not.
        gen = fuzz.Gen(1, "dom")
        self.assertTrue(all(next(gen.node(0, "math")).startswith("<math ") for _ in range(20)))
        self.assertFalse(all(next(gen.node(0, "math", "math")).startswith("<math ") for _ in range(20)))

    def test_signal_crashes_are_named_by_the_frame_that_crashed(self):
        log = ("Caught signal 11\n   0: servoshell::backtrace::print\n   1: servoshell::crash_handler::install::handler\n"
               "   2: {}\n   3: script::dom::node::Node::insert\n")
        first, second = (fuzz.signature(log.format(frame)) for frame in ("layout::flow::place", "style::matching::resolve"))
        self.assertIn("layout::flow::place", first)
        self.assertNotIn("servoshell", first)
        self.assertNotEqual(first, second)

    def test_hex_values_do_not_split_a_panic(self):
        logs = [f"attempt to deref 0x{address} (thread Script#1, at /x/servo/a.rs:5)\n" for address in ("7f3a12bc", "7f3a99de")]
        self.assertEqual(*map(fuzz.signature, logs))
        self.assertTrue(fuzz.signature(logs[0]).endswith("attempt to deref N"))

    def test_stale_layouts_are_named_by_the_element_that_moved(self):
        first, second = (fuzz.signature(f"{fuzz.DIFF} {name} e3 0,0,5,5 -> 0,0,9,9\n{fuzz.DONE}\n") for name in ("td", "mspace"))
        self.assertEqual(first, f"{fuzz.STALE} td")
        self.assertNotEqual(first, second)

    def test_a_saved_page_parses_back_to_the_lines_that_wrote_it(self):
        for kind in fuzz.KINDS:
            for relayout in (False, True):
                html = fuzz.render(fuzz.Gen(11, kind).lines(), relayout)
                page, found = fuzz.parse(html)
                self.assertEqual((fuzz.render(page, found), found), (html, relayout))

    def test_reducing_saved_pages_keeps_the_relayout_check_across_versions(self):
        page = {"css": [], "body": ["<p>keep</p>", "<hr>"], "steps": []}
        html = fuzz.render(page, True)
        marker = "/* FUZZ-RELAYOUT */"
        # Older checks wrote FUZZ-DIFF without a marker. A marked check may change its code.
        old = "\n{\n  console.log('FUZZ-DIFF ' + 'p');\n}\n"
        for check in (old, fuzz.RELAYOUT.removeprefix(marker), marker + "\n{}\n"):
            with self.subTest(check=check[:30]):
                saved, relayout = fuzz.parse(html.replace(fuzz.RELAYOUT, check))
                self.assertTrue(relayout)
                small = fuzz.reduce(saved, relayout, lambda text: "<p>keep</p>" in text and fuzz.RELAYOUT in text)
                self.assertEqual(small["body"], ["<p>keep</p>"])
                self.assertIn(marker, fuzz.render(small, relayout))

    def test_pages_that_were_compared_again_are_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            text = BROWSER.replace('print("FUZZ-DONE"', 'print("FUZZ-AGAIN\\nFUZZ-AGAIN\\nFUZZ-DONE"')
            process = fuzzer("--binary", browser(directory, text=text), "--out", Path(directory) / "out",
                             "--kinds", "dom", "--start", 3, "--count", 1, "--relayout")
            output = process.communicate(timeout=30)[0]
            self.assertIn("1\tcompared again after something loaded\tdom-3\n", output)
            self.assertIn('"again": 2', (Path(directory) / "out" / "runs.jsonl").read_text())

    def test_page_contents_do_not_select_relayout(self):
        page = {"css": [], "body": ["<p>/* FUZZ-RELAYOUT */</p>"], "steps": ["console.log('FUZZ-DIFF ')"]}
        self.assertEqual(fuzz.parse(fuzz.render(page)), (page, False))

    def test_the_log_is_read_once(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / "log"
            with log.open("w") as out:
                tail = fuzz.Tail(log)
                out.write("x" * 10000 + fuzz.DONE[:4])
                out.flush()
                self.assertEqual(len(tail.poll()), 10004)
                self.assertFalse(tail.done)
                # A marker split between two writes is still seen, and old text is not read again.
                out.write(fuzz.DONE[4:] + "\n")
                out.flush()
                self.assertEqual(tail.poll(), fuzz.DONE[4:] + "\n")
                self.assertTrue(tail.done)
                self.assertEqual(tail.poll(), "")
                tail.close()

    def test_a_relative_binary_is_not_looked_up_on_the_path(self):
        with tempfile.TemporaryDirectory() as directory:
            other = Path(directory) / "bin"
            other.mkdir()
            browser(other, text="#!/bin/sh\necho wrong > \"$(dirname \"$0\")/ran\"\n")
            browser(directory)
            (Path(directory) / "page.html").write_text("")
            run = fuzzer("--binary", "./servoshell", "--out", "out", "--replay", "page.html", cwd=directory,
                         env={**os.environ, "PATH": f"{other}{os.pathsep}{os.environ['PATH']}"})
            printed, _ = run.communicate(timeout=60)
            self.assertFalse((other / "ran").exists())
            self.assertEqual(printed, "page.html\tOK\tNone\n")

    def test_bad_options_are_refused_without_a_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            here = browser(directory)
            for options in (["--binary", Path(directory) / "missing"], ["--binary", here, "--jobs", 0],
                            ["--binary", here, "--timeout", 0], ["--binary", here, "--count", -1]):
                run = fuzzer(*options, "--out", Path(directory) / "out")
                _, errors = run.communicate(timeout=60)
                self.assertEqual(run.returncode, 2, options)
                self.assertNotIn("Traceback", errors)

    def test_a_signal_stops_the_browsers_and_keeps_the_record(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            run = fuzzer("--binary", browser(directory), "--out", directory / "out", "--kinds", "layout",
                         "--count", 3, "--jobs", 1, "--timeout", 30)
            hung = None
            try:
                end = time.monotonic() + 30
                while not (directory / "hung").exists() and time.monotonic() < end:
                    time.sleep(.05)
                hung, temporary = (directory / "hung").read_text().split(" ", 1)
                # The first page is on disk while the second still runs.
                self.assertEqual((directory / "out" / "runs.jsonl").read_text(),
                                 '{"kind": "layout", "seed": 0, "outcome": "OK", "signature": null}\n')
                run.send_signal(signal.SIGTERM)
                run.communicate(timeout=30)
                self.assertEqual(run.returncode, 128 + signal.SIGTERM)
                with self.assertRaises(ProcessLookupError):
                    os.kill(int(hung), 0)
                self.assertFalse(Path(temporary).parent.exists())
            finally:
                run.kill()
                run.communicate()
                if hung:
                    try:
                        os.kill(int(hung), signal.SIGKILL)
                    except ProcessLookupError:
                        pass


if __name__ == "__main__":
    unittest.main()
