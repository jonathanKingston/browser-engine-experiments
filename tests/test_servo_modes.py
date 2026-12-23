import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

from servo_modes import PAGES, compare, load, read, record


class ServoModesTest(unittest.TestCase):
    def test_only_results_that_never_agree_are_differences(self):
        a, b, c = ("/a", None, 0), ("/a", "x", 1), ("/a", "y", 1)
        single = [{a: "OK", b: "PASS", c: "PASS"}, {a: "OK", b: "PASS", c: "FAIL"}]
        multi = [{a: "OK", b: "FAIL", c: "FAIL"}, {a: "OK", c: "FAIL"}]
        different, unstable = compare(single, multi)
        self.assertEqual(different, [(*b, ["PASS", "PASS"], ["FAIL", None])])
        self.assertEqual(unstable, [(*c, ["PASS", "FAIL"], ["FAIL", "FAIL"])])

    def test_runs_need_the_same_pages(self):
        with self.assertRaisesRegex(ValueError, "different pages"):
            compare([{("/a", None, 0): "PASS"}], [{("/b", None, 0): "PASS"}])

    def test_reports_say_their_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            path.write_text(json.dumps({
                "run_info": {"browser_version": "base", "multiprocess": True},
                "results": [{"test": "/a", "status": "OK", "subtests": [
                    {"name": "x", "status": "PASS"}, {"name": "x", "status": "FAIL"}]}]}))
            found, _ = read(path, True)
            self.assertEqual(found["/a", "x", 1], "PASS")
            self.assertEqual(found["/a", "x", 2], "FAIL")
            with self.assertRaisesRegex(ValueError, "was a multiprocess run"):
                read(path, False)

    def test_a_saved_check_needs_its_pages_and_the_tab_test(self):
        build = {"browser_version": "last", "revision": "wpt", "os": "linux"}
        single = [{("/a", None, 0): "PASS"}]
        tabs = {"build": "last", "modes": ["single", "multi"], "cases": {"x": {}, "y": {}},
                "all_cases": ["x", "y"], "known": ["x"], "wrong": []}
        saved = record("wide", build, [2, 2], single, [("/a", None, 0, ["PASS"], ["FAIL"])], [], tabs)
        self.assertEqual([saved[key] for key in ("stage", "pages", "results", "varies")], ["last", 1, 1, 0])
        self.assertEqual(len(saved["differs"]), 1)
        self.assertEqual(saved["tabs"], {"cases": 2, "known": ["x"], "wrong": []})
        with self.assertRaisesRegex(ValueError, "exactly the pages"):
            record("batch", build, [2, 2], single, [], [], tabs)
        batch = [{(page, None, 0): "PASS" for page in PAGES.read_text().split()}]
        self.assertEqual(record("batch", build, [2, 2], batch, [], [], tabs)["pages"], len(batch[0]))
        for change, message in (({"build": "other"}, "ran on other"), ({"modes": ["multi"]}, "both modes"),
                                ({"cases": {"x": {}}}, "all its cases")):
            with self.assertRaisesRegex(ValueError, message):
                record("wide", build, [2, 2], single, [], [], {**tabs, **change})

    def test_the_newest_check_follows_the_series(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            self.assertEqual(load(directory, ["a", "b"]), {})
            for name in ("wide-a", "batch-b", "batch-a", "batch-dropped"):
                (directory / f"{name}.json").write_text(json.dumps({"stage": name.split("-")[1]}))
            self.assertEqual(load(directory, ["a", "b"]),
                             {"wide": {"stage": "a", "number": 1}, "batch": {"stage": "b", "number": 2}})


if __name__ == "__main__":
    unittest.main()
