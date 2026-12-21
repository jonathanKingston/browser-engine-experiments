import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_integration import INTEGRATION, combined_pins, controls
from servo_results import comparisons
from servo_score import PINS


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.series = json.loads((INTEGRATION / "series.json").read_text())

    def test_private_batch_preserves_measured_prefix(self):
        pins = combined_pins(self.series)
        self.assertEqual(pins["patches"][:len(PINS["patches"])], PINS["patches"])
        baseline, stages = list(comparisons(pins["patches"]))[-1]
        self.assertEqual(baseline, "clampbutton")
        self.assertEqual([stage["name"] for stage in stages],
                         [item["name"] for item in self.series["patches"]])
        self.assertFalse(set(self.series["excluded"].values()) &
                         {item["commit"] for item in self.series["patches"]})
        self.assertNotIn("objectdata", {stage["name"] for stage in stages})

    def test_source_and_url_integrity(self):
        self.assertIn(b"/html/browsers/history/the-history-interface/002.html\n", controls(self.series))
        self.series["patches"][0]["sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            combined_pins(self.series)
        self.series["urls_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            controls(self.series)
