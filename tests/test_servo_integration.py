import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from replay_interop import status_digest
from servo_acid3 import confirmed, read_report
from servo_regressions import compare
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

    def test_linux_comparisons_and_ledger(self):
        results = INTEGRATION / "linux"
        data = json.loads(gzip.decompress((results / "reports.json.gz").read_bytes()))
        self.assertEqual(data["wpt"], PINS["wpt"])
        self.assertEqual(data["platform"]["os"], "linux")
        reports = data["reports"]
        evidence = json.loads((results / "evidence.json").read_bytes())
        for label, stages in reports.items():
            for stage, tests in stages.items():
                item = evidence[stage + "/" + label]
                self.assertEqual(status_digest(tests), item["statuses_sha256"])

        with (results / "regressions.tsv").open() as stream:
            keys = [(row["url"][1:], row["assertion"] if int(row["occurrence"]) else "",
                     int(row["occurrence"])) for row in csv.DictReader(stream, delimiter="\t")]
        self.assertEqual(len(keys), len(set(keys)))
        for batch in json.loads((results / "batches.json").read_bytes()):
            stages = reports[batch.pop("shard")]
            left, right = batch.pop("stages")
            totals, flags = compare(stages[left], stages[right], stages[left])
            self.assertEqual(totals, batch)
            self.assertFalse({change[:3] for change in flags} - set(keys))

        selected = set()
        left, right = {}, {}
        for path in [*(INTEGRATION / "urls").glob("*.txt"), INTEGRATION / "followup.txt"]:
            urls = {line[1:] for line in path.read_text().splitlines()}
            self.assertFalse(urls & selected)
            selected.update(urls)
            for stage, union in (("clampbutton", left), ("zerometrics", right)):
                rows = reports[path.stem][stage]
                self.assertEqual(urls, set(rows))
                union.update(rows)
        totals, _ = compare(left, right, selected)
        summary = json.loads((results / "summaries.json").read_bytes())
        combined = summary["combined clampbutton zerometrics"]
        self.assertEqual(totals, {key: combined[key] for key in totals})

    def test_linux_acid3_pair(self):
        root = INTEGRATION / "linux"
        builds = json.loads((root / "builds.json").read_bytes())["builds"]
        pair = json.loads((root / "acid3/summary.json").read_bytes())
        self.assertEqual(pair["binary_sha256"], builds[-1]["binary_sha256"])
        self.assertEqual(pair["sources"], builds[-1]["source_trees"])
        self.assertEqual(pair["wpt"], PINS["wpt"])
        self.assertEqual(len(pair["runs"]), 2)
        for name, stored in zip(("first", "second"), pair["runs"]):
            raw = (root / "acid3" / (name + ".json")).read_bytes()
            run = read_report(json.loads(raw), pair["stage"], ("linux", "x86_64"))
            run["report_sha256"] = hashlib.sha256(raw).hexdigest()
            self.assertEqual(run, stored)
        self.assertTrue(confirmed(pair["runs"]))
