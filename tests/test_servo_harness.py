import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import replay_servo_harness as harness
from servo_results import read, save_pair
from servo_score import PINS
from setup import RESOURCES, TABLES, WPT_PATHS, check_wpt, git


class HarnessReplayTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "source"
        self.source.mkdir()
        self.out = self.root / "replay"
        self.data = self.root / "data"
        self.data.mkdir()
        git(self.source, "init", "-q")
        for directory in TABLES + RESOURCES + WPT_PATHS:
            path = self.source / directory
            path.mkdir(parents=True, exist_ok=True)
            (path / ".keep").touch()
        source = self.source / "servo.py"
        source.write_text("original\n")
        git(self.source, "add", ".")
        git(self.source, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
            "-c", "commit.gpgsign=false", "commit", "-qm", "base")
        revision = git(self.source, "rev-parse", "HEAD")
        pristine = git(self.source, "write-tree")
        tests = self.source / "tests.py"
        tests.write_text("the same tests\n")
        git(self.source, "add", "tests.py")
        base = git(self.source, "write-tree")
        source.write_text("fixed\n")
        git(self.source, "add", "servo.py")
        after = git(self.source, "write-tree")
        raw = (git(self.source, "diff", "--cached", "--binary") + "\n").encode()
        (self.data / "servoprocess.patch").write_bytes(raw)
        self.pins = {
            "wpt": revision, "patch": "servoprocess.patch",
            "patch_sha256": hashlib.sha256(raw).hexdigest(), "tests": "tests.py",
            "tests_sha256": hashlib.sha256(tests.read_bytes()).hexdigest(),
            "trees": {"pristine": pristine, "base": base, "servoprocess": after},
        }
        (self.data / "pins.json").write_text(json.dumps(self.pins))
        replacement = patch.object(harness, "DATA", self.data)
        replacement.start()
        self.addCleanup(replacement.stop)

    def test_two_stages_keep_tests_identical_and_leave_source_untouched(self):
        source_state = git(self.source, "status", "--porcelain")
        harness.prepare(self.out, self.source, "base")
        self.assertEqual((self.out / "servo.py").read_text(), "original\n")
        tests = (self.out / "tests.py").read_bytes()
        harness.prepare(self.out, through="servoprocess")
        harness.prepare(self.out, through="servoprocess")
        self.assertEqual((self.out / "servo.py").read_text(), "fixed\n")
        self.assertEqual((self.out / "tests.py").read_bytes(), tests)
        self.assertEqual(git(self.out, "rev-parse", "HEAD"), self.pins["wpt"])
        self.assertEqual(git(self.source, "status", "--porcelain"), source_state)

    def test_changed_patch_is_rejected_before_creating_a_checkout(self):
        (self.data / "servoprocess.patch").write_text("changed\n")
        with self.assertRaisesRegex(ValueError, "patch hash"):
            harness.prepare(self.out, self.source)
        self.assertFalse(self.out.exists())

    def test_unknown_index_and_earlier_stage_do_not_reset_the_checkout(self):
        harness.prepare(self.out, self.source)
        with self.assertRaisesRegex(ValueError, "earlier harness stage"):
            harness.prepare(self.out, through="base")
        (self.out / "keep.txt").write_text("user change\n")
        git(self.out, "add", "keep.txt")
        tree = git(self.out, "write-tree")
        with self.assertRaisesRegex(ValueError, "Unexpected staged WPT tree"):
            harness.prepare(self.out)
        self.assertEqual(git(self.out, "write-tree"), tree)
        self.assertEqual((self.out / "keep.txt").read_text(), "user change\n")

    def test_runner_requires_opt_in_and_rejects_other_changes(self):
        harness.prepare(self.out, self.source)
        with self.assertRaisesRegex(SystemExit, "clean WPT checkout"):
            check_wpt(self.out, self.pins["wpt"], full=True)
        self.assertEqual(harness.check_harness(self.out, self.pins["wpt"]), self.out)
        for name in ("servo.py", "untracked.txt"):
            path = self.out / name
            previous = path.read_bytes() if path.exists() else None
            path.write_text("keep this change\n")
            with self.subTest(name=name), self.assertRaisesRegex(SystemExit, "no other changes"):
                harness.check_harness(self.out, self.pins["wpt"])
            self.assertEqual(path.read_text(), "keep this change\n")
            if previous is None:
                path.unlink()
            else:
                path.write_bytes(previous)

    def test_revision_and_full_inventory_checks_still_apply(self):
        harness.prepare(self.out, self.source)
        with self.assertRaisesRegex(ValueError, "different WPT revisions"):
            harness.check_harness(self.out, "0" * 40)
        with self.assertRaisesRegex(SystemExit, "clean WPT checkout"):
            check_wpt(self.out, "0" * 40, tree=self.pins["trees"]["servoprocess"])
        git(self.out, "config", "core.sparseCheckout", "true")
        with self.assertRaisesRegex(SystemExit, "full checkout"):
            harness.check_harness(self.out, self.pins["wpt"])


class FlowControlTests(unittest.TestCase):
    def test_patch_changes_only_the_server_and_its_tests(self):
        pins = harness.manifest("h2flow")
        self.assertEqual(pins["wpt"], PINS["wpt"])
        text = (harness.DATA / pins["patch"]).read_text()
        self.assertEqual(sorted(re.findall(r"^diff --git a/(\S+) b/\S+$", text, re.MULTILINE)),
                         [pins["tests"], "tools/wptserve/wptserve/server.py"])

    def test_results_from_different_harnesses_are_not_compared(self):
        with tempfile.TemporaryDirectory() as directory:
            def report(stage, **extra):
                path = Path(directory) / f"{stage}{len(extra)}.json"
                path.write_text(json.dumps({
                    "run_info": {"product": "servo", "browser_version": stage, "revision": PINS["wpt"],
                                 "os": "linux", "processor": "x86_64", "os_version": "1", "debug": False,
                                 **extra},
                    "results": [{"test": "/a.html", "status": "PASS"}]}))
                return path

            before, after = report("before"), report("after", harness="h2flow")
            self.assertNotIn("harness", read([before], "before")[1])
            with self.assertRaisesRegex(ValueError, "Different platforms"):
                save_pair(before, after, ["before", "after"])
            with self.assertRaisesRegex(ValueError, "Different platforms"):
                save_pair(before, report("after", multiprocess=True, x=1), ["before", "after"])
            with self.assertRaisesRegex(ValueError, "Different platforms"):
                save_pair(before, report("after", webrtc="libwebrtc", x=1, y=2), ["before", "after"])
            saved = save_pair(report("before", harness="h2flow"), after, ["before", "after"])
            self.assertEqual(saved["platform"]["harness"], "h2flow")


class ReleaseActionsTests(unittest.TestCase):
    def test_patch_changes_only_the_executor_and_its_tests(self):
        for name, executor in (("releaseactions", "executorwebdriver"), ("reftestactions", "executorservo")):
            with self.subTest(name=name):
                pins = harness.manifest(name)
                self.assertEqual(pins["wpt"], PINS["wpt"])
                text = (harness.DATA / pins["patch"]).read_text()
                self.assertEqual(sorted(re.findall(r"^diff --git a/(\S+) b/\S+$", text, re.MULTILINE)),
                                 [f"tools/wptrunner/wptrunner/executors/{executor}.py", pins["tests"]])


class UnhandledRejectionTests(unittest.TestCase):
    def test_patch_changes_only_the_wrapper_and_its_tests(self):
        pins = harness.manifest("unhandledrejections")
        self.assertEqual(pins["wpt"], PINS["wpt"])
        text = (harness.DATA / pins["patch"]).read_text()
        self.assertEqual(sorted(re.findall(r"^diff --git a/(\S+) b/\S+$", text, re.MULTILINE)),
                         ["infrastructure/metadata/" + pins["tests"] + ".ini", pins["tests"],
                          "resources/test262/README.md", "resources/test262/test262-reporter.js"])


class HarnessEvidenceTests(unittest.TestCase):
    def test_preserved_patch_driver_and_paired_evidence(self):
        pins = harness.manifest()
        evidence = harness.DATA / "evidence"
        record = json.loads((evidence / "servoprocess.json").read_text())
        self.assertEqual(record["base"], pins["wpt"])
        self.assertEqual(record["replayed_tree"], pins["trees"]["servoprocess"])
        self.assertEqual(record["servoprocess.patch"], pins["patch_sha256"])

        def read(name):
            if name.endswith(".log"):
                return gzip.decompress((evidence / (name + ".gz")).read_bytes())
            return (evidence / name).read_bytes()

        for name in ("before.log", "after.log", "run_lifecycle.py", "servoprocess.txt"):
            self.assertEqual(hashlib.sha256(read(name)).hexdigest(), record[name])
        self.assertEqual((evidence / "servoprocess.txt").read_text().strip(), pins["tests"])
        patch_text = (harness.DATA / pins["patch"]).read_text()
        paths = re.findall(r"^diff --git a/(\S+) b/\S+$", patch_text, re.MULTILINE)
        self.assertEqual(paths, [record["source"], record["tests"]])
        test_source = "\n".join(line[1:] for line in patch_text.splitlines()
                                if line.startswith("+") and not line.startswith("+++"))
        # Select only the new test file, after the source diff's additions.
        test_source = test_source[test_source.index("# mypy: allow-untyped-defs"):] + "\n"
        self.assertEqual(hashlib.sha256(test_source.encode()).hexdigest(), pins["tests_sha256"])
        names = set(re.findall(r"^def (test_\w+)\(", test_source, re.MULTILINE))
        failures = set(re.findall(r"^FAILED .*::(test_\w+)",
                                  read("before.log").decode(), re.MULTILINE))
        self.assertEqual(len(names), 11)
        self.assertEqual(len(failures), 8)
        self.assertLessEqual(failures, names)
        with (evidence / "outcomes.csv").open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), len(names))
        self.assertEqual({row["test"] for row in rows}, names)
        for row in rows:
            self.assertEqual(row["before"], "FAIL" if row["test"] in failures else "PASS")
            self.assertEqual(row["after"], "PASS")
        self.assertEqual((record["before_passed"], record["after_passed"]), (3, 11))
        self.assertEqual((record["wpt_urls_run"], record["engine_builds"]), (0, 0))
        self.assertIn("11 passed", read("after.log").decode())


if __name__ == "__main__":
    unittest.main()
