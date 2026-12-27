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
    def test_continuous_recording_uses_the_host_page_size_on_macos(self):
        with patch.object(sys, "platform", "darwin"), patch.object(servo_profiled.os, "sysconf", return_value=16384):
            flags = servo_profiled.continuous_flags()
        for name in ("cnts", "bits", "data"):
            self.assertIn(f"-Clink-arg=-Wl,-sectalign,__DATA,__llvm_prf_{name},4000", flags)
        with patch.object(sys, "platform", "linux"):
            self.assertEqual(servo_profiled.continuous_flags(),
                             ["-Cllvm-args=-disable-vp=true", "-Cllvm-args=-runtime-counter-relocation"])

    def test_finds_functions_that_ran(self):
        self.assertTrue(ran(SHOWN.format(counts="0, 40, 0"), "6script3dom"))
        self.assertFalse(ran(SHOWN.format(counts="0, 0, 0"), "6script3dom"))
        self.assertFalse(ran(SHOWN.format(counts="1, 0, 0"), "6layout"))

    def test_record_requires_every_round_to_finish(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            sample = '{"status":"ok","scores":{"TodoMVC":123}}\n'

            def write(cmd, **kwargs):
                self.assertEqual(cmd[-2:], ["--only", "TodoMVC"])
                self.assertEqual(kwargs["env"]["LLVM_PROFILE_FILE"], f"{root}/raw/%c%p.profraw")
                (root / "record.jsonl").write_text("{}\n" + sample + last)

            with patch.object(servo_profiled.subprocess, "run", side_effect=write):
                for last in ("", '{"status":"timeout"}', '{"status":"ok","scores":{}}'):
                    with self.assertRaisesRegex(ValueError, "training run"):
                        servo_profiled.record("servo", root / "raw", root, "TodoMVC", 2)
                last = sample
                servo_profiled.record("servo", root / "raw", root, "TodoMVC", 2)

    def test_use_checks_the_profile_and_matches_the_recording_flags(self):
        with tempfile.TemporaryDirectory() as folder:
            merged = Path(folder).resolve() / "stage.profdata"
            with patch.object(sys, "argv", ["servo_profiled", "--out", folder, "--use", str(merged)]), \
                    patch.object(servo_profiled, "prepare", return_value="stage"), \
                    patch.object(servo_profiled, "profdata", return_value="llvm-profdata"), \
                    patch.object(servo_profiled.subprocess, "check_output") as shown, \
                    patch.object(servo_profiled, "build") as build:
                shown.return_value = SHOWN.format(counts="0, 0, 0")
                with self.assertRaisesRegex(ValueError, "no counts"):
                    servo_profiled.main()
                build.assert_not_called()
                shown.return_value = SHOWN.format(counts="0, 2, 0")
                build.return_value = merged.parent / "stage-optimized"
                build.return_value.touch()
                servo_profiled.main()
                self.assertEqual(build.call_args.kwargs["rustflags"],
                                 [f"-Cprofile-use={merged}", "-Cllvm-args=-disable-vp=true"])
                self.assertTrue((merged.parent / "profiled/stage-profiled").exists())

    def test_a_recording_needs_the_processes_of_the_pages(self):
        with tempfile.TemporaryDirectory() as folder:
            raw = Path(folder)
            with self.assertRaisesRegex(ValueError, "No recording"):
                merge("llvm-profdata", raw, raw / "merged")
            (raw / "1.profraw").touch()
            (raw / "merged").write_text("keep")
            with patch.object(servo_profiled.subprocess, "run", side_effect=lambda args, **kw: args[3].write_text("new")), \
                    patch.object(servo_profiled.subprocess, "check_output") as shown:
                shown.return_value = SHOWN.format(counts="0, 0, 0")
                with self.assertRaisesRegex(ValueError, "misses the processes"):
                    merge("llvm-profdata", raw, raw / "merged")
                self.assertEqual((raw / "merged").read_text(), "keep")
                shown.return_value = SHOWN.format(counts="7, 0, 0")
                merge("llvm-profdata", raw, raw / "merged")
                self.assertEqual((raw / "merged").read_text(), "new")


if __name__ == "__main__":
    unittest.main()
