import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_reader_entry as reader


def steps(name):
    return json.loads((reader.RESULTS / f"entry-{name}.json").read_text())["steps"]


class ReaderEntryTests(unittest.TestCase):
    def test_archived_fixture_and_outcomes(self):
        reader.check()
        self.assertEqual(reader.outcome(steps("firefox"), True), "DOM and AT-SPI")
        self.assertEqual(reader.outcome(steps("series-on"), True), "field interrupted")

    def test_browser_chrome_and_key_echo_do_not_count_as_page_focus(self):
        default = steps("default")
        self.assertIn("entry", default[0]["chrome_roles"])
        self.assertEqual(reader.outcome(default, False), "DOM only")
        self.assertEqual(reader.outcome(default, True), "field missing page focus")
        control = steps("firefox")
        control[2]["focused"] = ["chrome/entry"]
        self.assertEqual(reader.outcome(control, True), "field missing page focus")

    def test_require_focus_event_editability_and_caret_after_clear(self):
        control = steps("firefox")
        control[-1]["entry"]["caret"] = 1
        self.assertEqual(reader.outcome(control, True), "clear native text or caret mismatch")
        control[3]["entry"]["states"].remove("editable")
        self.assertEqual(reader.outcome(control, True), "type wrong entry")
        control[2]["events"] = []
        self.assertEqual(reader.outcome(control, True), "field missing page focus")

    def test_missing_keys_or_wrong_markers_do_not_count_as_edits(self):
        control = steps("firefox")
        self.assertEqual(reader.outcome(control[:3], True), "missing type")
        control[3]["dom"] = ["empty-start"]
        self.assertEqual(reader.outcome(control, False), "type DOM mismatch")
