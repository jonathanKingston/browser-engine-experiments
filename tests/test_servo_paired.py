import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


def sample(browser, index, value, job="layout", status="ok"):
    return {"job": job, "browser": browser, "sample": index, "status": status, "wall_total": 1,
            "events": [{"kind": "done", "data": {"elapsed": value}}]}


class PairedRounds(unittest.TestCase):
    def setUp(self):
        self.rows = [sample("A", 0, 20), sample("B", 0, 10),
                     sample("B", 1, 10), sample("A", 1, 20)]

    def compare(self, rows, a="A", b="B", metric="^elapsed$"):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "samples.jsonl"
            path.write_text("".join(json.dumps(row) + "\n" for row in rows))
            return subprocess.run(
                [sys.executable, "servo/bench/compare/paired.py", str(path), a, b, metric],
                cwd=ROOT, capture_output=True, text=True)

    def invalid(self, rows, reason, **options):
        result = self.compare(rows, **options)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn(reason, result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_matches_exact_ids_in_any_order_per_job(self):
        rows = [sample("B", "1", 20), sample("A", 1, 10),
                sample("B", 1, 5), sample("A", "1", 60),
                sample("A", 1, 12, "paint"), sample("B", 1, 6, "paint"),
                sample("C", 1, 0, status="timeout")]
        result = self.compare(rows)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines()[2:], [
            "| layout | elapsed | 35 | 12.5 | 2.5 (2–3) | 2 |",
            "| paint | elapsed | 12 | 6 | 2 (2–2) | 1 |"])

    def test_duplicate_cannot_overwrite_a_measurement(self):
        self.invalid(self.rows + [sample("B", 1, 20)], "duplicate")

    def test_missing_or_mismatched_round(self):
        self.invalid(self.rows[:-1], "missing")
        self.invalid(self.rows[:-1] + [sample("A", 2, 20)], "missing")

    def test_failed_round_invalidates_the_comparison(self):
        for status in ("timeout", "exit 1"):
            self.invalid(self.rows + [sample("A", 0, 20, "paint"),
                                      sample("B", 0, 10, "paint", status)], status)

    def test_metric_must_cover_every_round(self):
        self.rows[-1]["events"] = []
        self.invalid(self.rows, "elapsed")
        self.rows[-2]["events"] = []
        self.invalid(self.rows, "elapsed")
        self.assertEqual(self.compare(self.rows, metric="^wall_total_s$").returncode, 0)

    def test_invalid_value_cannot_shorten_the_series(self):
        for value in (0, True, float("nan"), float("inf")):
            self.invalid(self.rows + [sample("A", 2, 20), sample("B", 2, value)], "elapsed")

    def test_rejects_ambiguous_ids(self):
        # In Python True and 1 compare equal.
        self.invalid(self.rows[:-1] + [sample("A", True, 20)], "sample ID")
        self.invalid([sample("A", 0, 20, True), sample("B", 0, 10, 1)], "invalid job")

    def test_zero_counter_does_not_hide_valid_metrics(self):
        for row in self.rows:
            row["events"][0]["data"]["counter"] = 0
        result = self.compare(self.rows, metric="elapsed|counter")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("| layout | elapsed | 20 | 10 | 2 (2–2) | 2 |", result.stdout)
        self.assertNotIn("counter", result.stdout)

    def test_requires_two_distinct_browsers_and_data(self):
        self.invalid(self.rows, "distinct", b="A")
        self.invalid([], "no paired")
