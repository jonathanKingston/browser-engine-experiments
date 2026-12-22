from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_fuzz as fuzz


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


if __name__ == "__main__":
    unittest.main()
