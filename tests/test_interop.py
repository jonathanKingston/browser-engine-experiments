from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from compare import read_report
from interop import BROWSERS, DATA, full_pass, named_keys, shared_results
from setup import PINS


class InteropTests(unittest.TestCase):
    def test_only_complete_passes_vote(self):
        passed = {"status": "PASS"}
        self.assertTrue(full_pass(passed))
        self.assertTrue(full_pass({"status": "OK", "subtests": [passed, passed]}))
        self.assertFalse(full_pass({"status": "OK", "subtests": []}))
        for status in ("FAIL", "SKIP", "ERROR", "TIMEOUT", "NOTRUN", "PRECONDITION_FAILED"):
            self.assertFalse(full_pass({"status": status, "subtests": [passed]}))
            self.assertFalse(full_pass({"status": "OK", "subtests": [passed, {"status": status}]}))

    def test_votes_are_per_url_and_per_occurrence(self):
        reports = {name: {} for name in BROWSERS}
        one = named_keys([("a", "PASS")])
        two = named_keys([("a", "PASS"), ("a", "PASS"), ("b", "PASS")])
        reports["firefox"]["test.html?1"] = two
        reports["chrome"]["test.html?2"] = two
        self.assertEqual(shared_results(reports, "test.html?1"), (["firefox"], set()))
        reports["servo"]["test.html?1"] = one
        self.assertEqual(shared_results(reports, "test.html?1"),
                         (["firefox", "servo"], {("a", 1)}))
        reports["ladybird"]["test.html?1"] = two
        self.assertEqual(shared_results(reports, "test.html?1")[1], {("a", 1), ("a", 2), ("b", 1)})

    def test_saved_selection(self):
        runs = json.loads((DATA / "runs.json").read_text())
        self.assertCountEqual([r["browser_name"] for r in runs], BROWSERS)
        seen = set()
        gaps = Counter()
        samples = Counter()
        with gzip.open(DATA / "urls.csv.gz", "rt", newline="") as stream:
            for row in csv.DictReader(stream):
                self.assertNotIn(row["test"], seen)
                seen.add(row["test"])
                voters = row["passers"].split()
                self.assertEqual(voters, [b for b in BROWSERS if b in voters])
                self.assertGreaterEqual(len(voters), 2)
                self.assertLessEqual(int(row["failed"]) + int(row["missing"]), int(row["shared"]))
                if row["borders"] == row["candidates"] == "FAIL":
                    gaps[len(voters)] += 1
                else:
                    self.assertFalse(row["utilities"])
                samples.update(row["samples"].split())
        self.assertEqual(len(seen), 31747)
        self.assertEqual(gaps, {2: 3522, 3: 5161, 4: 2959})
        self.assertEqual(samples, {"css": 1666, "svg": 1346, "selectors": 790, "letters": 828})

    def test_sample_changes_and_losses(self):
        with gzip.open(DATA / "urls.csv.gz", "rt", newline="") as stream:
            index = {row["test"]: row for row in csv.DictReader(stream)}
        changes = {}
        lost = Counter()
        with (DATA / "changes.csv").open() as stream:
            for row in csv.DictReader(stream):
                probe, test = row["probe"], row["test"]
                self.assertNotIn((probe, test), changes)
                self.assertEqual(row["passers"], index[test]["passers"])
                before = (changes["container-queries", test] if probe == "cq-claims"
                          else index[test]["candidates"])
                self.assertEqual(row["before"], before)
                changes[probe, test] = row["after"]
                if before == "PASS" and row["after"] == "FAIL":
                    lost[probe, test, "url"] += 1
                if int(row["pass_to_fail"]):
                    lost[probe, test, "named"] += int(row["pass_to_fail"])
        with (DATA / "losses.csv").open() as stream:
            self.assertEqual(lost, Counter((r["probe"], r["test"], "url" if r["instance"] == "0"
                                            else "named") for r in csv.DictReader(stream)))
        with (DATA / "letter-images.csv").open() as stream:
            images = list(csv.DictReader(stream))
        for row in images:
            self.assertEqual(changes["letter", row["test"]], row["after"])
        self.assertEqual(len(images), 383)
        self.assertEqual(sum(int(r["matches_previous_reference"]) for r in images), 378)

    def test_outside_css_and_svg(self):
        index = {}
        with gzip.open(DATA / "other.csv.gz", "rt", newline="") as stream:
            for row in csv.DictReader(stream):
                self.assertNotIn(row["test"], index)
                self.assertFalse(row["test"].startswith(("css/", "svg/")))
                voters = row["passers"].split()
                self.assertEqual(voters, [b for b in BROWSERS if b in voters])
                self.assertGreaterEqual(len(voters), 2)
                if row["candidates"] != "FAIL":
                    self.assertFalse(row["utilities"])
                index[row["test"]] = row
        self.assertEqual(Counter(r["candidates"] for r in index.values()),
                         {"PASS": 2483, "FAIL": 15187, "TIMEOUT": 2762, "SKIP": 1033,
                          "CRASH": 5, "UNREPORTED": 1})
        canvas = read_report(DATA / "canvas.json.gz", PINS["blitz"], PINS["wpt"])
        self.assertEqual(set(canvas), {p for p, r in index.items() if "canvas-pixels" in r["utilities"].split()})
        self.assertEqual(len(canvas), 296)
        for test, (status, subs) in canvas.items():
            self.assertEqual(status, index[test]["candidates"])
            self.assertEqual([s for _, s in subs], ["FAIL"])
        with (DATA / "current-script.csv").open() as stream:
            scripts = list(csv.DictReader(stream))
        self.assertEqual([r["test"] for r in scripts],
                         sorted(p for p, r in index.items() if r["samples"] == "scripts"))
        for row in scripts:
            saved = index[row["test"]]
            self.assertEqual(row["passers"], saved["passers"])
            self.assertEqual(row["before"], saved["candidates"])
            self.assertEqual(row["shared"], saved["shared"])
        self.assertEqual(len(scripts), 172)
        self.assertEqual(sum(int(r["newly_reported_fail"]) for r in scripts), 4508)
        self.assertEqual(sum(int(r["pass_to_fail"]) for r in scripts), 0)
