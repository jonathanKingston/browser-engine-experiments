from collections import Counter
import csv
import gzip
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from compare import SAVED, outcomes, read_report
from interop import BROWSERS, DATA
from replay_interop import PATCHES, STAGES, status_digest, transitions
from setup import PINS

REPLAY = DATA / "replay"


def rows(file):
    with (REPLAY / file).open(newline="") as stream:
        return list(csv.DictReader(stream))


class ReplayTests(unittest.TestCase):
    def test_detached_stylesheets_on_main(self):
        sample = rows("detached-main.csv")
        self.assertEqual(len(sample), 290)
        self.assertEqual(len({r["test"] for r in sample}), len(sample))
        changes = [r for r in rows("changes.csv") if r["stage"] == "0021"]
        gained = {r["test"] for r in changes if r["instance"] == "0"}
        named = Counter(r["test"] for r in changes if r["instance"] != "0")
        self.assertEqual({r["test"] for r in sample if r["selection"] == "previous-change"},
                         gained | named.keys())
        for row in sample:
            self.assertGreaterEqual(len(set(row["passers"].split()) & set(BROWSERS)), 2)
            if row["test"] in gained:
                self.assertEqual((row["main"], row["detached"]), ("FAIL", "PASS"))
            else:
                self.assertEqual(row["main"], row["detached"])
            self.assertEqual(int(row["named_gained"]), named[row["test"]])
            self.assertEqual(row["named_lost"], "0")

    def test_lost_or_missing_names_are_not_hidden_by_a_url_gain(self):
        test = "test.html?variant"
        old = {test: ("FAIL", [("a", "FAIL"), ("a", "PASS")])}
        new = {test: ("PASS", [("a", "PASS")])}
        voters = ["chrome", "servo"]
        names = {("a", 1), ("a", 2)}
        delta = list(transitions(old, new, {test: (voters, names)}))
        self.assertEqual([r[3:] for r in delta],
                         [(0, "FAIL", "PASS"), (1, "FAIL", "PASS"), (2, "PASS", "")])
        with self.assertRaisesRegex(ValueError, "unconfirmed"):
            list(transitions(old, new, {test: (voters, {("a", 1)})}))

    def test_saved_deltas_reproduce_every_report(self):
        index = {}
        for file in ("urls.csv.gz", "other.csv.gz"):
            with gzip.open(DATA / file, "rt", newline="") as stream:
                for row in csv.DictReader(stream):
                    index[row["test"]] = row["passers"]
        omitted = rows("omitted.csv")
        for row in omitted:
            self.assertEqual(index.setdefault(row["test"], row["passers"]), row["passers"])
            self.assertGreaterEqual(len(set(row["passers"].split()) & set(BROWSERS)), 2)
        self.assertEqual((len(index), len(omitted)), (53222, 113))
        baseline = read_report(SAVED / "full/0020.json.gz", PINS["blitz"], PINS["wpt"])
        report = {p: baseline[p] for p in index if p in baseline}
        self.assertEqual(index.keys() - report.keys(), {r["test"] for r in omitted})
        stages, changes = rows("stages.csv"), rows("changes.csv")
        self.assertEqual([r["stage"] for r in stages], list(STAGES))
        self.assertLessEqual({r["stage"] for r in changes}, STAGES.keys())
        for row in stages:
            stage = row["stage"]
            self.assertEqual((row["patch"], row["tree"]), STAGES[stage])
            self.assertTrue((PATCHES / row["patch"]).is_file())
            gains = [0, 0]
            for change in changes:
                if change["stage"] != stage:
                    continue
                test = change["test"]
                self.assertEqual(index[test], change["passers"])
                self.assertEqual((change["before"], change["after"]), ("FAIL", "PASS"))
                name, i = change["subtest"], int(change["instance"])
                result = dict(outcomes(test, report[test]))
                key = test, name, i
                self.assertEqual(result[key], change["before"])
                result[key] = change["after"]
                report[test] = result[test, "", 0], [(n, s) for (_, n, j), s in result.items() if j]
                gains[bool(i)] += 1
            self.assertEqual(gains, [int(row["urls_gained"]), int(row["named_gained"])])
            self.assertEqual((row["urls_lost"], row["named_lost"]), ("0", "0"))
            self.assertEqual(len(report), int(row["reported"]))
            self.assertEqual(len(index), int(row["selected"]))
            self.assertEqual(status_digest(report), row["statuses_sha256"])

    def test_first_letter_trial_regressions(self):
        with (DATA / "losses.csv").open() as stream:
            lost = {row["test"] for row in csv.DictReader(stream) if row["probe"] == "letter"}
        self.assertEqual(len(lost), 4)
        images = {row["test"]: row for row in rows("images.csv") if row["stage"] == "0023"}
        for test in lost:
            row = images[test]
            self.assertEqual((row["before"], row["after"]), ("PASS", "PASS"))
            self.assertEqual(row["matches_current_reference"], "1")
            if "background-image" in test:
                self.assertEqual((row["test_changed"], row["reference_changed"]), ("1", "1"))
