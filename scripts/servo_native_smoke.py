"""Check small native targets on an exclusive, complete Servo replay without starting a browser."""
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

TARGETS = (
    ("servo-webvtt", "lib"),
    ("servo-webvtt", "cue"),
    ("servo-webvtt", "parsing"),
    ("selectors", "lib"),
    ("servo-config", "lib"),
    ("servo-dom-struct", "lib"),
    ("vedro-sqlite", "lib"),
    ("style_tests", "lib"),
)
BENCHMARKS = re.compile(r"^([\w:]+): benchmark$", re.MULTILINE)
LISTED = re.compile(r"^([\w:]+): test$", re.MULTILINE)
# libtest adds the expected-panic annotation only when running a test.
RESULT = re.compile(r"^test ([\w:]+)(?: - should panic)? +\.\.\. (ok|FAILED|ignored)$", re.MULTILINE)


def checked_names(listing, output):
    """Check every ID, returning just the ordinary tests for the pass count."""
    tests = LISTED.findall(listing)
    # cargo test runs #[bench] functions once. Only --list distinguishes them.
    benchmarks = BENCHMARKS.findall(listing)
    names = tests + benchmarks
    count = len(names)
    if not tests or count != len(set(names)):
        raise ValueError("Missing or duplicate tests")
    lines = [line for line in listing.splitlines() if line.strip()]
    summary = rf"{len(tests)} tests?, {len(benchmarks)} benchmarks?"
    if len(lines) != count + 1 or not re.fullmatch(summary, lines[-1]):
        raise ValueError("Incomplete test list")

    lines = [line for line in output.splitlines() if line.strip()]
    passed = [name for name, result in RESULT.findall(output) if result == "ok"]
    if (len(lines) != count + 2 or not re.fullmatch(rf"running {count} tests?", lines[0]) or
            sorted(passed) != sorted(names) or
            not re.fullmatch(rf"test result: ok\. {count} passed; 0 failed; 0 ignored; "
                             r"0 measured; 0 filtered out(?:; finished in \d+(?:\.\d+)?s)?", lines[-1])):
        raise ValueError("Expected exactly the discovered tests to pass")
    return sorted(tests)


def id_digest(names):
    return sha256(("\n".join(names) + "\n").encode()).hexdigest()


def report_failure(label, listing, output):
    """Keep failed test IDs in the report without copying captured test output."""
    missing = set(LISTED.findall(listing)) | set(BENCHMARKS.findall(listing))
    for name, result in RESULT.findall(output):
        if name not in missing:
            print(f"{label} unexpected or repeated test {name}", flush=True)
        missing.discard(name)
        if result != "ok":
            print(f"{label} {result} {name}", flush=True)
    for name in sorted(missing):
        print(f"{label} missing result for {name}", flush=True)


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
        return subprocess.check_output(args, cwd=engine, env=env, text=True)

    rust = run("rustc", "--version").strip()
    if rust.split()[:2] != ["rustc", channel]:
        raise ValueError(f"Expected Rust {channel}")
    print(f"Native tests on {stage['name']} {trees['servo']}, {rust}, {run('cargo', '--version').strip()}", flush=True)
    total = 0
    failures = []
    with local_sources(out, [key for key in CRATES if key in trees]) as config:
        cargo = ["cargo", "test", "--locked", "--config", config, "-j", "2"]
        for package, name in TARGETS:
            label = f"{package}/{name}"
            target = ["--lib"] if name == "lib" else ["--test", name]
            args = [*cargo, "-p", package, *target, "--", "--color", "never", "--format", "pretty"]
            start = time.monotonic()
            listing = output = ""
            try:
                listing = run(*args, "--list")
                built = time.monotonic()
                print(f"Native inventory for {label}\n{listing}", file=sys.stderr, flush=True)
                output = run(*args, "--test-threads", "2")
                names = checked_names(listing, output)
            except (ValueError, subprocess.CalledProcessError) as error:
                if isinstance(error, subprocess.CalledProcessError):
                    output = error.output or ""
                    reason = f"cargo exited {error.returncode}"
                else:
                    reason = str(error)
                print(f"{label} failed: {reason}", flush=True)
                report_failure(label, listing, output)
                failures.append(error)
                continue
            print(f"{label} {len(names)} passed, test IDs SHA-256 {id_digest(names)}, "
                  f"build and list {built - start:.2f}s, run {time.monotonic() - built:.2f}s", flush=True)
            total += len(names)
            benchmarks = sorted(BENCHMARKS.findall(listing))
            if benchmarks:
                noun = "benchmark" if len(benchmarks) == 1 else "benchmarks"
                print(f"{label} ran {len(benchmarks)} {noun} once in test mode, "
                      f"SHA-256 {id_digest(benchmarks)}", flush=True)
    check_sources()
    if sys.platform == "linux":
        import resource

        usage = resource.getrusage(resource.RUSAGE_CHILDREN)
        print(f"Child CPU {usage.ru_utime + usage.ru_stime:.2f}s, "
              f"largest child RSS {usage.ru_maxrss / 1024:.1f} MiB")
    if failures:
        raise failures[0]
    print(f"Passed {total} native tests across {len(TARGETS)} targets")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="dedicated replay_servo.py directory")
    smoke(parser.parse_args().out)
