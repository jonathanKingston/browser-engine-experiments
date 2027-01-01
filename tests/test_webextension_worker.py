"""The worker experiment accepts one reviewed package and needs explicit opt-in."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


RUNNER = Path(__file__).resolve().parents[1] / "servo/bench/webextensions/check_worker.py"


class WorkerFixture(unittest.TestCase):
    def test_opt_in(self):
        result = subprocess.run([sys.executable, str(RUNNER), "unused"],
                                stderr=subprocess.PIPE, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("--allow-echo-fixture", result.stderr)

    def test_both_files_pinned(self):
        module = runpy.run_path(str(RUNNER))
        load = module["pinned_script"]
        package = RUNNER.parent / "worker"
        self.assertEqual(load(), (package / "echo.js").read_bytes())
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for changed in ("manifest.json", "echo.js"):
                with self.subTest(changed=changed), patch.dict(load.__globals__, PACKAGE=root):
                    for name in ("manifest.json", "echo.js"):
                        data = (package / name).read_bytes()
                        (root / name).write_bytes(data + (b" " if name == changed else b""))
                    with self.assertRaisesRegex(RuntimeError, "unexpected"):
                        load()
