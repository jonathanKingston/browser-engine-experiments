import contextlib
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_latest
from servo_score import PRODUCTS


class LatestTests(unittest.TestCase):
    def test_counts_urls_like_the_reference(self):
        summary = {
            "/reftest": {"s": "P", "c": [0, 0]},
            "/harness": {"s": "O", "c": [2, 2]},
            "/partial": {"s": "O", "c": [1, 2]},
            "/no-subtests": {"s": "O", "c": [0, 0]},
            "/pass-with-subtests": {"s": "P", "c": [1, 1]},
            "/timeout": {"s": "T", "c": [2, 2]},
            "/not-in-the-inventory": {"s": "P", "c": [0, 0]},
        }
        inventory = {"reftest", "harness", "partial", "no-subtests", "pass-with-subtests", "timeout", "gone"}
        self.assertEqual(servo_latest.count(summary, inventory), {"passed": 2, "missing": 1})

    def test_leaves_out_runs_that_cannot_be_read(self):
        def fetch(url):
            if "product=safari" in url:
                raise OSError("down")
            if "product=firefox" in url:
                return []
            if url == "summary":
                return {"/a": {"s": "P", "c": [0, 0]}}
            return [{"id": 7, "browser_version": "1", "time_start": "2026-12-23T01:02:03Z", "results_url": "summary"}]

        with patch.object(servo_latest, "fetch", fetch), contextlib.redirect_stderr(io.StringIO()) as log:
            runs = servo_latest.build({"a", "b"})
        self.assertEqual([(run["product"], run["channel"]) for run in runs],
                         [("chrome", "stable"), ("chrome", "Canary"), ("ladybird", "nightly"), ("servo", "nightly")])
        self.assertEqual(runs[0], {"product": "chrome", "channel": "stable", "version": "1", "date": "2026-12-23",
                                   "url": "https://wpt.fyi/results/?run_id=7", "passed": 1, "missing": 1})
        self.assertEqual(len(log.getvalue().splitlines()), 4)

    def test_covers_every_browser_on_the_page(self):
        self.assertEqual(set(servo_latest.CHANNELS), {*PRODUCTS, "servo"})


if __name__ == "__main__":
    unittest.main()
