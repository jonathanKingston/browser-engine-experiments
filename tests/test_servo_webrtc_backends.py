from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_score import PINS, reference
from servo_webrtc_backends import AREAS, load


class WebrtcBackendsTests(unittest.TestCase):
    def test_saved_results_name_a_landed_stage(self):
        self.assertIn(load(*reference())["stage"], [stage["name"] for stage in PINS["patches"]])

    def test_covers_every_webrtc_area(self):
        inventory, browsers = reference()
        rows = load(inventory, browsers)["areas"]
        self.assertEqual({test.split("/")[0] for test in inventory if test.startswith("webrtc")}, set(AREAS))
        for row in rows:
            for backend in ("rtc", "libwebrtc"):
                self.assertLessEqual(row[f"priority_{backend}"], min(row["priority"], row[backend]))

    def test_leaves_out_what_the_dashboard_filters(self):
        inventory, browsers = reference()
        rows = load(inventory, browsers, lambda tests: {test: tests[test] for test in tests if test.startswith("webrtc/")})
        self.assertEqual([row["name"] for row in rows["areas"] if row["urls"]], ["webrtc"])


if __name__ == "__main__":
    unittest.main()
