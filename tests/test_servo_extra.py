import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_extra
import servo_extra_results as results


def page(url, status="OK", *subs):
    return {"test": url, "status": status,
            "subtests": [{"name": f"t{i}", "status": s} for i, s in enumerate(subs)]}


class ExtraSuiteTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def report(self, name, *pages):
        path = self.root / name
        path.write_text(json.dumps({"results": pages}))
        return path

    def test_groups_folders_and_webgpu_queries(self):
        self.assertEqual(results.group("/_webgl/conformance2/textures/misc/a.html"),
                         "conformance2/textures")
        self.assertEqual(
            results.group("/_webgpu/webgpu/cts.https.html?q=webgpu:api,validation,buffer:*"),
            "api,validation")

    def test_webgpu_sample_is_fixed_and_covers_every_group(self):
        names = [f"?q=webgpu:api,operation,a:t{n}:*" for n in range(9)] + ["?q=webgpu:util,texture,b:t:*", "?q=webgpu:examples:a:*"]
        html = self.root / "cts.https.html"
        texts = ["\n".join(f"<meta name=variant content='{n}'>" for n in order)
                 for order in (names, names[::-1])]
        picks = []
        for text in texts:
            html.write_text(text)
            picks.append(servo_extra.sample(html, 2))
        self.assertEqual(picks[0], picks[1])
        self.assertEqual([results.group(url) for url in picks[0]],
                         ["api,operation", "api,operation", "util,texture"])
        self.assertTrue(picks[0][0].startswith("/_webgpu/webgpu/cts.https.html?q=webgpu:"))

    def test_workers_can_import_the_script_beside_wpt_setup(self):
        (self.root / "setup.py").write_text("raise ImportError('WPT setup')")
        path = [str(self.root), str(Path(servo_extra.__file__).parent)]
        subprocess.run([sys.executable, "-c", f"import sys; sys.path[:0] = {path}; import servo_extra"],
                       check=True)

    def test_a_page_without_assertions_does_not_pass(self):
        self.assertEqual([r[0] for r in results.parse("OK 0/0;OK 2/2;OK 1/2;TIMEOUT 2/2")],
                         [False, True, False, False])

    def test_repeats_separate_mixed_pages_from_changes(self):
        a, b, c = "/_webgl/conformance/x/a.html", "/_webgl/conformance/x/b.html", "/_webgl/deqp/y/c.html"
        before = self.report("base", page(a, "OK", "FAIL"), page(b, "OK", "PASS"), page(c, "CRASH"))
        after = self.report("after", page(a, "OK", "PASS"), page(b, "TIMEOUT", "PASS"),
                            page(c, "OK", "PASS"))
        again = self.report("again", page(c, "CRASH"))
        saved = self.root / "saved.tsv.gz"
        results.save(saved, {"base": [[before]], "after": [[after], [again]]})
        rows = results.load(saved)
        self.assertEqual(rows[2]["after"], "OK 1/1;CRASH 0/0")
        self.assertEqual(results.changed(rows, "base", "after"), ([a], [b], [c]))
        text = results.table(rows, ["base", "after"])
        self.assertIn("| `conformance/x` | 2 | 1 | 1 (1 timed out) |", text)
        self.assertIn("| **All pages** | 3 | 1 (1 crashed) | 2 (1 timed out) |", text)
        self.assertIn("| **Assertions** | | 1 / 2 | 3 / 3 |", text)

    def test_rejects_different_pages_and_duplicates(self):
        one = self.report("one", page("/_webgl/a/b/c.html", "OK", "PASS"))
        two = self.report("two", page("/_webgl/a/b/d.html", "OK", "PASS"))
        with self.assertRaisesRegex(ValueError, "different pages"):
            results.save(self.root / "x", {"a": [[one]], "b": [[two]]})
        with self.assertRaisesRegex(ValueError, "the full run lacks"):
            results.save(self.root / "x", {"a": [[one], [two]]})
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            results.read([one, one])

    def test_driver_wrapper_keeps_the_requested_port(self):
        driver = self.root / "a driver"
        driver.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
        driver.chmod(0o755)
        wrapper = servo_extra.driver_wrapper(driver, self.root / "wrapper")
        output = subprocess.check_output(
            [wrapper, "--port=9", "--ignore-explicit-port", "--url-base=/ x"], text=True)
        self.assertEqual(output.splitlines(), ["--port=9", "--url-base=/ x"])


if __name__ == "__main__":
    unittest.main()
