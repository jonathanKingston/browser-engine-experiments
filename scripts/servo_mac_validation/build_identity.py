"""Record a completed Mac build and reject unreviewed resource/configuration drift."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("tracker", "replay", "descriptor", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--stage", required=True)
    args = parser.parse_args()
    if platform.system() != "Darwin" or not re.fullmatch("[a-z]+", args.stage):
        raise ValueError("Expected a named macOS build")
    descriptor = json.loads(args.descriptor.read_bytes())
    pins = json.loads((args.tracker / "servo/pins.json").read_bytes())
    stages = {row["name"]: row["trees"] for row in pins["patches"]}
    if args.stage not in stages or os.environ.get("CARGO_INCREMENTAL") != "0":
        raise ValueError("Stage or build configuration differs")
    target = args.replay / "servo/target/release"
    if list((target / "incremental").glob("**/query-cache.bin")):
        raise ValueError("Unexpected incremental compilation state in this fresh replay")
    binary = target / args.stage
    resources = args.replay / "servo/resources"
    files = {path.relative_to(resources).as_posix(): digest(path)
             for path in sorted(resources.rglob("*")) if path.is_file()}
    if "wpt-prefs.json" not in files or not binary.is_file():
        raise ValueError("Missing runtime binary or WPT resources")
    record = {
        "stage": args.stage, "binary_sha256": digest(binary), "sources": stages[args.stage],
        "source_commits": {name: pins[name] for name in stages[args.stage]},
        "source_kit": descriptor["kit_revision"], "base_commit": descriptor["private_commit"],
        "wpt": pins["wpt"], "pins_sha256": digest(args.tracker / "servo/pins.json"),
        "helpers_sha256": {name: digest(args.tracker / "scripts" / name) for name in
                           ("replay_servo.py", "servo_acid3.py", "servo_wpt.py", "servo_score.py", "setup.py")},
        "resources": files, "platform": {"system": platform.system(), "machine": platform.machine(),
                                           "mac_ver": platform.mac_ver()[0]},
        "rustc": subprocess.check_output(["rustc", "-Vv"], text=True),
        "environment": {name: os.environ.get(name) for name in (
            "RUSTUP_TOOLCHAIN", "CARGO_INCREMENTAL", "CARGO_PROFILE_RELEASE_DEBUG",
            "CARGO_PROFILE_RELEASE_STRIP", "CARGO_PROFILE_RELEASE_LTO", "CARGO_BUILD_JOBS")},
        "replay_builder": {"opt_level": 1, "codegen_units": 64, "media_stack": "dummy",
                           "profile_incremental": True},
        "incremental_override": "CARGO_INCREMENTAL=0; no committed incremental cache found",
    }
    with args.out.open("x") as output:
        json.dump(record, output, indent=2)
        output.write("\n")
    print(args.stage, record["binary_sha256"], len(files), "runtime resources")


if __name__ == "__main__":
    main()
