"""Check WebVTT on an exclusive, complete Servo replay without starting a browser."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import tomllib

from replay_servo import CRATES, PINS, local_sources, verify


def checked_names(listing, output):
    """Match libtest's list and pretty output for one target. Ignore execution order."""
    names = re.findall(r"^(\S+): test$", listing, re.MULTILINE)
    count = len(names)
    if not count or count != len(set(names)):
        raise ValueError("Missing or duplicate WebVTT tests")
    lines = [line for line in listing.splitlines() if line.strip()]
    if len(lines) != count + 1 or not re.fullmatch(rf"{count} tests?, 0 benchmarks?", lines[-1]):
        raise ValueError("Incomplete WebVTT test list")

    lines = [line for line in output.splitlines() if line.strip()]
    passed = re.findall(r"^test (\S+) +\.\.\. ok$", output, re.MULTILINE)
    if (len(lines) != count + 2 or not re.fullmatch(rf"running {count} tests?", lines[0]) or
            sorted(passed) != sorted(names) or
            not re.fullmatch(rf"test result: ok\. {count} passed; 0 failed; 0 ignored; "
                             r"0 measured; 0 filtered out(?:; finished in \d+(?:\.\d+)?s)?", lines[-1])):
        raise ValueError("Expected exactly the discovered WebVTT tests to pass")
    return sorted(names)


def smoke(out):
    out = out.resolve()
    engine = out / "servo"
    stage = PINS["patches"][-1]
    trees = stage["trees"]

    def check_sources():
        for name, tree in trees.items():
            verify(out / name, PINS[name], tree)

    check_sources()
    channel = tomllib.loads((engine / "rust-toolchain.toml").read_text())["toolchain"]["channel"]
    if os.environ.get("RUSTUP_TOOLCHAIN", channel) != channel:
        raise ValueError(f"Expected Rust {channel}")
    env = dict(os.environ, CARGO_INCREMENTAL="0", CARGO_PROFILE_TEST_DEBUG="0",
               CARGO_TARGET_DIR=str(out / "native-smoke-target"), RUSTUP_TOOLCHAIN=channel)

    def run(*args):
        if args[:2] == ("cargo", "test"):
            command = [os.path.relpath(arg, engine) if isinstance(arg, Path) else arg for arg in args]
            print(" ".join(command), file=sys.stderr, flush=True)
        try:
            return subprocess.check_output(args, cwd=engine, env=env, text=True)
        except subprocess.CalledProcessError as error:
            for test in re.findall(r"^test ([\w:]+) +\.\.\. FAILED$", error.output or "", re.MULTILINE):
                print(f"Failed WebVTT test {test}", flush=True)
            raise

    rust = run("rustc", "--version").strip()
    if rust.split()[:2] != ["rustc", channel]:
        raise ValueError(f"Expected Rust {channel}")
    print(f"WebVTT on {stage['name']} {trees['servo']}, {rust}, {run('cargo', '--version').strip()}", flush=True)
    total = 0
    with local_sources(out, [key for key in CRATES if key in trees]) as config:
        cargo = ["cargo", "test", "--locked", "--config", config, "-j", "2", "-p", "servo-webvtt"]
        for name in ("lib", "cue", "parsing"):
            target = ["--lib"] if name == "lib" else ["--test", name]
            args = [*cargo, *target, "--", "--color", "never", "--format", "pretty"]
            start = time.monotonic()
            listing = run(*args, "--list")
            built = time.monotonic()
            print(f"WebVTT inventory for {name}\n{listing}", file=sys.stderr, flush=True)
            names = checked_names(listing, run(*args, "--test-threads", "2"))
            digest = sha256(("\n".join(names) + "\n").encode()).hexdigest()
            print(f"{name} {len(names)} passed, test IDs SHA-256 {digest}, "
                  f"build and list {built - start:.2f}s, run {time.monotonic() - built:.2f}s", flush=True)
            total += len(names)
    check_sources()
    print(f"WebVTT passed {total} tests")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="dedicated replay_servo.py directory")
    smoke(parser.parse_args().out)
