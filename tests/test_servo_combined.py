import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_combined
from servo_score import PINS

LAST = PINS["patches"][-1]
# The saved full run comes from another platform and differs from this pair's baseline.
PARENT = ({"stage": LAST["name"], "sha256": "0"}, None,
          {name: ["FAIL", []] for name in "abcd"})


class CombinedTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = Path(tmp.name)
        self.out = self.data / "combined"
        for name, value in (("DATA", self.data), ("check_inventory", lambda rows: None),
                            ("local_runs", lambda: [PARENT])):
            change = patch.object(servo_combined, name, value)
            change.start()
            self.addCleanup(change.stop)

    def entry(self, name, text="patch"):
        path = self.data / "pending" / name
        path.mkdir(parents=True, exist_ok=True)
        (path / "servo.patch").write_text(text)

    def report(self, name, stage, statuses, processor="x86_64"):
        path = self.data / (name + ".json")
        path.write_text(json.dumps({
            "run_info": {"product": "servo", "browser_version": stage, "revision": PINS["wpt"], "os": "linux",
                         "os_version": "24.04", "processor": processor, "debug": False},
            "results": [{"test": "/" + test, "status": status, "subtests": []}
                        for test, status in statuses.items()],
        }))
        return path

    def save(self, repeats=(), **options):
        build = self.data / "build.json"
        build.write_text(json.dumps({"main": "f" * 40, "base": LAST["name"], "trees": {"servo": "e" * 40},
                                     "applied": [{"name": path.name}
                                                 for path in (self.data / "pending").iterdir()]}))
        before = {"a": "FAIL", "b": "PASS", "c": "TIMEOUT", "d": "PASS"}
        after = {"a": "PASS", "b": "FAIL", "c": "PASS", "d": "PASS"}
        servo_combined.save([self.report("before", LAST["name"], before)],
                            [self.report("after", servo_combined.STAGE, after, **options)], build,
                            [(self.report(f"left{n}", LAST["name"], left),
                              self.report(f"right{n}", servo_combined.STAGE, right))
                             for n, (left, right) in enumerate(repeats)], self.out)

    def test_a_saved_pair_loads_unchanged(self):
        self.assertIsNone(servo_combined.load(self.out))
        self.entry("one")
        self.save()
        index, data, before, after = servo_combined.load(self.out)
        self.assertEqual({test: row[0] for test, row in before.items()},
                         {"a": "FAIL", "b": "PASS", "c": "TIMEOUT", "d": "PASS"})
        self.assertEqual({test: row[0] for test, row in after.items()},
                         {"a": "PASS", "b": "FAIL", "c": "PASS", "d": "PASS"})
        self.assertEqual(servo_combined.repeated(data, before, after), ({"a", "c"}, {"b"}))

    def test_only_changes_that_every_repeat_reproduces_count(self):
        self.entry("one")
        self.save([({"a": "FAIL", "b": "PASS", "c": "TIMEOUT"}, {"a": "PASS", "b": "FAIL", "c": "PASS"}),
                   ({"a": "FAIL", "b": "FAIL", "c": "PASS"}, {"a": "PASS", "b": "FAIL", "c": "PASS"})])
        self.assertEqual(servo_combined.repeated(*servo_combined.load(self.out)[1:]), ({"a"}, set()))

    def test_another_platform_or_an_edited_report_is_refused(self):
        self.entry("one")
        with self.assertRaisesRegex(ValueError, "Different platforms"):
            self.save(processor="aarch64")
        self.save()
        path = self.out / servo_combined.INDEX
        path.write_text(json.dumps({**json.loads(path.read_text()), "sha256": "0"}))
        with self.assertRaisesRegex(ValueError, "combined report hash"):
            servo_combined.load(self.out)

    def test_later_and_edited_entries_keep_their_own_results(self):
        for name in ("one", "two"):
            self.entry(name)
        self.save()
        index = servo_combined.load(self.out)[0]
        self.assertEqual(servo_combined.coverage(index), (set(), {"one", "two"}, set()))
        self.entry("two", "edited")
        self.entry("three")
        self.assertEqual(servo_combined.coverage(index), (set(), {"one"}, {"two", "three"}))
        # A landed entry still counts as measured, but a dropped one leaves the run out of date.
        landed = {**index, "entries": {**index["entries"], LAST["name"]: "0"}}
        self.assertEqual(servo_combined.coverage(landed)[:2], ({LAST["name"]}, {"one"}))
        dropped = {**index, "entries": {**index["entries"], "dropped": "0"}}
        self.assertIsNone(servo_combined.coverage(dropped))
        # Unless the run also measured a landed stage that does the same.
        dropped["replaced"] = {"dropped": LAST["name"]}
        self.assertIsNone(servo_combined.coverage(dropped))
        dropped["entries"][LAST["name"]] = "0"
        self.assertEqual(servo_combined.coverage(dropped)[:2], ({LAST["name"]}, {"one"}))


if __name__ == "__main__":
    unittest.main()
