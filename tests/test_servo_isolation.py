import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import servo_isolation as isolation

PROTECTED = {"seccomp": 2, "no_new_privs": 1, "net": True, "pid": True, "root": True}


class IsolationTest(unittest.TestCase):
    def test_separation(self):
        held = isolation.judge_separation({"cross-site frame": 1, "frames on two other sites": 1,
                                           "same-site frame": 0})
        self.assertTrue(held["cross-site frame"])
        self.assertIs(held["frames on two other sites"], False)
        # A page that didn't load says nothing about processes.
        self.assertIsNone(held["sandboxed frame"])
        self.assertEqual(held.keys(), isolation.SEPARATION.keys())

    def test_protection(self):
        self.assertTrue(all(isolation.judge_protection(True, [PROTECTED, PROTECTED]).values()))
        # One unprotected process is enough to fail.
        held = isolation.judge_protection(True, [PROTECTED, {**PROTECTED, "seccomp": 0}])
        self.assertEqual([name for name, value in held.items() if not value], ["system call filter"])

    def test_protection_without_a_page(self):
        for held in (isolation.judge_protection(False, [PROTECTED]), isolation.judge_protection(True, [])):
            self.assertEqual(set(held.values()), {None})

    def test_descendants(self):
        table = {pid: (parent, "S", "", 0) for pid, parent in {1: 0, 2: 1, 5: 2, 4: 5, 9: 1}.items()}
        self.assertEqual(isolation.descendants(table, 2), {2, 4, 5})

    def test_saved_results(self):
        paths = list((ROOT / "servo/results/isolation").glob("*.json"))
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(path=path.name):
                for mode in json.loads(path.read_text())["modes"].values():
                    # Reports from before a check was added don't have it.
                    judged = isolation.judge_separation(mode.get("added", {}))
                    self.assertEqual(mode["separation"], {name: judged[name] for name in mode["separation"]})
                    self.assertEqual(mode["protection"], isolation.judge_protection(
                        mode["error"] is None, mode["processes"]))


if __name__ == "__main__":
    unittest.main()
