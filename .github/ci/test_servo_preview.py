"""Run with python3 -I -m unittest discover -s .github/ci."""
from contextlib import redirect_stdout
import io
import json
import unittest
from unittest.mock import patch

import servo_preview as preview


BASE, HEAD, TREE, MERGE, TESTED, OLD = (c * 40 for c in "abcdef")
REPO = "example/engine"


def step(name, number):
    return {"name": name, "number": number, "status": "completed", "conclusion": "success"}


def page(name, items):
    return {"total_count": len(items), name: items}


class PreviewTests(unittest.TestCase):
    def setUp(self):
        self.merge = f"{MERGE} {BASE} {HEAD} {TREE}"
        self.refs = {"heads/main": BASE, "pull/7/head": HEAD, "pull/7/merge": MERGE}
        self.changed = "servo/pins.json"
        self.run = {"path": ".github/workflows/servo.yml", "event": "pull_request",
                    "id": 42, "run_attempt": 2, "run_number": 18, "head_sha": HEAD,
                    "status": "completed", "conclusion": "success"}
        self.runs = page("workflow_runs", [self.run])
        self.after_commit = None
        self.commit = {"sha": TESTED, "parents": [{"sha": BASE}, {"sha": HEAD}], "tree": {"sha": TREE}}
        self.jobs = []
        for role, task in preview.REQUIRED.items():
            steps = [step(f"PR 7 checkout {TESTED}", 3), step(task, 5)]
            if role == "previous":
                steps.insert(1, step(preview.DISCOVER, 4))
            self.jobs.append({"run_id": 42, "run_attempt": 2, "name": role, "head_sha": HEAD,
                              "status": "completed", "conclusion": "success", "steps": steps})

    def read(self, *args):
        if args[:2] == ("git", "rev-parse"):
            return self.merge
        if args[:2] == ("git", "diff-tree"):
            return self.changed
        if args[:2] == ("git", "ls-remote"):
            return "\n".join(f"{sha}\trefs/{ref}" for ref, sha in self.refs.items())
        self.assertEqual(args[:2], ("gh", "api"))
        self.assertTrue(args[2].startswith(f"repos/{REPO}/"))
        path = args[2].removeprefix(f"repos/{REPO}/")
        if path == f"actions/runs?head_sha={HEAD}&event=pull_request&per_page=100":
            return json.dumps(self.runs)
        if path == f"actions/runs/42/attempts/2/jobs?per_page=100":
            return json.dumps(page("jobs", self.jobs))
        self.assertEqual(path, f"git/commits/{TESTED}")
        if self.after_commit is not None:
            self.runs = page("workflow_runs", self.after_commit)
        return json.dumps(self.commit)

    def check(self):
        with patch.object(preview, "read", self.read), redirect_stdout(io.StringIO()):
            preview.check(REPO, 7, HEAD, "main")

    def test_same_parents_and_tree_can_have_a_new_merge_commit(self):
        self.assertNotEqual(MERGE, TESTED)
        self.check()

    def test_missing_run_only_allowed_when_no_servo_paths_changed(self):
        self.runs = page("workflow_runs", [])
        with self.assertRaises(ValueError):
            self.check()
        self.changed = ""
        self.check()

    def test_latest_successful_attempt_must_still_match_after_commit_lookup(self):
        for label, runs in [
                ("rerun in progress", [dict(self.run, run_attempt=3, status="in_progress", conclusion=None)]),
                ("rerun completed", [dict(self.run, run_attempt=3)]),
                ("new run", [dict(self.run, id=43, run_number=19), self.run]),
                ("no longer complete", [dict(self.run, status="queued", conclusion=None)]),
                ("failed", [dict(self.run, conclusion="failure")]),
                ("missing", [])]:
            with self.subTest(label):
                self.runs = page("workflow_runs", [self.run])
                self.after_commit = runs
                with self.assertRaises(ValueError):
                    self.check()

    def test_each_live_ref_must_match(self):
        for key in list(self.refs):
            with self.subTest(key), patch.dict(self.refs, {key: OLD}), self.assertRaises(ValueError):
                self.check()
        del self.refs["pull/7/merge"]
        with self.assertRaises(ValueError):
            self.check()

    def test_wrong_checkout_head_base_tree_or_parent_order(self):
        for parents in [[OLD, HEAD], [BASE, OLD], [HEAD, BASE], [BASE], [BASE, HEAD, OLD]]:
            with self.subTest(parents), patch.dict(self.commit, parents=[{"sha": s} for s in parents]):
                with self.assertRaises(ValueError):
                    self.check()
        self.commit["tree"]["sha"] = OLD
        with self.assertRaises(ValueError):
            self.check()

    def test_green_metadata_without_checkout_is_insufficient(self):
        self.jobs[0]["steps"].pop(0)
        with self.assertRaises(ValueError):
            self.check()

    def test_mixed_job_attempts_checkouts_and_skipped_tests(self):
        for target, change in [
                (self.run, {"head_sha": OLD}), (self.run, {"conclusion": "failure"}),
                (self.jobs[0], {"run_attempt": 1}), (self.jobs[1], {"run_id": 41}),
                (self.jobs[0]["steps"][0], {"name": f"PR 7 checkout {OLD}"}),
                (self.jobs[0]["steps"][0], {"name": f"PR 8 checkout {TESTED}"}),
                (self.jobs[0]["steps"][0], {"conclusion": "skipped"}),
                (self.jobs[1]["steps"][1], {"conclusion": "skipped"}),
                (self.runs, {"total_count": 101})]:
            with self.subTest(change), patch.dict(target, change), self.assertRaises(ValueError):
                self.check()

    def test_no_credit_for_a_partial_or_duplicate_set(self):
        self.jobs[2] = self.jobs[1]
        with self.assertRaises(ValueError):
            self.check()
        self.jobs.pop()
        with self.assertRaises(ValueError):
            self.check()
