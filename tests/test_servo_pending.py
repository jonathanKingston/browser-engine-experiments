import gzip
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from replay_interop import status_digest
from servo_pending import combine, entries, measured_with, read_urls, render
from servo_score import PINS

INVENTORY = dict.fromkeys(("a", "b", "c?x"), "FAIL")


class PendingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = Path(tmp.name)
        data = patch("servo_pending.DATA", self.data)
        data.start()
        self.addCleanup(data.stop)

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

    def comparison(self):
        path = self.claim("one", "+/a\n+/b\n").with_name("focused.json.gz")
        last = PINS["patches"][-1]
        after = {"a": ["PASS", []], "b": ["CRASH", []], "c?x": ["TIMEOUT", []]}
        raw = json.dumps({
            "wpt": PINS["wpt"], "stages": [last["name"], "one"],
            "platform": {"os": "mac", "os_version": "27", "processor": "aarch64", "debug": False},
            "before": {"a": ["FAIL", []], "b": ["PASS", []], "c?x": ["FAIL", []]},
            "changed": after, "after_sha256": status_digest(after),
        }).encode()
        path.write_bytes(gzip.compress(raw))
        path.with_name("stage.json").write_text(json.dumps({
            "after": last["name"], "before": last["trees"],
            "trees": {**last["trees"], "servo": "f" * 40},
            "focused_sha256": hashlib.sha256(raw).hexdigest(),
        }))
        return path, raw

    def test_legacy_comparison_still_checks_stage_wpt_and_reconstructed_results(self):
        path, raw = self.comparison()
        stage = path.with_name("stage.json")
        info = json.loads(stage.read_bytes())
        del info["focused_sha256"]
        stage.write_text(json.dumps(info))
        self.assertEqual(list(entries(INVENTORY)), [("one", {"a"}, {"b"}, True)])
        self.assertEqual(json.loads(stage.read_bytes()), info)
        for field, value, message in (("stages", ["wrong", "one"], "stage order"),
                                      ("wpt", "wrong", "WPT revision"),
                                      ("after_sha256", "abc", "focused results")):
            modified = {**json.loads(raw), field: value}
            path.write_bytes(gzip.compress(json.dumps(modified).encode()))
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, message):
                list(entries(INVENTORY))

    def test_batch_ending_without_a_batch_field(self):
        path, _ = self.comparison()
        final = path.with_name("stage.json")
        entry = json.loads(final.read_bytes())
        start = path.parent.parent / "start"
        start.mkdir()
        intermediate = {**entry["before"], "servo": "e" * 40}
        (start / "stage.json").write_text(json.dumps({
            "after": entry["after"], "before": entry["before"], "trees": intermediate, "batch": "one",
        }))
        entry["after"] = "start"
        entry["before"] = intermediate
        final.write_text(json.dumps(entry))
        self.assertEqual(list(entries(INVENTORY)), [("one", {"a"}, {"b"}, True)])
        entry["before"] = entry["trees"]
        final.write_text(json.dumps(entry))
        with self.assertRaisesRegex(ValueError, "Unexpected predecessor"):
            list(entries(INVENTORY))

    def test_comparison_replaces_the_list(self):
        path, raw = self.comparison()
        self.assertEqual(list(entries(INVENTORY)), [("one", {"a"}, {"b"}, True)])
        with self.assertRaisesRegex(ValueError, "inventory"):
            list(entries({"a": "FAIL"}))
        path.write_bytes(gzip.compress(raw + b" "))
        with self.assertRaisesRegex(ValueError, "hash"):
            list(entries(INVENTORY))
        path.unlink()
        with self.assertRaisesRegex(ValueError, "Missing comparison"):
            list(entries(INVENTORY))

    def test_rebased_entry_preserves_the_original_measured_pair(self):
        path, raw = self.comparison()
        stage = path.with_name("stage.json")
        original = json.loads(stage.read_bytes())
        replay_before = {**original["before"], "servo": "1" * 40}
        predecessor = path.parent.parent / "new-predecessor"
        predecessor.mkdir()
        (predecessor / "stage.json").write_text(json.dumps({
            "after": original["after"], "before": original["before"], "trees": replay_before,
        }))
        rebased = {
            **original, "after": predecessor.name, "before": replay_before,
            "trees": {**replay_before, "servo": "2" * 40},
            "recorded_sources": {
                "stages": [original["after"], "one"],
                "sha256": original["focused_sha256"],
                "before": original["before"], "after": original["trees"],
            },
        }
        stage.write_text(json.dumps(rebased))
        self.assertEqual(list(entries(INVENTORY)), [("one", {"a"}, {"b"}, True)])
        self.assertEqual(gzip.decompress(path.read_bytes()), raw)
        self.assertEqual(json.loads(stage.read_bytes()), rebased)

        # The old results must not be silently attributed to the replay parent.
        stage.write_text(json.dumps({key: value for key, value in rebased.items()
                                     if key != "recorded_sources"}))
        with self.assertRaisesRegex(ValueError, "stage order"):
            list(entries(INVENTORY))

        # Both the provenance link and the report's own digest remain checked.
        stage.write_text(json.dumps({**rebased, "recorded_sources": {
            **rebased["recorded_sources"], "sha256": hashlib.sha256(raw + b" ").hexdigest(),
        }}))
        with self.assertRaisesRegex(ValueError, "focused source record"):
            list(entries(INVENTORY))
        stage.write_text(json.dumps(rebased))
        path.write_bytes(gzip.compress(raw + b" "))
        with self.assertRaisesRegex(ValueError, "report hash"):
            list(entries(INVENTORY))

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
