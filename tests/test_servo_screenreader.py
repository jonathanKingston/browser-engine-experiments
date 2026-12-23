from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_screenreader as reader


def node(**values):
    return {"role": "button", "name": "Save", "states": ["enabled"], "attributes": {},
            "text": "Save", "events": [], **values}


class ScreenReaderTests(unittest.TestCase):
    def read(self, html):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "page.html"
            path.write_text(html)
            return reader.expected(path)

    def test_a_page_states_its_own_checks(self):
        rows = self.read('<html data-name="Page">'
                         '<button id=save data-role=button data-state="enabled !checked">')
        self.assertEqual(rows, [("", "name", "Page"), ("save", "role", "button"),
                                ("save", "state", "enabled"), ("save", "state", "!checked")])

    def test_checks_need_an_id(self):
        with self.assertRaisesRegex(ValueError, "no id"):
            self.read("<button data-role=button>")

    def test_a_node_must_match_in_full(self):
        rows = [("save", "role", "button"), ("save", "name", "Save"), ("save", "state", "!checked"),
                ("save", "property", "level:2"), ("save", "event", "focused")]
        whole = node(attributes={"level": "2"}, events=["focused"])
        self.assertEqual(reader.score(rows, {"save": whole}), {})
        partial = node(role="link", name="Save as", states=["checked"], attributes={"level": "1"})
        self.assertEqual(reader.score(rows, {"save": partial}), {
            "save role button": "link", "save name Save": "Save as", "save state !checked": True,
            "save property level:2": "level:1", "save event focused": False})

    def test_a_missing_node_fails_checks_for_an_absent_state(self):
        rows = [("save", "state", "!checked"), ("", "name", "Page")]
        self.assertEqual(reader.score(rows, {}), {
            "save state !checked": "not exposed", "document name Page": "not exposed"})

    def test_the_summary_counts_each_kind(self):
        checks = {"page": [("save", "role", "button"), ("save", "name", "Save")]}
        total = reader.summary({"failed": {"page": {"save name Save": ""}}}, checks)
        self.assertEqual((total["passed"], total["total"]), (1, 2))
        self.assertEqual((total["kinds"]["role"], total["kinds"]["name"]), ([1, 1], [0, 1]))

    def test_a_browser_that_exits_is_started_again(self):
        def attempts(*codes):
            results = iter([(SimpleNamespace(returncode=code, stdout="why"),
                             None if code else {"": {}}) for code in codes])
            with mock.patch.object(reader, "open_page", lambda *_: next(results)):
                return reader.read_page("servo", "servoshell", "links", [], None)

        self.assertEqual(attempts(reader.EXITED, 0), ({"": {}}, 1))
        with self.assertRaisesRegex(SystemExit, "links: why"):
            attempts(*[reader.EXITED] * reader.ATTEMPTS)
        with self.assertRaisesRegex(SystemExit, "links: why"):
            attempts(1, 0)

    def test_the_saved_runs_match_the_pages(self):
        reader.check()


if __name__ == "__main__":
    unittest.main()
