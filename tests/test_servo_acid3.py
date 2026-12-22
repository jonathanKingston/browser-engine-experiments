from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_acid3 import NUMBERED, VISUAL, confirmed, read_report
from servo_score import PINS


class Acid3Tests(unittest.TestCase):
    def report(self, start=1000, host=("linux", "x86_64"), **overrides):
        info = dict(product="servo", browser_version="stage", revision=PINS["wpt"],
                    os=host[0], processor=host[1], os_version="1", debug=False)
        info.update(overrides)
        tests = [{"name": f"Test {i}", "status": "PASS"} for i in range(100)]
        return {"run_info": info, "time_start": start, "time_end": start + 500, "results": [
            {"test": NUMBERED, "status": "OK", "subtests": tests},
            {"test": VISUAL, "status": "FAIL"},
        ]}

    def read(self, report):
        return read_report(report, "stage", ("linux", "x86_64"))

    def test_visual_failure_is_separate(self):
        host = ("mac", "aarch64")
        first = self.report(host=host)
        second = self.report(2000, host)
        second["results"][0]["subtests"].reverse()
        second["results"][1]["status"] = "PASS"
        runs = [read_report(r, "stage", host) for r in (first, second)]
        self.assertTrue(confirmed(runs))
        self.assertEqual([row["visual"] for row in runs], ["FAIL", "PASS"])

    def test_one_failure_prevents_confirmation(self):
        first = self.read(self.report())
        second = self.report(2000)
        second["results"][0]["subtests"][73]["status"] = "FAIL"
        row = self.read(second)
        self.assertEqual((row["numbered_passed"], row["failed"]), (99, [73]))
        self.assertFalse(confirmed([first, row]))

    def test_exact_numbered_inventory(self):
        for wrong in ("Test 98", "Test 100", "Test 099", "test 99"):
            with self.subTest(name=wrong), self.assertRaisesRegex(ValueError, "Test 0"):
                report = self.report()
                report["results"][0]["subtests"][-1]["name"] = wrong
                self.read(report)
        report = self.report()
        report["results"][0]["subtests"].pop()
        with self.assertRaisesRegex(ValueError, "Test 0"):
            self.read(report)

    def test_incomplete_or_repeated_results(self):
        for index in (0, 1):
            report = self.report()
            report["results"][index]["status"] = "TIMEOUT"
            with self.assertRaises(ValueError):
                self.read(report)
            report = self.report()
            report["results"].append(report["results"][index])
            with self.assertRaisesRegex(ValueError, "exactly"):
                self.read(report)

    def test_report_must_match_requested_build_and_host(self):
        for field, value in (("product", "other"), ("browser_version", "other"), ("revision", "other"),
                             ("os", "mac"), ("processor", "aarch64"), ("debug", True)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.read(self.report(**{field: value}))
        with self.assertRaisesRegex(ValueError, "Platform"):
            confirmed([self.read(self.report()), self.read(self.report(2000, os_version="2"))])

    def test_two_nonoverlapping_invocations(self):
        first = self.read(self.report())
        second = self.read(self.report(2000))
        overlap = self.read(self.report(1400))
        invalid = ([first], [first, first], [first, overlap], [second, first], [first, second, second])
        for runs in invalid:
            with self.assertRaisesRegex(ValueError, "sequential"):
                confirmed(runs)
        report = self.report()
        report["time_end"] = report["time_start"]
        with self.assertRaisesRegex(ValueError, "interval"):
            self.read(report)
