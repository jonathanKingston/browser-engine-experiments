import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_site_reports import SAVED, answer, rate, sites, update


def issue(number, title="Panic", body="", state="open", user="a", labels=()):
    return {"number": number, "title": title, "body": body, "state": state, "user": user, "labels": list(labels),
            "created_at": f"2026-10-0{number}T00:00:00Z"}


class SiteReportTests(unittest.TestCase):
    def test_finds_sites_but_not_references_or_images(self):
        self.assertEqual(sites("Panic on vorname.com", None), ["vorname.com"])
        self.assertEqual(sites("Wrong size", "Go to https://www.example.net:8080/a, see https://drafts.csswg.org/x\n"
                               '<img src="https://images.test.net/a.png"> ![b](https://images.test.net/b.png)'),
                         ["example.net"])
        self.assertEqual(sites("Panic", "http://localhost:8000/ and http://127.0.0.1/"), [])

    def test_unread_issues_wait_and_answers_last(self):
        saved = {"reports": {}, "other": [], "unread": {}}
        issues = [issue(1, "Slow on a.com"), issue(2, "See b.com"), issue(3), issue(4, "No host", user="b")]
        saved = update(saved, issues, "2026-10-01", "2026-10-07")
        self.assertEqual(list(saved["unread"]), ["1", "2"])
        # The fourth names its site only in words.
        answer(saved, {"1": "a.com", "4": "d.com"}, [2])
        self.assertEqual(saved["unread"], {})
        issues[0]["state"] = "closed"
        saved = update(saved, issues, "2026-10-01", "2026-10-07")
        self.assertEqual(saved["reports"], {
            "1": {"site": "a.com", "created": "2026-10-01", "open": False},
            "4": {"site": "d.com", "created": "2026-10-04", "open": True}})
        self.assertEqual((saved["other"], saved["unread"], saved["reporters"]), ([2], {}, 2))
        self.assertEqual(rate(saved), {"reports": 2, "open": 1, "weekly": 2, "months": {"2026-10": 2}})

    def test_saved_issues_have_all_been_read(self):
        saved = json.loads(SAVED.read_text())
        self.assertEqual(saved["unread"], {})
        self.assertFalse(saved["reports"].keys() & {str(number) for number in saved["other"]})
        for row in saved["reports"].values():
            self.assertTrue(row["site"])
            self.assertTrue(saved["first"] <= row["created"] <= saved["last"])


if __name__ == "__main__":
    unittest.main()
