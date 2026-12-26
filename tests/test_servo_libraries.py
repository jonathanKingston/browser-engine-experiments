import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_libraries as libraries


class LibraryResults(unittest.TestCase):
    def setUp(self):
        self.build = {"commit": "1" * 40, "tree": "2" * 40, "pin": "3" * 40,
                      "trees": {"servo": "4" * 40}, "sha256": "5" * 64}

    def test_no_run_leaves_all_steps_unmeasured(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(libraries, "SAVED", Path(folder) / "missing"):
            data = libraries.load()
        self.assertIsNone(data["build"])
        self.assertEqual([row["missing"] for row in data["apps"]], [41, 38, 38, 38, 34])
        self.assertTrue(all(row["svg"] is None for row in data["apps"]))

    def test_flakes_and_missing_steps_do_not_count_as_passes_or_failures(self):
        rows = [["react", "first-render", 1, 0], ["react", "svg-geometry", 3, 1],
                ["react", "relayout", 3, 2], ["react", "intersection", 3, 3]]
        result = libraries.summary({"build": self.build, "steps": rows})
        self.assertEqual(result["build"], self.build)
        self.assertEqual(result["apps"][0], {"name": "React", "passed": 1, "total": 41, "missing": 37,
                                             "failed": ["intersection"], "flaky": {"svg-geometry": 1, "relayout": 2},
                                             "svg": 1})
        self.assertEqual(result["apps"][1]["missing"], 38)

    def test_only_the_same_applied_trees_are_current(self):
        build = {**self.build, "pin": libraries.PINS["servo"], "trees": libraries.PINS["patches"][-1]["trees"]}
        self.assertTrue(libraries.summary({"build": build, "steps": []})["current"])
        build["trees"] = {**build["trees"], "stylo": "0" * 40}
        self.assertFalse(libraries.summary({"build": build, "steps": []})["current"])

    def test_reject_duplicates_dev_apps_unknown_steps_and_invalid_retries(self):
        first = ["react", "first-render", 1, 0]
        for row in (first, ["react-dev", "first-render", 1, 0], ["vue", "unknown", 1, 0],
                    ["jquery", "svg-geometry", 1, 1], ["svelte", "relayout", 3, 4]):
            with self.subTest(row=row), self.assertRaises(ValueError):
                libraries.summary({"build": self.build, "steps": [first, row]})
        with self.assertRaises(ValueError):
            libraries.summary({"build": {**self.build, "sha256": "unknown"}, "steps": [first]})

    def test_binary_replacement_and_incomplete_output_cannot_be_saved(self):
        with (tempfile.TemporaryDirectory() as folder, patch.object(libraries, "git", return_value="commit tree"),
              patch.object(libraries.replay_servo, "prepare", return_value="base"),
              patch.object(libraries.replay_servo, "build"), patch.object(libraries.subprocess, "run")):
            out = Path(folder)
            (out / "library-steps.json").write_text(json.dumps({"servo": []}))
            with patch.object(libraries, "digest", side_effect=["a", "b"]), self.assertRaisesRegex(ValueError, "changed"):
                libraries.run(out, 1)
            with (patch.object(libraries, "digest", return_value=self.build["sha256"]),
                  patch.object(libraries, "git", return_value="1" * 40 + " " + "2" * 40),
                  self.assertRaisesRegex(ValueError, "Incomplete")):
                libraries.run(out, 1)

    def test_one_browser_with_private_home_and_no_score_for_startup_failure(self):
        def launch(command, **kwargs):
            if command[0] == "node":
                return
            self.assertEqual(command[1], libraries.LIBRARIES / "run.py")
            self.assertEqual(command.count("--browser"), 1)
            self.assertEqual(command[command.index("--apps") + 1:command.index("--repeat")], list(libraries.ALL))
            home = Path(kwargs["env"]["HOME"])
            self.assertEqual(home.parent, out)
            self.assertTrue(home.is_dir())
            Path(command[-1]).write_text(json.dumps({"servo": [{"reason": "CRASH OR HANG: could not start: config"}]}))

        with (tempfile.TemporaryDirectory() as folder, patch.object(libraries, "git", return_value="commit tree"),
              patch.object(libraries.replay_servo, "prepare", return_value="base"),
              patch.object(libraries.replay_servo, "build"), patch.object(libraries.subprocess, "run", launch),
              patch.object(libraries, "digest", return_value="stable"), self.assertRaisesRegex(ValueError, "startup")):
            out = Path(folder)
            libraries.run(out, 1)


if __name__ == "__main__":
    unittest.main()
