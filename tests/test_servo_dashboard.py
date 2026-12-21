from pathlib import Path
import json
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_dashboard import build, write
from servo_score import PINS


class DashboardTests(unittest.TestCase):
    def test_saved_results_add_up(self):
        data = build()
        latest = data["runs"][-1]
        for rows in (data["areas"], data["tops"], data["modules"]):
            self.assertEqual(sum(row["urls"] for row in rows), data["totals"]["urls"])
            self.assertEqual(sum(row["latest"] for row in rows), latest["passed"])
            self.assertEqual(sum(row["ladybird"] for row in rows), data["totals"]["ladybird"])
        self.assertEqual(sum(row["nightly"] for row in data["tops"]), data["nightly"]["passed"])
        # Every pinned patch has its note and a focused pair, in order.
        self.assertEqual([p["name"] for p in data["patch_list"]], [p["name"] for p in PINS["patches"]])
        self.assertNotIn(None, [p["pair"] for p in data["patch_list"]])
        pending = [row for row in data["focused"] if row["from"] > latest["stage"]]
        self.assertEqual(data["pending"]["gains"], sum(row["gains"] for row in pending))

        with tempfile.TemporaryDirectory() as folder:
            write(Path(folder), data)
            page = (Path(folder) / "index.html").read_text()
            self.assertIn("fetch('data.json')", page)
            saved = json.loads((Path(folder) / "data.json").read_text())
            self.assertEqual(saved["runs"][-1]["passed"], latest["passed"])


if __name__ == "__main__":
    unittest.main()
