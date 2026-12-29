#!/usr/bin/env python3.11
"""Run crown on this thread's current exact replay, under the native lock.

The replay helper temporarily adapts only this thread's Servo Cargo.lock and restores
it afterward. It installs crown from this exact Servo tree in work/replay/crown.
"""
import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time

WORK = Path(__file__).resolve().parent
sys.path.insert(0, str(WORK / "repo/scripts"))
from replay_servo import lint, verify
from setup import git


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", help="label for the source identity and log, e.g. labels-after")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if not args.name or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for c in args.name):
        parser.error("name must contain only letters, numbers, '-' and '_'")
    with open("/private/tmp/skim-perf-native-work.lock", "a+") as lock:
        print("waiting for native-work lock for crown", flush=True)
        fcntl.flock(lock, fcntl.LOCK_EX)
        run(args)


def run(args):
    os.environ.update(CARGO_HOME=str(WORK / "cargo"), CARGO_NET_OFFLINE="true",
                      CARGO_TARGET_DIR=str(WORK / "crown-target"), CARGO_INCREMENTAL="0",
                      RUSTUP_TOOLCHAIN="1.99.1", LIBWEBRTC_DIR=str(WORK / "libwebrtc"),
                      UV_CACHE_DIR=str(WORK / "uv-cache"))
    pins = json.loads((WORK / "baseline-pins.json").read_text())
    trees = {repo: git(WORK / "replay" / repo, "write-tree") for repo in pins["patches"][-1]["trees"]}
    for repo, tree in trees.items():
        verify(WORK / "replay" / repo, pins[repo], tree)
    components = subprocess.check_output(["rustup", "component", "list", "--installed"], text=True)
    if "rustc-dev" not in components or "llvm-tools" not in components:
        raise RuntimeError("crown needs rustc-dev and llvm-tools for Rust 1.99.1; no component installation was attempted")
    record = dict(trees=trees, rustc=subprocess.check_output(["rustc", "-Vv"], text=True),
                  environment={key: os.environ[key] for key in ("CARGO_HOME", "CARGO_TARGET_DIR", "RUSTUP_TOOLCHAIN", "LIBWEBRTC_DIR", "CARGO_NET_OFFLINE")})
    output = WORK / f"{args.name}-crown.json"
    output.write_text(json.dumps(record, indent=2) + "\n")
    error = None
    started = time.time()
    try:
        lint(WORK / "replay", trees, args.jobs, pins, media_stack="dummy", webrtc="libwebrtc")
    except BaseException as caught:
        error = caught
    finally:
        record["elapsed_seconds"] = time.time() - started
        record["result"] = "failed" if error else "passed"
        record["error"] = repr(error) if error else None
        for repo, tree in trees.items():
            verify(WORK / "replay" / repo, pins[repo], tree)
        output.write_text(json.dumps(record, indent=2) + "\n")
    if error:
        raise error


if __name__ == "__main__":
    main()
