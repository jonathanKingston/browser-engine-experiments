import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from servo_wpt import WPT_PREFS, stage_prefs


class ServoWptTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.engine = self.out / "servo"
        (self.engine / "resources").mkdir(parents=True)
        self.git("init", "-q")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.engine, text=True).strip()

    def stage(self, text):
        (self.engine / WPT_PREFS).write_text(text)
        self.git("add", ".")
        return self.git("write-tree")

    def test_each_stage_reads_its_own_preferences(self):
        first = self.stage("{}")
        second = self.stage('{"dom_new_enabled": true}')
        # Another repository in the environment must not change where Git looks.
        with patch.dict(os.environ, GIT_DIR=str(self.out), GIT_WORK_TREE=str(self.out)):
            self.assertEqual(stage_prefs(self.out, "first", first).read_text(), "{}")
            self.assertEqual(stage_prefs(self.out, "second", second).read_text(),
                             '{"dom_new_enabled": true}')

    def test_an_unknown_tree_uses_the_checkout(self):
        self.stage("{}")
        self.assertEqual(stage_prefs(self.out, "archived", "0" * 40), self.engine / WPT_PREFS)


if __name__ == "__main__":
    unittest.main()
