import contextlib
from datetime import datetime, timezone
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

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

    def test_saved_nightlies_keep_only_urls_that_both_pass(self):
        inventory = dict.fromkeys(("both", "new", "lost", "chrome-only"), "FAIL")
        browsers = {"chrome": {"both", "lost"}, "safari": {"both", "lost"}, "firefox": set()}
        passes = {"chrome": ("both", "new", "chrome-only", "outside"), "safari": ("both", "new", "outside")}

        def newest(product, label):
            self.assertEqual(label, "experimental")
            return {"product": product}, {"/" + test: {"s": "P", "c": [0, 0]} for test in passes[product]}

        with (tempfile.TemporaryDirectory() as directory, patch.object(servo_latest, "newest", newest),
              patch.object(servo_latest, "reference", lambda: (inventory, browsers))):
            path = Path(directory) / "nightlies.json.xz"
            servo_latest.save_nightlies(path)
            self.assertEqual(servo_latest.nightlies({"both", "lost"}, path),
                             ([{"product": "chrome"}, {"product": "safari"}], {"both", "new"}))
            with patch.dict(servo_latest.PINS, reference_sha256="other"), self.assertRaises(ValueError):
                servo_latest.nightlies({"both", "lost"}, path)

    def test_saved_history_counts_each_run_on_the_urls_that_every_run_has(self):
        inventory = dict.fromkeys(("always", "learned", "new", "gone", "always.tentative"), "FAIL")

        def fetch(url):
            if url.startswith(servo_latest.API):
                query = {key: values[0] for key, values in parse_qs(urlsplit(url).query).items()}
                self.assertEqual(query["labels"], f"{servo_latest.YEAR[query['product']]},master")
                return [{"id": 7, "browser_version": "1", "time_start": query["to"],
                         "results_url": f"{query['product']} {query['to']}"}]
            product, time = url.split()
            newest = time.startswith("2026-12-23")
            passes = {"always": True, "always.tentative": True, "learned": product == "chrome" or newest, "outside": True, **({"new": True} if newest else {})}
            return {"/" + test: {"s": "P" if passed else "F", "c": [0, 0]} for test, passed in passes.items()}

        with (tempfile.TemporaryDirectory() as directory, patch.object(servo_latest, "fetch", fetch),
              patch.object(servo_latest, "reference", lambda: (inventory, {})),
              patch.object(servo_latest, "targets", lambda browsers: ({"learned", "new", "gone"}, set()))):
            path = Path(directory) / "history.json.xz"
            servo_latest.save_history(datetime(2026, 12, 23, 12, tzinfo=timezone.utc), path)
            history = servo_latest.history({"always", "learned", "new"}, {"always", "new"}, {"learned", "new", "gone"}, path)
            with patch.dict(servo_latest.PINS, reference_sha256="other"), self.assertRaises(ValueError):
                servo_latest.history(set(), set(), set(), path)
        # The URL that joined during the year is left out, though our own run and the newest ones pass it.
        self.assertEqual((history["urls"], history["local"], history["ahead"]), (2, 2, 1))
        # One of the shared URLs is in the priority set, and each run is counted on it too.
        self.assertEqual(history["priority"], {"urls": 1, "local": 1, "ahead": 0})
        runs = {product: [run for run in history["runs"] if run["product"] == product] for product in servo_latest.YEAR}
        self.assertEqual([run["date"] for run in runs["servo"]][::6], ["2025-12-28", "2026-06-26", "2026-12-23"])
        self.assertEqual([run["passed"] for run in runs["chrome"]], [2] * 13)
        self.assertEqual([run["passed"] for run in runs["servo"]], [1] * 12 + [2])
        self.assertEqual([run["priority"] for run in runs["chrome"]], [1] * 13)
        self.assertEqual([run["priority"] for run in runs["servo"]], [0] * 12 + [1])

    def test_covers_every_browser_on_the_page(self):
        self.assertEqual(set(servo_latest.CHANNELS), {*PRODUCTS, "servo"})


if __name__ == "__main__":
    unittest.main()
