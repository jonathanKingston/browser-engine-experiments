import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_rebase as nightly
from setup import git


class NightlyTests(unittest.TestCase):
    """A real local main, remote and candidate. Only the model, builds and GitHub are stand-ins."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        directory = Path(temporary.name)
        self.repo = directory / "repo"
        self.remote = directory / "remote"
        self.out = self.repo / ".runs/servo-rebase"
        (self.out / "drift").mkdir(parents=True)
        (self.repo / "scripts").mkdir()
        (self.repo / "servo").mkdir()
        self.old, self.new, self.wpt = "1" * 40, "2" * 40, "3" * 40
        pins = {"servo": self.old, "wpt": self.wpt, "patches": [{"name": "fix"}]}
        (self.repo / "servo/pins.json").write_text(json.dumps(pins))
        (self.repo / ".gitignore").write_text(".runs/\n")
        (self.repo / "scripts/servo_rebase_record.py").write_text(
            "from pathlib import Path\nimport sys\n"
            "assert '--base' in sys.argv and '--report' in sys.argv\n"
            "Path('servo/pins.json').write_text('validated')\n")
        self.enterContext(patch.dict(os.environ, {
            "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "commit.gpgsign", "GIT_CONFIG_VALUE_0": "false",
            "GIT_AUTHOR_NAME": "Test", "GIT_COMMITTER_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.invalid", "GIT_COMMITTER_EMAIL": "test@example.invalid"}))
        git(self.repo, "init", "-q", "-b", "main")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-qm", "initial")
        git(directory, "clone", "--bare", "-q", str(self.repo), str(self.remote))
        git(self.repo, "remote", "add", "origin", str(self.remote))
        git(self.repo, "fetch", "-q", "origin")
        self.enterContext(patch.multiple(nightly, ROOT=self.repo, HISTORY=str(self.remote),
                                         REBASE=self.repo / "servo/rebase", PINS=pins, REBASES=[]))
        self.upstream = self.enterContext(patch.object(nightly, "upstream", return_value=self.new))
        self.targets = {"hyper": {"revision": "9" * 40}}
        self.enterContext(patch.object(nightly, "crate_targets", return_value=self.targets))
        self.drift = {"crates": {}, "series": {"stages": 1}, "upstream": {"servo": self.new},
                      "stages": [{"result": "resolved", "name": "fix"}]}
        self.resolve = self.enterContext(patch.object(nightly, "resolve_all",
                                                       return_value=(self.drift, ["a.html"])))
        self.validate = self.enterContext(patch.object(nightly, "validate", return_value=self.out / "report"))
        self.pr = None
        self.created = []
        self.github = self.enterContext(patch.object(nightly, "gh", side_effect=self.gh))

    def gh(self, *args):
        if args[:2] == ("pr", "list"):
            return json.dumps([self.pr] if self.pr else [])
        # Anything else, such as a merge, is a mistake.
        self.assertEqual(args[:2], ("pr", "create"))
        self.assertIsNone(self.pr)
        head = git(self.remote, "rev-parse", args[args.index("--head") + 1])
        self.created.append(head)
        self.pr = {"url": "pr/1", "state": "OPEN", "baseRefName": "main", "headRefOid": head,
                   "isCrossRepository": False, "isDraft": False,
                   "mergeable": "MERGEABLE", "statusCheckRollup": []}
        return self.pr["url"]

    def test_one_validated_pr_opened_once_and_never_merged(self):
        main = git(self.repo, "rev-parse", "HEAD")
        nightly.run(self.out, False)
        self.github.assert_not_called()
        self.assertEqual(self.resolve.call_args.args[1], {"servo": self.new, "wpt": self.wpt})
        self.assertEqual(self.resolve.call_args.kwargs["targets"], self.targets)
        self.validate.assert_called_once_with(self.out / "validation", self.out / "drift/series",
                                              ["a.html"], ["fix"])
        nightly.run(self.out, True)
        nightly.run(self.out, True)
        self.assertEqual(self.created, [self.pr["headRefOid"]])
        self.assertEqual(git(self.remote, "show", self.created[0] + ":servo/pins.json"), "validated")
        self.assertEqual(git(self.repo, "status", "--porcelain"), "")
        self.assertEqual(git(self.repo, "rev-parse", "HEAD"), main)
        self.assertEqual(git(self.remote, "rev-parse", "main"), main)
        self.assertEqual(self.validate.call_count, 1)
        self.assertEqual(self.upstream.call_count, 1)

    def test_a_broken_baseline_stops_before_validation_and_publication(self):
        self.resolve.side_effect = ValueError("check fails before fix")
        with self.assertRaisesRegex(ValueError, "check fails before fix"):
            nightly.run(self.out, True)
        self.validate.assert_not_called()
        self.github.assert_not_called()
        state = json.loads((self.out / "target.json").read_text())
        self.assertEqual(state["servo"], self.new)
        self.assertNotIn("commit", state)
        self.assertEqual(git(self.remote, "branch", "--list", "rebase/*"), "")

    def test_failed_validation_resumes_on_same_target_without_publishing(self):
        self.validate.side_effect = ValueError("lost passes")
        with self.assertRaisesRegex(ValueError, "lost passes"):
            nightly.run(self.out, True)
        self.github.assert_not_called()
        self.upstream.return_value = "4" * 40
        self.validate.side_effect = None
        nightly.run(self.out, True)
        self.assertEqual(self.resolve.call_args.args[1]["servo"], self.new)
        self.assertEqual(len(self.created), 1)

    def test_no_work_for_current_or_manual_rebase(self):
        self.upstream.return_value = self.old
        nightly.run(self.out, True)
        nightly.REBASE.mkdir()
        (nightly.REBASE / "target.json").write_text("{}")
        self.upstream.return_value = self.new
        nightly.run(self.out, True)
        self.resolve.assert_not_called()
        self.github.assert_not_called()

    def test_refuse_an_unexpected_pr_and_never_reopen_a_closed_one(self):
        nightly.run(self.out, True)
        original = self.pr.copy()
        for change in ({"headRefOid": "5" * 40}, {"baseRefName": "fork"},
                       {"isDraft": True}, {"isCrossRepository": True}):
            self.pr = {**original, **change}
            with self.assertRaisesRegex(ValueError, "Unexpected pull request"):
                nightly.run(self.out, True)
        self.pr = {**original, "state": "CLOSED"}
        nightly.run(self.out, True)
        nightly.run(self.out, True)
        self.assertEqual(len(self.created), 1)

    def test_report_ci_failures_and_conflicts(self):
        nightly.run(self.out, True)
        self.pr["statusCheckRollup"] = [{"name": "ci-ok", "status": "COMPLETED", "conclusion": "FAILURE"}]
        with self.assertRaisesRegex(ValueError, "ci-ok ended with FAILURE"):
            nightly.run(self.out, True)
        self.pr["statusCheckRollup"] = []
        self.pr["mergeable"] = "CONFLICTING"
        with self.assertRaisesRegex(ValueError, "conflicts with main"):
            nightly.run(self.out, True)
        self.assertEqual(len(self.created), 1)

    def test_failed_push_keeps_the_validated_commit_for_a_retry(self):
        hook = self.remote / "hooks/pre-receive"
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)
        with self.assertRaises(subprocess.CalledProcessError):
            nightly.run(self.out, True)
        self.assertIsNone(self.pr)
        hook.unlink()
        nightly.run(self.out, True)
        self.assertEqual(len(self.created), 1)
        self.assertEqual(self.validate.call_count, 1)

    def test_changed_pins_during_validation_stop_publication(self):
        def advance(*args):
            git(self.remote.parent, "clone", "-q", str(self.remote), "other")
            other = self.remote.parent / "other"
            (other / "servo/pins.json").write_text("{}")
            git(other, "commit", "-qam", "another stage")
            git(other, "push", "-q", "origin", "main")
            return self.out / "report"
        self.validate.side_effect = advance
        with self.assertRaisesRegex(ValueError, "main changed"):
            nightly.run(self.out, True)
        self.github.assert_not_called()

    def test_incomplete_series_and_dirty_checkout_cannot_publish(self):
        self.drift["series"]["stages"] = 0
        with self.assertRaisesRegex(ValueError, "incomplete"):
            nightly.run(self.out, True)
        (self.repo / "untracked").touch()
        with self.assertRaisesRegex(ValueError, "clean checkout"):
            nightly.run(self.out, True)
        self.validate.assert_not_called()
        self.github.assert_not_called()

    def test_model_starts_only_if_needed_and_stops_even_on_error(self):
        with patch.object(subprocess, "run") as probe, patch.object(subprocess, "Popen") as server:
            with nightly.model_server(self.out, 9876):
                probe.assert_not_called()
            probe.return_value.returncode = 0
            with nightly.model_server(self.out, 9876) as (_, start):
                start()
            server.assert_not_called()
            probe.side_effect = [subprocess.CompletedProcess([], 1), subprocess.CompletedProcess([], 0)]
            server.return_value.poll.return_value = None
            with self.assertRaisesRegex(ValueError, "failed"):
                with nightly.model_server(self.out, 9876) as (_, start):
                    start()
                    raise ValueError("failed")
            server.return_value.terminate.assert_called_once()


if __name__ == "__main__":
    unittest.main()
