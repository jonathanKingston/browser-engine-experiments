"""Build a stage with a compiler profile, as Chrome, Firefox and Safari do for their releases.

  git clone https://github.com/WebKit/Speedometer.git .runs/ext/speedometer
  servo_profiled.py --out OUT --through STAGE

This builds Servo twice, once with counters and again with what they recorded while
Speedometer ran. The result is OUT/profiled/STAGE-profiled, to time
beside STAGE-optimized. Only the Rust code uses the profile. SpiderMonkey follows
the normal replay build, using the published library when it matches the host.

--record stops after the recording and --use builds with an earlier one. --only picks the
Speedometer suites to record, so that the others can show what the profile does for code
that it has not seen.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from replay_servo import PINS, build, prepare
from servo_benchmarks import SOURCES
from setup import ROOT

# Continuous recording omits call targets and memory operation sizes. The
# consuming build must use the same schema or LLVM reports stale value sites.
NO_VALUES = "-Cllvm-args=-disable-vp=true"


def continuous_flags():
    """The harness stops Servo at the end of a run. Write counters as they change."""
    flags = [NO_VALUES]
    if sys.platform == "linux":
        flags.append("-Cllvm-args=-runtime-counter-relocation")
    elif sys.platform == "darwin":
        # LLVM maps the counters over these Mach-O sections. The Mac linker
        # otherwise aligns them to as little as one byte, leaving empty counts.
        page = os.sysconf("SC_PAGESIZE")
        for section in ("cnts", "bits", "data"):
            flags.append(f"-Clink-arg=-Wl,-sectalign,__DATA,__llvm_prf_{section},{page:x}")
    return flags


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
    _, *rounds = map(json.loads, (raw.parent / "record.jsonl").read_text().splitlines())
    if len(rounds) != iterations or any(r["status"] != "ok" or not r["scores"] for r in rounds):
        raise ValueError("The training run did not finish. See record.jsonl")


def merge(tool, raw, merged):
    files = sorted(raw.glob("*.profraw"))
    if not files:
        raise ValueError(f"No recording in {raw}")
    with tempfile.TemporaryDirectory(dir=merged.parent) as folder:
        candidate = Path(folder) / merged.name
        subprocess.run([tool, "merge", "-o", candidate, *files], check=True)
        check_counts(tool, candidate)
        candidate.replace(merged)


def check_counts(tool, profile):
    # A recording of the main process alone marks script and layout as unused.
    shown = subprocess.check_output([tool, "show", "--function=6script3dom", "--counts", profile], text=True)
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
    if args.rounds < 1:
        parser.error("--rounds must be positive")
    out = args.out.resolve()
    work = out / "profiled"
    work.mkdir(parents=True, exist_ok=True)
    stage = prepare(out, None, args.through, PINS, False, None)
    merged = args.use and args.use.resolve()
    tool = profdata(out / "servo")
    if merged:
        check_counts(tool, merged)
    else:
        raw = work / "raw"
        shutil.rmtree(raw, ignore_errors=True)
        raw.mkdir()
        merged = work / f"{stage}.profdata"
        # Build scripts run with counters too. Their files don't matter.
        os.environ["LLVM_PROFILE_FILE"] = os.devnull
        counting = build(out, stage, args.jobs, optimized=True, webrtc=args.webrtc, target=work / "recording",
                         rustflags=[f"-Cprofile-generate={raw}", *continuous_flags()])
        record(counting, raw, args.speedometer.resolve(), args.only, args.rounds)
        merge(tool, raw, merged)
        print(merged)
    if not args.record:
        built = build(out, stage, args.jobs, optimized=True, webrtc=args.webrtc, target=work / "using",
                      rustflags=[f"-Cprofile-use={merged}", NO_VALUES])
        final = work / built.name.replace("-optimized", "-profiled")
        shutil.copy2(built, final)
        print(final)


if __name__ == "__main__":
    main()
