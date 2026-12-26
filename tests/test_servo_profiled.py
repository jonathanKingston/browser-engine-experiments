from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import servo_profiled
from servo_profiled import merge, ran

SHOWN = """Counters:
  _RNvNtCs1_9webrender5frame:
    Hash: 0x01
    Counters: 2
    Block counts: [12, 0]
  _RNvNtNtCs2_6script3dom4node:
    Hash: 0x02
    Counters: 3
    Block counts: [{counts}]
Total functions: 2
"""


class ProfiledTests(unittest.TestCase):
    def test_finds_functions_that_ran(self):
        self.assertTrue(ran(SHOWN.format(counts="0, 40, 0"), "6script3dom"))
        self.assertFalse(ran(SHOWN.format(counts="0, 0, 0"), "6script3dom"))
        self.assertFalse(ran(SHOWN.format(counts="1, 0, 0"), "6layout"))

    def test_a_recording_needs_the_processes_of_the_pages(self):
        with tempfile.TemporaryDirectory() as folder:
            raw = Path(folder)
            with self.assertRaisesRegex(ValueError, "No recording"):
                merge("llvm-profdata", raw, raw / "merged")
            (raw / "1.profraw").touch()
            with patch.object(servo_profiled.subprocess, "run"), \
                    patch.object(servo_profiled.subprocess, "check_output") as shown:
                shown.return_value = SHOWN.format(counts="0, 0, 0")
                with self.assertRaisesRegex(ValueError, "misses the processes"):
                    merge("llvm-profdata", raw, raw / "merged")
                shown.return_value = SHOWN.format(counts="7, 0, 0")
                merge("llvm-profdata", raw, raw / "merged")


if __name__ == "__main__":
    unittest.main()
