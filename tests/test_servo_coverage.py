from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from servo_coverage import build, library_rows


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.saved = json.loads((ROOT / "servo/libraries/results.json").read_text())

    def test_saved_apps_keep_their_historical_denominators_and_failures(self):
        found = library_rows(self.saved)
        self.assertEqual(found["series"], "9d52e8c99d")
        self.assertNotIn("date", found)
        for browser, passed in (("patched", 278), ("base", 262), ("chromium", 344)):
            self.assertEqual(sum(row[browser]["passed"] for row in found["rows"]), passed)
            self.assertEqual(sum(row[browser]["total"] for row in found["rows"]), 344)
        self.assertEqual(found["rows"][0]["patched"]["failed"], self.saved["browsers"]["patched"]["angular"]["failed"])

    def test_controls_and_matching_inventory_are_required(self):
        for change in (lambda d: d["browsers"].pop("base"),
                       lambda d: d["browsers"]["chromium"].pop("react"),
                       lambda d: d["browsers"]["base"]["react"].update(passed=0)):
            with self.subTest(change=change):
                saved = deepcopy(self.saved)
                change(saved)
                with self.assertRaises(ValueError):
                    library_rows(saved)

    def test_invalid_counts_and_repeats_are_rejected(self):
        for passed in (-1, True, 1.5):
            saved = deepcopy(self.saved)
            saved["browsers"]["patched"]["react"]["passed"] = passed
            with self.assertRaises(ValueError):
                library_rows(saved)
        for repeat in ("0/3", "4/3", "4/4", "3/0", "invalid"):
            saved = deepcopy(self.saved)
            saved["browsers"]["patched"]["react"]["failed"]["adopted-stylesheet"] = repeat
            with self.assertRaises(ValueError):
                library_rows(saved)

    def test_plan_cannot_silently_omit_or_repeat_a_readiness_group(self):
        checklist = [{"name": "A", "checks": [{"name": "one"}]}]
        good = [{"id": "a", "group": "A"}, {"id": "proposal"}]
        found = build(checklist, good, None)
        self.assertEqual(found["domains"][0]["checks"], checklist[0]["checks"])
        self.assertEqual(found["domains"][1]["checks"], [])
        self.assertIsNone(found["libraries"])
        for bad in ([], [{"id": "a", "group": "B"}], good + [{"id": "b", "group": "A"}], good + [{"id": "a"}]):
            with self.assertRaises(ValueError):
                build(checklist, bad, None)

    def test_saved_plan_maps_every_check_and_links_to_existing_evidence(self):
        checklist = json.loads((ROOT / "servo/readiness.json").read_text())
        plan = json.loads((ROOT / "servo/coverage.json").read_text())
        found = build(checklist, plan, self.saved)
        self.assertEqual(sum(len(row["checks"]) for row in found["domains"]), sum(len(g["checks"]) for g in checklist))
        for row in found["domains"]:
            self.assertTrue((ROOT / row["link"]).is_file())
            self.assertIn(row["priority"], ("P0", "P1"))
            self.assertTrue(row["limits"] and row["next"])


if __name__ == "__main__":
    unittest.main()
