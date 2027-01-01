"""Build a stage with a compiler profile, as Chrome, Firefox and Safari do for their releases.

  git clone https://github.com/WebKit/Speedometer.git .runs/ext/speedometer
  servo_profiled.py --out OUT --through STAGE

This builds Servo three times as long as usual: once with counters, then again with what
they recorded while Speedometer ran. The result is OUT/profiled/STAGE-profiled, to time
beside STAGE-optimized. Only the Rust code uses the profile. SpiderMonkey comes from the
published library.

--record stops after the recording and --use builds with an earlier one. --only picks the
Speedometer suites to record, so that the others can show what the profile does for code
that it has not seen.
"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

from replay_servo import PINS, build, prepare
from servo_benchmarks import SOURCES
from setup import ROOT

# Servo is killed after a run, so its counters go to a file as they count. On Linux that needs
# relocated counters. On a Mac the file is mapped over the counters, so their sections have to start
# on a page. Clang tells the linker so, and rustc doesn't. Nowhere does it work with the values that
# LLVM records for calls and copies.
CONTINUOUS = ["-Cllvm-args=-disable-vp=true",
              *(["-Cllvm-args=-runtime-counter-relocation"] if sys.platform == "linux" else []),
              *([f"-Clink-arg=-Wl,-sectalign,__DATA,__llvm_prf_{section},0x4000"
                 for section in ("cnts", "bits", "data")] if sys.platform == "darwin" else [])]


def profdata(engine):
    """Rust's own llvm-profdata, which reads the format that its compiler writes."""
    def rustc(*args):
        return subprocess.check_output(["rustc", *args], cwd=engine, text=True).strip()
    tool = Path(rustc("--print", "sysroot")) / "lib/rustlib" / rustc("--print", "host-tuple") / "bin/llvm-profdata"
    if not tool.exists():
        raise ValueError(f"{tool} is missing. Run `rustup component add llvm-tools` in {engine}")
    return tool


def record(binary, raw, source, only, iterations):
    """Run Speedometer in a build with counters. Every process of Servo writes a file to raw."""
    command = [sys.executable, ROOT / "scripts/servo_benchmarks.py", "--suite", "speedometer", "--source", source,
               "--busy", "--rounds", str(iterations), "--out", raw.parent / "record.jsonl",
               "--browser", f"recording={binary}", *(["--only", only] if only else [])]
    (raw.parent / "record.jsonl").unlink(missing_ok=True)
    subprocess.run(command, check=True, env=dict(os.environ, LLVM_PROFILE_FILE=f"{raw}/%c%p.profraw"))


def merge(tool, raw, merged):
    files = sorted(raw.glob("*.profraw"))
    if not files:
        raise ValueError(f"No recording in {raw}")
    subprocess.run([tool, "merge", "-o", merged, *files], check=True)
    shown = subprocess.check_output([tool, "show", "--all-functions", "--counts", merged], text=True)
    # Pages have processes of their own. Without their files, the compiler would take all of script and
    # layout for unused code, and the build would be slower than one without a profile.
    if not ran(shown, "6script3dom"):
        raise ValueError("The recording has no counts for the DOM, so it misses the processes of the pages")


def ran(shown, name):
    """Whether llvm-profdata shows a count for a function with this in its symbol."""
    inside = False
    for line in shown.splitlines():
        if line.startswith("  ") and not line.startswith("   "):
            inside = name in line
        elif inside and "Block counts:" in line and line.strip("] ").split("[")[1].strip("0, "):
            return True
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True, help="directory of replay_servo.py")
    parser.add_argument("--through", help="stage to build, by default the last one")
    parser.add_argument("--speedometer", type=Path, default=ROOT / ".runs/ext/speedometer",
                        help=f"clone of Speedometer at {SOURCES['speedometer'][:12]}")
    parser.add_argument("--only", help="regular expression for the names of suites to record")
    parser.add_argument("--rounds", type=int, default=1, help="runs of Speedometer to record (default: 1)")
    parser.add_argument("--jobs", type=int, default=12)
    parser.add_argument("--webrtc", help="WebRTC backend, as for replay_servo.py")
    step = parser.add_mutually_exclusive_group()
    step.add_argument("--record", action="store_true", help="only record, and print the profile")
    step.add_argument("--use", type=Path, metavar="FILE", help="build with this profile")
    args = parser.parse_args()
    out = args.out.resolve()
    work = out / "profiled"
    work.mkdir(parents=True, exist_ok=True)
    stage = prepare(out, None, args.through, PINS, False, None)
    merged = args.use and args.use.resolve()
    tool = profdata(out / "servo")
    if not merged:
        raw = work / "raw"
        shutil.rmtree(raw, ignore_errors=True)
        raw.mkdir()
        merged = work / f"{stage}.profdata"
        # Build scripts run with counters too. Their files don't matter.
        os.environ["LLVM_PROFILE_FILE"] = os.devnull
        counting = build(out, stage, args.jobs, optimized=True, webrtc=args.webrtc, target=work / "recording",
                         rustflags=[f"-Cprofile-generate={raw}", *CONTINUOUS])
        record(counting, raw, args.speedometer.resolve(), args.only, args.rounds)
        merge(tool, raw, merged)
        print(merged)
    if not args.record:
        built = build(out, stage, args.jobs, optimized=True, webrtc=args.webrtc, target=work / "using",
                      rustflags=[f"-Cprofile-use={merged}"])
        final = work / built.name.replace("-optimized", "-profiled")
        shutil.copy2(built, final)
        print(final)


if __name__ == "__main__":
    main()
