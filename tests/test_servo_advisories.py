import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_advisories import BUILDS, SAVED, counts, reasons, rows
from servo_score import PINS

DENY = """[advisories]
yanked = "allow"
ignore = [
    # The crate `old` is unmaintained.
    # Wait for `new`.
    "RUSTSEC-2026-0001",
    "RUSTSEC-2026-0002",
]

[bans]
skip = [
    # duplicated
    "other",
]
"""


def item(crate, advisory=None, patched=()):
    return {"advisory": advisory and {"id": advisory}, "package": {"name": crate, "version": "1.0.0"},
            "versions": advisory and {"patched": list(patched)}}


class AdvisoryTests(unittest.TestCase):
    def test_reads_the_ignored_advisories_with_their_comments(self):
        self.assertEqual(reasons(DENY), {"RUSTSEC-2026-0001": "The crate `old` is unmaintained. Wait for `new`.",
                                         "RUSTSEC-2026-0002": ""})

    def test_keeps_vulnerabilities_apart_from_warnings(self):
        report = {"vulnerabilities": {"list": [item("bad", "RUSTSEC-2026-0003", [">=2.0.0"])]},
                  "warnings": {"unmaintained": [item("old", "RUSTSEC-2026-0001")], "yanked": [item("gone")]}}
        found = [{**row, "builds": ["patched"]} for row in
                 rows(report, {"RUSTSEC-2026-0003": "6.5 (medium)"}, reasons(DENY))]
        self.assertEqual(found[0], {"kind": "vulnerability", "id": "RUSTSEC-2026-0003", "crate": "bad",
                                    "version": "1.0.0", "severity": "6.5 (medium)", "fixed": [">=2.0.0"],
                                    "ignored": None, "builds": ["patched"]})
        self.assertEqual(found[1]["ignored"], "The crate `old` is unmaintained. Wait for `new`.")
        self.assertIsNone(found[2]["id"])
        found[1]["builds"] = list(BUILDS)
        self.assertEqual(counts({"found": found}), {
            "vulnerability": {"base": 0, "patched": 1}, "unsound": {"base": 0, "patched": 0},
            "unmaintained": {"base": 1, "patched": 1}, "yanked": {"base": 0, "patched": 1}})

    def test_saved_result_names_a_landed_stage(self):
        data = json.loads(SAVED.read_text())
        self.assertIn(data["stage"], [stage["name"] for stage in PINS["patches"]])
        self.assertEqual(set(data["crates"]), set(BUILDS))


if __name__ == "__main__":
    unittest.main()
