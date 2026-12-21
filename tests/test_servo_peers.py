import csv
import io
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_peers import COMBINATIONS, OUT, only, peer_sets, render
from servo_score import local_runs, reference


class ServoPeerTests(unittest.TestCase):
    def test_saved_report(self):
        servo, browsers = reference()
        agreed, everyone = peer_sets(browsers)
        self.assertEqual((len(agreed), len(everyone)), (109684, 92701))
        # The four disjoint combinations cover every URL two peers pass.
        self.assertEqual(sum(len(only(browsers, peers, set(servo))) for peers in COMBINATIONS), len(agreed))

        runs = [(entry["stage"], {test: row[0] for test, row in rows.items()})
                for entry, _, rows in local_runs()]
        files = render(servo, browsers, runs)
        for name, data in files.items():
            self.assertEqual(data, (OUT / name).read_text())
        gaps = list(csv.DictReader(io.StringIO(files["gaps.csv"])))
        self.assertNotIn("PASS", {row["servo"] for row in gaps})
        areas = list(csv.DictReader(io.StringIO(files["areas.csv"])))
        self.assertEqual(sum(int(row["servo_misses"]) for row in areas), len(gaps))
        self.assertEqual(sum(int(row["at_least_two"]) for row in areas), len(agreed))


if __name__ == "__main__":
    unittest.main()
