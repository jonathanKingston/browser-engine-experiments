"""Keep the fixed inputs paired with the historical WebView observation."""
import hashlib
import json
from pathlib import Path
import unittest


PACKAGE = Path(__file__).resolve().parents[1] / "servo/bench/webextensions/dom-free"


class NavigationFixture(unittest.TestCase):
    def test_reviewed_package(self):
        manifest = (PACKAGE / "manifest.json").read_bytes()
        declaration, = json.loads(manifest)["content_scripts"]
        self.assertEqual(declaration, {
            "matches": ["http://127.0.0.1:43197/fixture/match.html"],
            "run_at": "document_start",
            "js": ["start.js"],
        })
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),
                         "d4194b6f35eaeab46e23482e98182146b1633875ed1e127fc35e4665a306be42")
        self.assertEqual(hashlib.sha256((PACKAGE / "start.js").read_bytes()).hexdigest(),
                         "0601a31431ba10e3bf207fb10c7f668b60e826fe710850e84631645a17e2c8c6")
