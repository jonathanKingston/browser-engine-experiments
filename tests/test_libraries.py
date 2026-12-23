import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPS = ROOT / "servo/libraries"
sys.path.insert(0, str(APPS))

from steps import ALL, STEPS  # noqa: E402

# scripts/ has a run.py too, and other tests import that one.
sys.path.remove(str(APPS))


class LibraryApps(unittest.TestCase):
    def test_versions_are_exact_and_locked(self):
        for name in ALL:
            package = json.loads((APPS / name / "package.json").read_text())
            lock = json.loads((APPS / name / "package-lock.json").read_text())["packages"]
            for group in ("dependencies", "devDependencies"):
                for dependency, version in package.get(group, {}).items():
                    with self.subTest(app=name, dependency=dependency):
                        self.assertRegex(version, re.compile(r"^\d+\.\d+\.\d+$"))
                        self.assertEqual(lock[""][group][dependency], version)
                        self.assertEqual(lock[f"node_modules/{dependency}"]["version"], version)

    def test_steps_name_known_libraries_once(self):
        names = [step["name"] for step in STEPS]
        self.assertEqual(len(names), len(set(names)))
        for step in STEPS:
            self.assertLessEqual(set(step["libraries"]), set(ALL), step["name"])


if __name__ == "__main__":
    unittest.main()
