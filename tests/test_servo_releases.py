from datetime import date
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_releases import nightly_counts


class ReleaseTests(unittest.TestCase):
    def test_counts_days_and_skips_other_tags(self):
        tags = {"2026-01-01", "2026-12-20", "2026-12-22", "2026-12-23", "2026-12-21-old", "v0.9.0-rc1"}
        found = nightly_counts(tags, date(2026, 12, 22))
        # The later nightly is outside every window, and the renamed one is not a day.
        self.assertEqual(found["built"], {"30": 2, "90": 2, "365": 3})
        self.assertEqual((found["first"], found["total"]), ("2026-01-01", 4))
        self.assertEqual(len(found["missing"]), 362)
        self.assertIn("2026-12-21", found["missing"])


if __name__ == "__main__":
    unittest.main()
