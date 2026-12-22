"""Offline checks for the dedicated Acid3 capture wrapper."""
import base64
import hashlib
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from capture_wpt import capture_options
from run_pair import REFERENCE, VISUAL, resources, screenshots


class CaptureTests(unittest.TestCase):
    def fixture(self):
        stream = BytesIO()
        Image.new("RGBA", (2, 2), "white").save(stream, format="PNG")
        png = stream.getvalue()
        def shot(url):
            return {"url": "http://web-platform.test:8000" + url,
                    "hash": hashlib.sha1(png).hexdigest(),
                    "screenshot": base64.b64encode(png).decode()}
        return {"action": "test_end", "test": VISUAL,
                "extra": {"reftest_screenshots": [shot(VISUAL), "==", shot(REFERENCE)]}}, png

    def test_driver_options_are_preserved(self):
        original = ["--headless", "--processes", "2", "--no-manifest-update", "--"]
        saved = original[:]
        result = capture_options(original, Path("first.raw.jsonl"))
        self.assertEqual(original, saved)
        self.assertEqual(result[:-5], original[:-1])
        self.assertEqual(result[-5:], ["--log-raw", "first.raw.jsonl", "--reftest-screenshot=always",
                                       "--timeout-multiplier=3", "--"])

    def test_existing_timeout_is_not_overridden(self):
        for options in (["--timeout-multiplier=1", "--"], ["--timeout-multiplier", "2", "--"]):
            with self.subTest(options=options), self.assertRaises(ValueError):
                capture_options(options, Path("raw"))

    def test_unknown_driver_shape_is_rejected(self):
        with self.assertRaises(ValueError):
            capture_options(["--headless"], Path("raw"))
        with self.assertRaises(ValueError):
            capture_options(["--reftest-screenshot=fail", "--"], Path("raw"))

    def test_raw_bytes_preserved(self):
        event, png = self.fixture()
        self.assertEqual(screenshots(json.dumps(event).encode()), {VISUAL: png, REFERENCE: png})

    def test_hash_tamper_is_rejected(self):
        event, _ = self.fixture()
        event["extra"]["reftest_screenshots"][0]["hash"] = "0" * 40
        with self.assertRaises(ValueError):
            screenshots(json.dumps(event).encode())

    def test_incomplete_or_ambiguous_capture_is_rejected(self):
        event, _ = self.fixture()
        row = json.dumps(event).encode()
        with self.assertRaises(ValueError):
            screenshots(row + b"\n" + row)
        event["extra"]["reftest_screenshots"][2]["url"] = VISUAL
        with self.assertRaises(ValueError):
            screenshots(json.dumps(event).encode())

    def test_resource_additions_and_changes_are_detected(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = Path(directory)
            root = engine / "resources"
            root.mkdir()
            with self.assertRaises(ValueError):
                resources(engine)
            (root / "wpt-prefs.json").write_text("{}")
            before = resources(engine)
            (root / "wpt-prefs.json").write_text('{"gfx_text_antialiasing_enabled": true}')
            self.assertNotEqual(before, resources(engine))
            before = resources(engine)
            (root / "new.txt").write_text("extra resource")
            self.assertNotEqual(before, resources(engine))


if __name__ == "__main__":
    unittest.main()
