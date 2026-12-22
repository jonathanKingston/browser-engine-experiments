import gzip
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / "servo"
DATA = ROOT / "integration"
HERE = DATA / "investigations"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class InvestigationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.builds = json.loads((DATA / "linux/builds.json").read_bytes())["builds"]
        cls.files = json.loads(gzip.decompress((HERE / "observations.json.gz").read_bytes()))

    def test_manifest_and_pending_batch(self):
        plan = json.loads((DATA / "full/plan.json").read_bytes())
        self.assertEqual(sum(plan["shards"]), 128648)
        for name, path in (("builds", "linux/builds.json"), ("series", "series.json"),
                           ("focused", "linux/reports.json.gz")):
            self.assertEqual(plan[name + "_sha256"], digest(DATA / path))
        job = json.loads((HERE / "queue.json").read_bytes())
        self.assertEqual(job["input_commit"], plan["runner_commit"])
        self.assertEqual(job["servo_tree"], self.builds[-1]["source_trees"]["servo"])
        self.assertEqual(job["baseline_sha256"], self.builds[-1]["binary_sha256"])
        self.assertEqual(job["sha256"], digest(HERE / job["patch"]))
        self.assertEqual(job["selection_sha256"], digest(HERE / "controls.txt"))
        urls = (HERE / "controls.txt").read_text().splitlines()
        self.assertEqual(urls, sorted(set(urls)))
        self.assertEqual(len(urls), job["urls"])
        with gzip.open(ROOT / "results/reference.tsv.gz", "rt") as stream:
            inventory = {"/" + line.split("\t", 1)[0] for line in stream}
        self.assertFalse(set(urls) - inventory)

    def test_evidence(self):
        evidence = json.loads((HERE / "evidence.json").read_bytes())
        self.assertEqual(evidence["archive_sha256"], digest(HERE / "observations.json.gz"))
        self.assertEqual(evidence["raw_sha256"].keys(), self.files.keys())
        self.assertEqual(len(self.files), 45)
        for build in self.builds:
            for case in ("download", "objects", "resume", "anchor", "timing"):
                for n in range(1, 4):
                    data = self.files[f"{build['stage']}-{case}{n}.json"]
                    self.assertEqual((data["probe"], data["binary"]), (case, build["stage"]))
                    self.assertEqual(data["sha256"], build["binary_sha256"])
                    self.assertFalse(any("error" in row for row in data["observations"]))

    def test_downloads(self):
        for data in self.files.values():
            rows = data["observations"]
            if data["probe"] == "resume":
                self.assertEqual(len(rows), 4)
                for row in rows:
                    self.assertEqual(row["before"]["state"], "live")
                    replaced = row["mode"] in ("policy", "rel")
                    error = "TypeError: window.__wptrunner_process_next_event is not a function"
                    for phase in ("first", "settled"):
                        self.assertEqual(row[phase]["state"], error if replaced else "live")
                        self.assertEqual(row[phase]["path"], "/destination" if replaced else "/resume")
                    self.assertEqual(row["requests"], [] if row["mode"] == "cancel" else [[row["mode"], False]])
            elif data["probe"] == "anchor":
                for row in rows:
                    self.assertEqual(len(row["events"]), 4)
                    self.assertTrue(all(e["actual"] is None and e["source"] for e in row["events"]))
                    self.assertEqual(len(row["requests"]), int(row["mode"] == "conditional"))
            elif data["probe"] == "download":
                for row in rows:
                    self.assertIsNone(json.loads(row["event"])["download"])
                    preserved = row["mode"] in ("cancel", "no-content")
                    self.assertEqual(row["callback"], "function" if preserved else "undefined")

    def test_embedded_documents(self):
        for data in self.files.values():
            rows = data["observations"]
            final = data["binary"] == "zerometrics"
            if data["probe"] == "objects":
                self.assertEqual(rows[0]["childAPI"], final)
                self.assertEqual(len(rows), 14 if final else 5)
                for row in rows[1:]:
                    if "events" in row:
                        events = {e["name"]: e for e in row["events"]}
                        self.assertEqual("pagehide" in events, row["mode"] == "navigate")
                        if row["mode"] in ("data", "hidden", "visible"):
                            self.assertTrue(events["same task"]["child"])
                            self.assertFalse(events["error"]["child"])
                            self.assertGreater(events["error"]["fallback"], 0)
                        continue
                    for step in row["steps"]:
                        self.assertEqual(step["child"], step["parent"])
                        fixed = row["kind"] in ("fixed", "styled") and "override" not in step["phase"]
                        self.assertEqual(step["root"], [100, 50] if fixed else step["child"])
            if data["probe"] == "timing":
                self.assertEqual(len(rows), 8)
                if final:
                    self.assertEqual([len(r["requests"]) for r in rows[:2]], [2, 1])
                for row in rows[2:]:
                    observed = final or row["mode"].startswith("img-")
                    self.assertEqual(row["events"], [["error", int(observed)]])
                    if observed:
                        [timing] = row["timings"]
                        if row["mode"].endswith("-direct"):
                            self.assertGreater(timing["request"], timing["response"])
                        elif row["mode"].endswith("-tao"):
                            self.assertLess(timing["fetch"], timing["redirectEnd"])
                        else:
                            self.assertLess(timing["start"], timing["fetch"])

    def test_auto_sized_objects(self):
        archive = json.loads(gzip.decompress((HERE / "intrinsic.json.gz").read_bytes()))
        self.assertEqual(len(archive), 9)
        for build in self.builds:
            for n in range(1, 4):
                data = archive[f"{build['stage']}-intrinsic{n}.json"]
                self.assertEqual(data["sha256"], build["binary_sha256"])
                rows = data["observations"]
                self.assertEqual(rows[4]["box"], [300, 150])
                if build["stage"] == "zerometrics":
                    self.assertEqual([r["box"] for r in rows[:4]],
                                     [[300, 150], [300, 150], [150, 150], [300, 150]])
                    self.assertEqual(rows[3]["root"], [100, 50])
                else:
                    self.assertEqual([r["box"] for r in rows[:2]], [[150, 22], [180, 22]])
                    self.assertTrue(all(r["fallback"] == 40 for r in rows[:4]))
