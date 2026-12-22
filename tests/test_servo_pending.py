import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_pending import combine, entries, measured_with, read_urls, render

INVENTORY = dict.fromkeys(("a", "b", "c?x"), "FAIL")


class PendingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = Path(tmp.name)
        self.enterContext(patch("servo_pending.DATA", self.data))

    def claim(self, name, text):
        path = self.data / "pending" / name / "urls.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def test_shared_urls_count_once_and_losses_win(self):
        self.claim("one", "+/a\n+/c?x\n")
        self.claim("two", "+/a\n-/b\n")
        changes = list(entries(INVENTORY))
        self.assertEqual(combine(changes), ({"a", "c?x"}, {"b"}))
        self.assertIn("| **Combined** | 2 | 1 | 1 URLs in more than one entry |", render(changes))
        self.claim("three", "-/a\n")
        self.assertEqual(combine(entries(INVENTORY)), ({"c?x"}, {"a", "b"}))

    def test_comparison_replaces_the_list(self):
        path = self.claim("one", "+/a\n+/b\n").with_name("focused.json.gz")
        path.write_bytes(gzip.compress(json.dumps({
            "before": {"a": ["FAIL", []], "b": ["PASS", []], "c?x": ["FAIL", []]},
            "changed": {"a": ["PASS", []], "b": ["CRASH", []], "c?x": ["TIMEOUT", []]},
        }).encode()))
        self.assertEqual(list(entries(INVENTORY)), [("one", {"a"}, {"b"}, True)])

    def test_invalid_lists_name_the_line(self):
        for text, message in (("/a\n", "one/urls.txt:1 must start"), ("+/a\n\n", "urls.txt:2 must start"),
                              ("+/c\n", "outside the pinned WPT inventory: c"), ("+/a\n-/a\n", "urls.txt:2 repeats a")):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, message):
                read_urls(self.claim("one", text), INVENTORY)

    def test_batch_members_point_at_their_results(self):
        for name, stage in (("first", {"batch": "last"}), ("last", {"batch": "last"}),
                            ("draft", {"batch": "later"}), ("later", {"batch": "later"}), ("alone", {})):
            self.claim(name, "").with_name("stage.json").write_text(json.dumps(stage))
        (self.data / "pending/last/focused.json.gz").touch()
        # A batch that has not been measured has no results to point at.
        self.assertEqual(measured_with(), {
            "first": "last", "last": "last", "draft": "draft", "later": "later", "alone": "alone"})

    def test_nothing_pending(self):
        self.assertEqual(combine(entries(INVENTORY)), (set(), set()))
        self.assertIn("No pending entry", render(entries(INVENTORY)))


if __name__ == "__main__":
    unittest.main()
