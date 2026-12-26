import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_benchmarks import SOURCES, add_run, read


class ReportProvenance(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def report(self, suite, filename, name, version, score=10):
        setup = {"suite": suite, "source": SOURCES[suite], "machine": {"os": "Darwin 27", "arch": "arm64"},
                 "date": "2026-12-26", "browsers": {name: version}}
        row = {"browser": name, "round": 0, "alone": False, "status": "ok", "score": score,
               "ms": {"A": 10}, "scores": {"A": score}}
        path = self.root / filename
        path.write_bytes((json.dumps(setup) + "\r\n" + json.dumps(row) + "\r\n").encode())
        return path

    def test_conflicting_versions_in_either_order(self):
        for suite in SOURCES:
            a = self.report(suite, "a", "series", "Servo 1")
            b = self.report(suite, "b", "series", "Servo 2", 30)
            for paths in ((a, b), (b, a)):
                with self.subTest(suite=suite, paths=paths), self.assertRaisesRegex(ValueError, "version for series"):
                    read(paths)

    def test_sample_must_belong_to_its_own_header(self):
        a = self.report("speedometer", "a", "series", "Servo 1")
        b = self.report("speedometer", "b", "chrome", "Chrome 1")
        data = b.read_bytes()
        for bad in (data.replace(b'"browser": "chrome"', b'"browser": "series"'),
                    data.replace(b'"chrome":', b'"chrome": "Chrome 2", "chrome":'), b""):
            b.write_bytes(bad)
            with self.assertRaises(ValueError):
                read([a, b])

    def test_keep_the_exact_input_bytes_in_round_order(self):
        a = self.report("speedometer", "z", "series", "Servo 1")
        b = self.report("speedometer", "a", "series", "Servo 1", 30)
        out = self.root / "history.json"
        add_run(read([a, b])["speedometer"], "builtin", out)
        run, = json.loads(out.read_bytes())["runs"]
        self.assertEqual(run["results"]["series"]["scores"], [10, 30])
        self.assertEqual(run["reports"], [{"sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "rounds": [0]}
                                          for p in (a, b)])
        b.write_bytes(a.read_bytes())
        with self.assertRaisesRegex(ValueError, "repeats a report"):
            read([a, b])
