#!/usr/bin/env python3.11
"""Run isolated SVG crate controls and candidate tests; never changes replay sources.

Use Python 3.11+. Each native test job takes the shared Skim advisory lock.
The two tested packages are exact git-tree snapshots, in a small private workspace.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import time
import tomllib

WORK = Path(__file__).resolve().parent
REPLAY = WORK / "replay"
LOCK = Path("/private/tmp/skim-perf-native-work.lock")
sys.path.insert(0, str(WORK / "repo/scripts"))
from replay_servo import CRATES, local_lock, verify  # noqa: E402
from setup import git  # noqa: E402

# Deliberately bounded: the same controls run before and after, and retain every result.
CONTROLS = [
    ("usvg", "parser", "flattened_text_should_inherit_absolute_transform"),
    ("usvg", "parser", "text_character_positions"),
    ("resvg", "integration", "render::text_font_family_fallback_1"),
    ("resvg", "integration", "render::text_letter_spacing_on_Arabic"),
    ("resvg", "integration", "render::text_text_anchor_coordinates_list"),
    ("resvg", "integration", "render::text_color_font_colrv1"),
    ("resvg", "integration", "render::text_color_font_sbix"),
]
PATCHED = ("usvg", "resvg", "tiny-skia", "tiny-skia-path", "kurbo", "simplecss", "gif")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot_package(repo: str, tree: str, destination: Path) -> None:
    process = subprocess.Popen(
        ["git", "archive", tree, f"crates/{repo}"], cwd=REPLAY / repo,
        stdout=subprocess.PIPE,
    )
    assert process.stdout is not None
    with tarfile.open(fileobj=process.stdout, mode="r|") as archive:
        archive.extractall(destination, filter="data")
    if process.wait():
        raise RuntimeError(f"could not archive {repo}")


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("before", "after"))
    parser.add_argument("--name", help="unique result directory; defaults to phase")
    parser.add_argument("--prepare-only", action="store_true", help="snapshot and resolve only; no native job")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    name = args.name or args.phase
    if not name or any(char not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for char in name):
        parser.error("--name must contain only letters, numbers, '-' and '_'")

    baseline = json.loads((WORK / "baseline-identity.json").read_text())
    pins = json.loads((WORK / "baseline-pins.json").read_text())
    trees = dict(baseline["trees"])
    if args.phase == "after":
        # Native browser/crown jobs temporarily adapt Servo's Cargo.lock. Verify
        # only between those jobs; the package archives below use immutable trees.
        with LOCK.open("a+") as lock:
            print("waiting for native lock: verify candidate source trees", flush=True)
            fcntl.flock(lock, fcntl.LOCK_EX)
            trees = {repo: git(REPLAY / repo, "write-tree") for repo in trees}
            for repo, tree in trees.items():
                verify(REPLAY / repo, pins[repo], tree)
    # The unchanged local dependency checkouts are referenced directly. The two packages
    # under test are snapshotted, so a subsequent before/after run never resets a checkout.
    for repo in PATCHED:
        if repo not in ("usvg", "resvg"):
            verify(REPLAY / repo, pins[repo], trees[repo])
    result_dir = WORK / "crate-validation" / name
    result_dir.mkdir(parents=True, exist_ok=False)
    workspace = result_dir / "source"
    workspace.mkdir()
    for repo in ("usvg", "resvg"):
        snapshot_package(repo, trees[repo], workspace)
    (workspace / "Cargo.toml").write_text(
        '[workspace]\nresolver = "2"\nmembers = ["crates/usvg", "crates/resvg"]\n\n'
        '[workspace.package]\nlicense = "Apache-2.0 OR MIT"\n'
    )
    if args.phase == "after":
        expected = [
            workspace / "crates/usvg/tests/text_fill.rs",
            workspace / "crates/usvg/src/tree/mod.rs",
            workspace / "crates/resvg/tests/integration/extra.rs",
        ]
        if not expected[0].exists() or "with_plain_text_fill" not in expected[1].read_text() or "plain_text_fill_matches_fresh_rendering" not in expected[2].read_text():
            raise RuntimeError("candidate helper/test patches must be applied and staged before the after run")

    config = result_dir / "patches.toml"
    lines = ["[patch.crates-io]"]
    expected_manifests = {}
    for repo in PATCHED:
        directory = (workspace / "crates" / repo) if repo in ("usvg", "resvg") else (REPLAY / repo / CRATES[repo].directory)
        lines.append(f"{CRATES[repo].package} = {{ path = {json.dumps(str(directory))} }}")
        expected_manifests[CRATES[repo].package] = str(directory / "Cargo.toml")
    config.write_text("\n".join(lines) + "\n")
    # Start with the exact browser lock rather than resolving a standalone upstream lock.
    browser_lock = subprocess.check_output(["git", "show", f"{trees['servo']}:Cargo.lock"], cwd=REPLAY / "servo")
    (result_dir / "servo-Cargo.lock").write_bytes(browser_lock)
    (workspace / "Cargo.lock").write_bytes(local_lock(browser_lock, [key for key in CRATES if key in trees], pins))

    env = dict(os.environ, CARGO_HOME=str(WORK / "cargo"), CARGO_NET_OFFLINE="true",
               CARGO_TARGET_DIR=str(result_dir / "target"),
               CARGO_INCREMENTAL="0", CARGO_PROFILE_TEST_DEBUG="0", CARGO_BUILD_JOBS=str(args.jobs),
               RUSTUP_TOOLCHAIN="1.99.1")
    metadata_command = ["cargo", "metadata", "--offline", "--format-version", "1", "--manifest-path", str(workspace / "Cargo.toml"), "--config", str(config)]
    metadata = json.loads(subprocess.check_output(metadata_command, cwd=workspace, env=env))
    selected = {}
    selected_package_ids = {}
    for crate, manifest in expected_manifests.items():
        packages = [package for package in metadata["packages"] if package["name"] == crate]
        if len(packages) != 1 or packages[0]["manifest_path"] != manifest:
            raise RuntimeError(f"expected exactly one {crate} at {manifest}, found {packages}")
        selected[crate] = manifest
        selected_package_ids[crate] = packages[0]["id"]
    original_packages = tomllib.loads(browser_lock.decode())["package"]
    original_keys = {(p["name"], p["version"], p.get("source"), p.get("checksum")) for p in original_packages}
    original_names = {p["name"] for p in original_packages}
    resolved_lock = tomllib.loads((workspace / "Cargo.lock").read_text())
    extras = []
    for package in resolved_lock["package"]:
        if not package.get("source", "").startswith("registry+"):
            continue
        key = (package["name"], package["version"], package.get("source"), package.get("checksum"))
        if key not in original_keys:
            if package["name"] in original_names:
                raise RuntimeError(f"test dependency diverged from Servo lock: {key}")
            extras.append(package)
    record = dict(phase=args.phase, trees=trees, selected=selected, selected_package_ids=selected_package_ids, command=metadata_command,
                  browser_lock_sha256=hashlib.sha256(browser_lock).hexdigest(),
                  resolved_lock_sha256=sha(workspace / "Cargo.lock"),
                  test_only_dependencies=extras, patch_config_sha256=sha(config),
                  rustc=subprocess.check_output(["rustc", "-Vv"], env=env, text=True),
                  environment={key: env[key] for key in ("CARGO_HOME", "CARGO_TARGET_DIR", "CARGO_NET_OFFLINE", "CARGO_INCREMENTAL", "RUSTUP_TOOLCHAIN")},
                  jobs=[])
    write_json(result_dir / "identity.json", record)
    if args.prepare_only:
        print(f"prepared {result_dir}; no native jobs run", flush=True)
        return 0

    jobs = [(crate, target, name, True) for crate, target, name in CONTROLS]
    if args.phase == "after":
        jobs.extend([
            ("usvg", "text_fill", None, False),
            ("resvg", "integration", "extra::plain_text_fill_matches_fresh_rendering", True),
        ])
    for index, (crate, target, test, exact) in enumerate(jobs):
        command = ["cargo", "test", "--offline", "--locked", "--manifest-path", str(workspace / "Cargo.toml"),
                   "--config", str(config), "-j", str(args.jobs), "-p", crate, "--test", target]
        if crate == "resvg":
            # The pinned CLI has a stale Options initializer. Its additional
            # memmap-fonts requirement lets us test the unchanged library/test
            # targets without compiling that unrelated command-line program.
            command.extend(["--no-default-features", "--features", "svgz,text,system-fonts,raster-images"])
        if test:
            command.append(test)
        command.extend(["--", "--nocapture", "--test-threads=1"] + (["--exact"] if exact else []))
        log = result_dir / f"{index:02d}-{crate}-{target}-{test or 'all'}.log"
        with LOCK.open("a+") as lock:
            print(f"waiting for native lock: {crate} {test or target}", flush=True)
            fcntl.flock(lock, fcntl.LOCK_EX)
            started = time.time()
            with log.open("w") as stream:
                completed = subprocess.run(command, cwd=workspace, env=env, stdout=stream, stderr=subprocess.STDOUT)
            elapsed = time.time() - started
        output = log.read_text()
        # A typo in an exact filter must not be reported as a pass.
        empty = "running 0 tests" in output
        result = dict(command=command, log=str(log), exit=completed.returncode, empty_filter=empty,
                      started=started, elapsed_seconds=elapsed)
        record["jobs"].append(result)
        write_json(result_dir / "identity.json", record)
        print(f"{crate} {test or target}: exit={completed.returncode}, empty={empty}, log={log}", flush=True)
        if completed.returncode and "could not compile" in output:
            record["aborted"] = "compile failure; remaining tests were not attempted"
            write_json(result_dir / "identity.json", record)
            break
    failures = [job for job in record["jobs"] if job["exit"] or job["empty_filter"]]
    print(f"finished {result_dir}: {len(record['jobs'])} jobs, {len(failures)} failures", flush=True)
    return bool(failures)


if __name__ == "__main__":
    raise SystemExit(main())
