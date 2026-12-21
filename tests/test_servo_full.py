import hashlib
import json
import lzma
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from parity import changes
from servo_full import record
from servo_results import encode
from servo_score import PINS, local_runs


class FullRunTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        inventory = "".join(f"/{i}\n" for i in range(6))
        pins = patch.dict(PINS, inventory_sha256=hashlib.sha256(inventory.encode()).hexdigest())
        pins.start()
        self.addCleanup(pins.stop)

    def reports(self, name, count=2, os="mac"):
        paths = []
        for i in range(6):
            path = self.folder / f"{name}-{i}.json"
            info = dict(product="servo", browser_version=name, revision=PINS["wpt"],
                        processor="aarch64", os=os, os_version="27", debug=False)
            sub = {"name": "repeated", "status": "PASS"}
            row = {"test": f"/{i}", "status": "OK", "subtests": [sub] * (count if i == 1 else 2)}
            path.write_text(json.dumps({"run_info": info, "results": [row]}))
            paths.append(path)
        return paths

    def test_changed_rows_keep_repeated_checks(self):
        record("base", self.reports("base"), self.folder)
        record("selectors", self.reports("selectors", count=1), self.folder)
        base, current = list(local_runs(self.folder))
        self.assertEqual(list(changes(base[2], current[2])), [("1", "repeated", 2, "PASS", "")])
        path = self.folder / "selectors.json.xz"
        data = json.loads(lzma.decompress(path.read_bytes()))
        self.assertEqual(list(data["rows"]), ["1"])
        data["parent"] = None
        raw = encode(data)
        path.write_bytes(lzma.compress(raw))
        with self.assertRaisesRegex(ValueError, "hash"):
            list(local_runs(self.folder))
        index = self.folder / "runs.json"
        records = json.loads(index.read_text())
        records[-1]["sha256"] = hashlib.sha256(raw).hexdigest()
        index.write_text(json.dumps(records))
        with self.assertRaisesRegex(ValueError, "parent"):
            list(local_runs(self.folder))

    def test_reject_wrong_shards_or_stage(self):
        parts = self.reports("base")
        with self.assertRaisesRegex(ValueError, "base"):
            record("selectors", parts, self.folder)
        with self.assertRaisesRegex(ValueError, "six"):
            record("base", parts[:-1], self.folder)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            record("base", parts[:-1] + [parts[0]], self.folder)
        parts[-1].write_text(parts[-1].read_text().replace("/5", "/6"))
        with self.assertRaisesRegex(ValueError, "inventory"):
            record("base", parts, self.folder)
        record("base", self.reports("base"), self.folder)
        with self.assertRaisesRegex(ValueError, "platforms"):
            record("selectors", self.reports("selectors", os="linux"), self.folder)
        with self.assertRaisesRegex(ValueError, "order"):
            record("base", parts, self.folder)
