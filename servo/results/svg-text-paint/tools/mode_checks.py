#!/usr/bin/env python3.11
"""Run the repository's full batch mode checks with private reports and a native lock.

Uses an already prepared private WPT adapter. No source, inventory or KNOWN edits.
The four WPT jobs and the all-case tabs job each acquire/release the shared lock.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tarfile
import tempfile
import time

WORK = Path(__file__).resolve().parent
LOCK = Path("/private/tmp/skim-perf-native-work.lock")
JOBS = ("single1", "multi1", "multi2", "single2", "tabs")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def owned(path):
    path = path.resolve()
    path.relative_to(WORK)
    return path


def adapter(path):
    spec = importlib.util.spec_from_file_location("label_wpt_adapter", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def setup_environment(out, config):
    short = Path(config["short_tmp"])
    if not short.is_symlink() or short.resolve() != out / "tmp":
        raise ValueError("Missing private short temporary-path alias")
    tempfile.tempdir = str(short)
    os.environ.update(TMPDIR=str(short), XDG_CACHE_HOME=str(out / "cache"),
                      XDG_CONFIG_HOME=str(out / "config"), XDG_DATA_HOME=str(out / "data"),
                      PYTHONDONTWRITEBYTECODE="1")


def child(args, out, result, config, build):
    helper = adapter(args.adapter)
    repo = Path(config["repo"])
    setup_environment(out, config)
    # Registering the same identity is idempotent and validates the binary digest.
    with LOCK.open("a+") as lock:
        print("waiting for native lock: batch " + args.job, flush=True)
        fcntl.flock(lock, fcntl.LOCK_EX)
        pins = helper.register(out, config, args.stage, args.build)
        if args.job == "tabs":
            binary = result / "servo/target/release" / args.stage
            if digest(binary) != build["sha256"]:
                raise ValueError("Private tabs binary differs from build identity")
            command = [sys.executable, str(repo / "servo/bench/webdriver-tabs.py"),
                       str(binary), "--out", str(result / "tabs.json")]
            return subprocess.run(command, cwd=repo).returncode
        for port in sorted({v for values in config["ports"].values() for v in values}):
            for kind in (socket.SOCK_STREAM, socket.SOCK_DGRAM):
                with socket.socket(socket.AF_INET, kind) as sock:
                    if kind == socket.SOCK_STREAM:
                        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                    sock.bind(("127.0.0.1", port))
        sys.path.insert(0, str(repo / "scripts"))
        import servo_score
        servo_score.PINS.clear()
        servo_score.PINS.update(pins)
        mode = "single-process" if args.job.startswith("single") else "process-per-site"
        sys.argv[1:] = ["--out", str(out), "--wpt", str(out / "wpt"), "--harness", "h2flow",
                       "--series", str(out / "series"), "--stage", args.stage,
                       "--urls", str(result / "multiprocess-urls.txt"), "--processes", "4",
                       "--process-mode", mode, "--report", str(result / (args.job + ".json")),
                       "--raw-log", str(result / (args.job + ".raw.jsonl"))]
        import servo_wpt
        return servo_wpt.main() or 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=WORK / "wpt-validation")
    parser.add_argument("--results", type=Path, required=True, help="new private result directory")
    parser.add_argument("--stage", default="labels-after-optimized")
    parser.add_argument("--build", type=Path, default=WORK / "labels-after-build.json")
    parser.add_argument("--adapter", type=Path, default=WORK / "bench-draft/wpt.py")
    parser.add_argument("--job", choices=JOBS, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if (not args.stage.startswith("labels-") or not args.stage.endswith("-optimized") or
            Path(args.stage).name != args.stage):
        parser.error("Use a runtime build label like labels-after-optimized")
    out, result = owned(args.out), owned(args.results)
    args.build, args.adapter = owned(args.build), owned(args.adapter)
    config = json.loads((out / "adapter.json").read_text())
    repo, replay = owned(Path(config["repo"])), owned(Path(config["replay"]))
    build = json.loads(args.build.read_text())
    binary = owned(Path(build["binary"]))
    if not build["optimized"] or digest(binary) != build["sha256"]:
        raise ValueError("Build identity does not match optimized binary")
    if args.job:
        return child(args, out, result, config, build)
    result.mkdir(parents=True, exist_ok=False)
    urls = repo / "servo/bench/multiprocess-urls.txt"
    (result / urls.name).write_bytes(urls.read_bytes())
    if len(urls.read_text().split()) != 404:
        raise ValueError("Expected the repository's unchanged 404-page batch inventory")
    # webdriver-tabs resolves the binary to find resources. A symlink to work/target
    # would point it at work/resources; a hardlink keeps the normal private layout.
    engine = result / "servo"
    (engine / "target/release").mkdir(parents=True)
    os.link(binary, engine / "target/release" / args.stage)
    process = subprocess.Popen(["git", "archive", build["trees"]["servo"], "resources"],
                               cwd=replay / "servo", stdout=subprocess.PIPE)
    with tarfile.open(fileobj=process.stdout, mode="r|") as archive:
        archive.extractall(engine, filter="data")
    if process.wait():
        raise RuntimeError("Could not snapshot exact candidate resources for tabs")
    record = {"build": build, "stage": args.stage, "build_record_sha256": digest(args.build),
              "adapter_sha256": digest(args.adapter), "wrapper_sha256": digest(Path(__file__)),
              "harness": config["harness"], "urls_sha256": digest(urls),
              "tabs_script_sha256": digest(repo / "servo/bench/webdriver-tabs.py"),
              "runner_sha256": digest(repo / "scripts/servo_wpt.py"), "jobs": []}
    write(result / "identity.json", record)
    for job in JOBS:
        command = [sys.executable, str(Path(__file__).resolve()), "--out", str(out),
                   "--results", str(result), "--stage", args.stage, "--build", str(args.build),
                   "--adapter", str(args.adapter), "--job", job]
        log = result / (job + ".console.log")
        started = time.time()
        with log.open("w") as stream:
            completed = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT)
        row = {"job": job, "command": command, "exit": completed.returncode,
               "elapsed_seconds_including_lock_wait": time.time() - started, "log": str(log)}
        report = result / (job + ".json")
        if report.exists():
            row["report_sha256"] = digest(report)
        record["jobs"].append(row)
        write(result / "identity.json", record)
        print(job + ": exit=" + str(completed.returncode), flush=True)
    # Use the canonical comparison/record code without writing into the repository.
    sys.path.insert(0, str(repo / "scripts"))
    import servo_modes
    try:
        runs = {mode: [servo_modes.read(result / f"{mode}{i}.json", mode == "multi")
                       for i in (1, 2)] for mode in ("single", "multi")}
        builds = [b for group in runs.values() for _, b in group]
        if any(b != builds[0] for b in builds):
            raise ValueError("Mode reports differ in build, WPT revision or platform")
        single, multi = ([found for found, _ in runs[mode]] for mode in ("single", "multi"))
        different, unstable = servo_modes.compare(single, multi)
        tabs = json.loads((result / "tabs.json").read_text())
        counts = servo_modes.record("batch", builds[0], [2, 2], single, different, unstable, tabs)
        write(result / f"batch-{args.stage}.json", counts)
        write(result / "differences.json", {"different": different, "unstable": unstable})
        record["comparison"] = counts
    except Exception as error:
        record["comparison_error"] = repr(error)
    write(result / "identity.json", record)
    return bool(record.get("comparison_error") or any(j["exit"] for j in record["jobs"]) or
                record.get("comparison", {}).get("differs") or
                record.get("comparison", {}).get("tabs", {}).get("wrong"))


if __name__ == "__main__":
    raise SystemExit(main())
