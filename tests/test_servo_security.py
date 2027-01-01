import copy
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from servo_security import pending_measure, review_measure


class SecurityReviewTests(unittest.TestCase):
    def review(self):
        saved = {"date": "2026-12-26", "stage": "last", "commit": "abcdef012345",
                 "servo": "pin", "trees": {"servo": "reviewed-tree"},
                 "findings": [{"id": "one", "title": "Policy boundary", "engine": "servo",
                               "status": "open", "priority": "P1"}]}
        return saved, {"servo": "pin", "patches": [{"trees": dict(saved["trees"])}]}

    def test_only_open_servo_findings_count_and_source_changes_mark_history(self):
        saved = {"date": "2026-12-26", "stage": "last", "commit": "abcdef012345",
                 "servo": "pin", "trees": {"servo": "a", "stylo": "b"},
                 "findings": [{"id": "one", "engine": "servo", "status": "open", "priority": "P1"},
                              {"id": "two", "engine": "servo", "status": "fixed", "priority": "P2"},
                              {"id": "three", "engine": "blitz", "status": "open", "priority": "P2"}]}
        pins = {"servo": "pin", "patches": [{"trees": dict(saved["trees"])}]}
        result = review_measure(saved, pins)
        self.assertEqual(result["value"], "1 open finding")
        self.assertFalse(result["historical"])
        self.assertNotIn("unpatched", result)
        self.assertNotIn("passed", result)
        saved["findings"][0].update(runtime_source_confirmed=True, candidate={"paired_runtime": "pass"})
        validated = review_measure(saved, pins)
        self.assertEqual(validated["value"], "1 open finding")
        self.assertIn("1 candidate passed paired regression probes", validated["note"])
        saved["same_pin_unpatched_browser_comparison"] = True
        self.assertIn("policy probes confirm patch attribution", review_measure(saved, pins)["note"])
        pins["patches"][-1]["trees"]["stylo"] = "changed"
        self.assertTrue(review_measure(saved, pins)["historical"])
        saved["findings"].append(saved["findings"][0])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            review_measure(saved, pins)

    def test_candidate_summary_preserves_its_source_and_does_not_close_finding(self):
        saved, pins = self.review()
        saved["findings"][0]["candidate"] = {
            "state": "draft", "paired_runtime": "pass", "build": "pass",
            "source_commit": "newer-commit", "source_tree": "newer-source",
            "candidate_tree": "candidate-source",
            "validation_summary": "972 assertions pass; selected WPT failures are unchanged."}
        original = copy.deepcopy(saved)
        result = review_measure(saved, pins)
        self.assertEqual(result["value"], "1 open finding")
        self.assertIn("972 assertions pass", result["note"])
        self.assertIn("does not close findings", result["note"])
        self.assertNotIn("against the reviewed main tree", result["note"])
        candidate = result["candidates"][0]
        self.assertEqual(candidate["finding_status"], "open")
        self.assertEqual(candidate["state"], "draft")
        self.assertEqual(candidate["source_commit"], "newer-commit")
        self.assertEqual(candidate["source_tree"], "newer-source")
        self.assertEqual(candidate["candidate_tree"], "candidate-source")
        self.assertEqual(candidate["reviewed_tree"], "reviewed-tree")
        self.assertEqual(saved, original)
        saved["findings"][0]["candidate"]["validation_summary"] = " "
        with self.assertRaisesRegex(ValueError, "candidate validation summary"):
            review_measure(saved, pins)

    def test_fixed_finding_drops_its_candidate_and_is_counted_as_fixed(self):
        saved, pins = self.review()
        saved["findings"][0].update(status="fixed", candidate={"paired_runtime": "pass"})
        result = review_measure(saved, pins)
        self.assertEqual(result["value"], "0 open findings")
        self.assertEqual(result["candidates"], [])
        self.assertIn("1 of the review's 1 findings are fixed in the active series", result["note"])
        self.assertNotIn("does not close findings", result["note"])

    def test_validation_blockers_are_visible_without_becoming_findings(self):
        saved, pins = self.review()
        saved["validation_blockers"] = [
            {"id": "build", "title": "Current sanitizer build unavailable", "status": "open",
             "evidence": ["build-report.json"], "detail": "Dependency source unavailable."},
            {"id": "runtime", "title": "Old runtime setup problem", "status": "resolved",
             "evidence": ["runtime-report.json"]}]
        result = review_measure(saved, pins)
        self.assertEqual(result["value"], "1 open finding")
        self.assertEqual([row["id"] for row in result["validation_blockers"]], ["build"])
        self.assertIn("1 open validation blocker, separate from security findings", result["note"])
        self.assertIn("Current sanitizer build unavailable", result["note"])
        self.assertNotIn("Old runtime setup problem", result["note"])
        saved["validation_blockers"][0]["status"] = "resolved"
        self.assertEqual(review_measure(saved, pins)["validation_blockers"], [])
        self.assertEqual(review_measure(saved, pins)["value"], "1 open finding")

    def test_invalid_validation_blocker_records_are_rejected(self):
        saved, pins = self.review()
        blocker = {"id": "one", "title": "Missing input", "status": "open", "evidence": ["report.json"]}
        saved["validation_blockers"] = [blocker, dict(blocker)]
        with self.assertRaisesRegex(ValueError, "Duplicate validation blocker"):
            review_measure(saved, pins)
        saved["validation_blockers"] = [{**blocker, "status": "fixed"}]
        with self.assertRaisesRegex(ValueError, "Unknown validation blocker status"):
            review_measure(saved, pins)
        saved["validation_blockers"] = [{**blocker, "evidence": []}]
        with self.assertRaisesRegex(ValueError, "validation blocker evidence"):
            review_measure(saved, pins)

    def test_pending_missing_inputs_are_kept_separate_from_failures(self):
        saved = {"date": "2026-12-26", "commit": "abcdef012345",
                 "summary": {"tracked_patch_files": 4},
                 "records": [{"file": str(n), "status": status} for n, status in enumerate(
                     ["pass", "tree_mismatch", "apply_failed", "before_object_missing"])]}
        result = pending_measure(saved)
        self.assertEqual(result["value"], "1 of 4 trees matched")
        self.assertIn("1 application failures, 1 unavailable input trees", result["note"])
        bad = copy.deepcopy(saved)
        bad["records"][-1]["file"] = "0"
        with self.assertRaisesRegex(ValueError, "exactly once"):
            pending_measure(bad)
        bad = copy.deepcopy(saved)
        bad["records"][-1]["status"] = "untested"
        with self.assertRaisesRegex(ValueError, "Unknown"):
            pending_measure(bad)

    def test_conformance_followups_preserve_findings_candidates_and_scores(self):
        saved, pins = self.review()
        saved["findings"][0]["candidate"] = {"state": "draft", "paired_runtime": "pass"}
        saved["findings"].append({"id": "resolved", "engine": "servo", "status": "fixed", "priority": "P2"})
        before = review_measure(saved, pins)
        self.assertEqual(before["followup_validations"], [])
        saved["followup_validations"] = [
            {"id": "csp-positions", "status": "verified", "source_commit": "positionfix1234",
             "summary": "Two CSP reporting conformance failures pass on the standalone candidate.",
             "evidence": ["positions-comparison.json"]}]
        original = copy.deepcopy(saved)
        result = review_measure(saved, pins)
        self.assertEqual(result["value"], "1 open finding")
        for key in ("value", "historical", "candidates", "validation_blockers"):
            self.assertEqual(result[key], before[key])
        self.assertEqual(result["followup_validations"], saved["followup_validations"])
        self.assertIn("Separate verified validation at positionfi", result["note"])
        self.assertIn("Two CSP reporting conformance failures pass", result["note"])
        self.assertIn("do not change security finding counts or WPT scores", result["note"])
        self.assertTrue({"passed", "urls", "expected", "score"}.isdisjoint(result))
        self.assertEqual(saved, original)

    def test_invalid_review_followups_are_rejected(self):
        saved, pins = self.review()
        followup = {"id": "positions", "status": "verified", "source_commit": "source-commit",
                    "summary": "Two reporting fixes validated.", "evidence": ["report.json"]}
        for field, value, expected in [("id", " ", "identity"), ("summary", "", "summary"),
                                       ("status", "pass", "Unknown"), ("evidence", [], "evidence"),
                                       ("source_commit", " ", "source commit")]:
            with self.subTest(field=field):
                saved["followup_validations"] = [{**followup, field: value}]
                with self.assertRaisesRegex(ValueError, expected):
                    review_measure(saved, pins)
        saved["followup_validations"] = [followup, dict(followup)]
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            review_measure(saved, pins)

    def test_verified_followups_do_not_replace_historical_pending_counts(self):
        saved = {"date": "2026-12-26", "commit": "abcdef012345",
                 "summary": {"tracked_patch_files": 2},
                 "records": [{"file": "one", "status": "pass"},
                             {"file": "two", "status": "before_object_missing"}],
                 "followup_validations": [
                     {"id": "recovered", "status": "verified", "source_commit": "newcommit123456",
                      "summary": "A recovered input reproduces its recorded output tree.",
                      "evidence": ["recovery-report.json"]}]}
        original = copy.deepcopy(saved)
        result = pending_measure(saved)
        self.assertEqual(result["value"], "1 of 2 trees matched")
        self.assertTrue(result["historical"])
        self.assertIn("1 unavailable input trees", result["note"])
        self.assertIn("Verified follow-up at newcommit1", result["note"])
        self.assertIn("A recovered input reproduces", result["note"])
        self.assertIn("do not replace the recorded-input replay counts", result["note"])
        self.assertEqual(result["followup_validations"], saved["followup_validations"])
        self.assertEqual(saved, original)
        self.assertNotIn("passed", result)
        for change, expected in [("duplicate", "Duplicate"), ("status", "Unknown"),
                                 ("source", "source commit")]:
            with self.subTest(change=change):
                bad = copy.deepcopy(saved)
                if change == "duplicate":
                    bad["followup_validations"].append(dict(bad["followup_validations"][0]))
                elif change == "status":
                    bad["followup_validations"][0]["status"] = "pass"
                else:
                    del bad["followup_validations"][0]["source_commit"]
                with self.assertRaisesRegex(ValueError, expected):
                    pending_measure(bad)

    def test_saved_review_has_evidence_and_covers_the_pending_inventory(self):
        saved = json.loads((ROOT / "servo/results/security-review.json").read_text())
        pins = json.loads((ROOT / "servo/pins.json").read_text())
        self.assertNotIn("passed", review_measure(saved, pins))
        for row in saved["findings"]:
            for path in row["evidence"]:
                self.assertTrue((ROOT / path).is_file(), path)
        for row in saved.get("validation_blockers", []):
            for path in row["evidence"]:
                self.assertTrue((ROOT / path).is_file(), path)
        for row in saved.get("followup_validations", []):
            for path in row["evidence"]:
                self.assertTrue((ROOT / path).is_file(), path)
        pending = json.loads((ROOT / "servo/results/pending-validation.json").read_text())
        pending_measure(pending)
        for row in pending.get("followup_validations", []):
            for path in row["evidence"]:
                self.assertTrue((ROOT / path).is_file(), path)

    def test_current_candidate_snapshots_and_evidence_are_available(self):
        for name in ("security-review", "pending-validation"):
            saved = json.loads((ROOT / f"servo/results/{name}.json").read_text())
            findings = saved.get("findings", [])
            candidates = [row["candidate"] for row in findings if row.get("candidate")]
            for candidate in candidates:
                with self.subTest(report=name, candidate=candidate["path"]):
                    path = ROOT / candidate["path"]
                    self.assertTrue(path.resolve().is_relative_to(ROOT))
                    self.assertTrue(path.is_file(), candidate["path"])
                    self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), candidate["patch_sha256"])
            # Published evidence references are local; historical pending file names
            # and private execution paths inside the evidence are provenance only.
            rows = [saved, *findings, *candidates, *saved.get("validation_blockers", []),
                    *saved.get("followup_validations", [])]
            for row in rows:
                for reference in row.get("evidence", []):
                    with self.subTest(report=name, evidence=reference):
                        path = ROOT / reference
                        self.assertTrue(path.resolve().is_relative_to(ROOT))
                        self.assertTrue(path.is_file(), reference)

    def test_imported_counter_evidence_preserves_source_artifacts(self):
        mapping = json.loads((ROOT / "blitz/results/parity/followups/counterbytes/snapshot-paths.json").read_text())
        source = (ROOT / mapping["source_manifest"]).read_bytes()
        self.assertEqual(hashlib.sha256(source).hexdigest(), mapping["source_manifest_sha256"])
        manifest = json.loads(source)
        self.assertLessEqual(mapping["path_map"].keys(), manifest.keys())
        for name, expected in manifest.items():
            with self.subTest(artifact=name):
                path = ROOT / mapping["path_map"].get(name, name)
                self.assertTrue(path.resolve().is_relative_to(ROOT))
                data = path.read_bytes()
                self.assertEqual(len(data), expected["bytes"])
                self.assertEqual(hashlib.sha256(data).hexdigest(), expected["sha256"])


if __name__ == "__main__":
    unittest.main()
