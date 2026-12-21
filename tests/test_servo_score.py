import csv
import io
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_score import RESULTS, check_inventory, full_scores, passing, reference, render, statuses, targets


class ServoScoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servo, cls.browsers = reference()

    def test_fixed_inventory(self):
        self.assertEqual(len(self.servo), 128648)
        with self.assertRaisesRegex(ValueError, "inventory"):
            check_inventory(set(self.servo) - {"css/css-contain/contain-size-001.html"})
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            statuses([{"test": "/x", "status": "PASS"}, {"test": "x", "status": "FAIL"}])

    def test_url_results(self):
        self.assertEqual(statuses([
            {"test": "/a?x", "status": "PASS"},
            {"test": "/a?y", "status": "OK", "subtests": [{"status": "PASS"}]},
            {"test": "/b", "status": "PASS", "subtests": [{"status": "FAIL"}]},
            {"test": "/c", "status": "OK", "subtests": []},
            {"test": "/d", "status": "OK", "subtests": [{"status": "PASS"}, {"status": "NOTRUN"}]},
            {"test": "/e", "status": "SKIP"},
        ]), {"a?x": "PASS", "a?y": "PASS", "b": "FAIL", "c": "OK", "d": "OK", "e": "SKIP"})

    def test_public_results(self):
        priority, broader = targets(self.browsers)
        servo = passing(self.servo)
        ladybird = self.browsers["ladybird"]
        self.assertEqual((len(priority), len(broader)), (95184, 120442))
        self.assertEqual((len(servo), len(ladybird)), (92788, 106005))
        self.assertEqual((len(servo & priority), len(ladybird & priority)), (80728, 89992))
        self.assertEqual(len((priority - servo) & ladybird), 10505)
        self.assertEqual(len(ladybird - servo) - len(servo - ladybird) + 1, 13218)

    def test_saved_tables(self):
        runs = full_scores(self.servo)
        self.assertEqual(len(passing(runs[1][1])), 92640)
        current = passing(runs[-1][1])
        priority, _ = targets(self.browsers)
        tables = render(runs, self.browsers)
        for name, data in tables.items():
            self.assertEqual(data, (RESULTS / name).read_text())
        areas = list(csv.DictReader(io.StringIO(tables["areas.csv"])))
        for field, expected in [("urls", 128648), ("servo", len(current)),
                                ("priority_gaps", len(priority - current)),
                                ("gap", len(current) - 106005), ("ladybird", 106005)]:
            self.assertEqual(sum(int(row[field]) for row in areas), expected)

    def test_partial_run_cannot_enter_full_table(self):
        with self.assertRaisesRegex(ValueError, "URL inventory"):
            render([("nightly", self.servo), ("partial", {"x": "PASS"})], self.browsers)
