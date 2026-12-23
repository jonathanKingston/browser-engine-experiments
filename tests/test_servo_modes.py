import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))

from servo_modes import compare, read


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


if __name__ == "__main__":
    unittest.main()
