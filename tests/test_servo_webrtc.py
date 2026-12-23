from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from servo_webrtc import ancestors, stacks


class StacksTest(unittest.TestCase):
    # Two stacks fork after "b", and "other" does not touch the crate.
    parents = {"a": {"landed"}, "b": {"a"}, "other": {"b"}, "c": {"other"}, "d": {"b"}}
    touching = ["a", "b", "c", "d"]

    def test_ancestors_stop_at_landed_stages(self):
        self.assertEqual(ancestors("c", self.parents), {"a", "b", "other", "c"})

    def test_only_stacks_with_a_changed_entry_run(self):
        self.assertEqual(stacks(self.parents, self.touching), ["c", "d"])
        self.assertEqual(stacks(self.parents, self.touching, {"d"}), ["d"])
        self.assertEqual(stacks(self.parents, self.touching, {"b"}), ["c", "d"])
        self.assertEqual(stacks(self.parents, self.touching, set()), [])


if __name__ == "__main__":
    unittest.main()
