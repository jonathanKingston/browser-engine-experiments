from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_media import AREAS, counts, load
from servo_score import PINS, reference


class MediaTests(unittest.TestCase):
    def test_counts_each_backend_and_shared_pages(self):
        first, second = f"{AREAS[0]}/a.html", "webvtt/b.html"
        data = {"wpt": PINS["wpt"], "dummy": {first: "FAIL", second: "PASS"},
                "gstreamer": {first: "PASS", second: "CRASH"}}
        browsers = {"chrome": {first, second}, "safari": {first}}
        rows = {row["name"]: row for row in counts(data, {first: "", second: ""}, browsers)}
        self.assertEqual(rows[AREAS[0]], {"name": AREAS[0], "urls": 1, "priority": 1, "dummy": 0, "gstreamer": 1,
                                          "priority_dummy": 0, "priority_gstreamer": 1})
        self.assertEqual(rows["webvtt"], {"name": "webvtt", "urls": 1, "priority": 0, "dummy": 1, "gstreamer": 0,
                                          "priority_dummy": 0, "priority_gstreamer": 0})

    def test_rejects_backends_with_different_pages(self):
        test = "webvtt/a.html"
        data = {"wpt": PINS["wpt"], "dummy": {test: "PASS"}, "gstreamer": {}}
        with self.assertRaises(ValueError):
            counts(data, {test: ""}, {"chrome": set(), "safari": set()})

    def test_saved_results_name_a_landed_stage(self):
        self.assertIn(load(*reference())["stage"], [stage["name"] for stage in PINS["patches"]])


if __name__ == "__main__":
    unittest.main()
