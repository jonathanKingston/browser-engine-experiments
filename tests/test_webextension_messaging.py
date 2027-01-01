"""Check the permission-free warm-message fixture without installing it."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest


PACKAGE = Path(__file__).resolve().parents[1] / "servo/bench/webextensions/messaging"


class MessagingFixture(unittest.TestCase):
    def test_manifest(self):
        self.assertEqual(json.loads((PACKAGE / "manifest.json").read_bytes()), {
            "manifest_version": 3,
            "name": "Warm message fixture",
            "version": "1.0",
            "background": {"service_worker": "worker.js"},
            "action": {"default_popup": "popup.html"},
        })
        html = (PACKAGE / "popup.html").read_text()
        self.assertIn('<script defer src="popup.js"></script>', html)
        self.assertIn("<output>", html)

    @unittest.skipUnless(shutil.which("node"), "requires Node.js 18 or newer")
    def test_replies_and_listener_removal(self):
        test = PACKAGE.parent / "check_messaging.cjs"
        subprocess.run(["node", str(test)], timeout=15, check=True)
