"""Run the same counter integration/WPT tests before and after the byte cap.

The workspace must be a disposable combined replay through `followups`, with
blitz/, stylo/ and taffy/ siblings. It is advanced to the candidate in place.
"""
import argparse
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from compare import losses, read_report
from replay_interop import filter_runner, status_digest

TREES = {
    "blitz": "10313b0490f345241e33a1a13ee2b36bb2dd47c4",
    "stylo": "b9109f6327235cd3e35bf3e82bc86dcf85091a23",
    "taffy": "eb5aceb5109c3eb9b30ca5b900d2fa402ad99dff",
}
PIN = "f2062883f201ee434245fd75564cfbe7f25a4a79"
WPT_PIN = "c154e12b61df783fb65da501f1b414c4a35db3bb"
PATCH = ROOT / "blitz/patches/followups/0047-counter-bytes.patch"


def git(path, *args):
    return subprocess.check_output(["git", *args], cwd=path, text=True).strip()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="new results directory")
    parser.add_argument("--target-dir", type=Path)
    parser.add_argument("--wpt", type=Path, help="optional pinned WPT checkout (read only)")
    args = parser.parse_args()
    workspace, output = args.workspace.resolve(), args.output.resolve()
    engine = workspace / "blitz"
    for crate, expected in TREES.items():
        path = workspace / crate
        if git(path, "write-tree") != expected or git(path, "diff", "--name-only"):
            raise ValueError(f"Not a clean composed {crate} checkpoint: {path}")
    if args.wpt and git(args.wpt, "rev-parse", "HEAD") != WPT_PIN:
        raise ValueError("Wrong WPT pin")
    output.mkdir(parents=True, exist_ok=False)
    config = output / "paths.toml"
    config.write_text("paths = " + json.dumps([
        str(workspace / "stylo/style"), str(workspace / "taffy")]) + "\n")
    settings = {
        "CARGO_TARGET_DIR": str((args.target_dir or workspace / "target").resolve()),
        "CARGO_PROFILE_RELEASE_OPT_LEVEL": "1",
        "CARGO_PROFILE_RELEASE_CODEGEN_UNITS": "64",
        "CARGO_PROFILE_RELEASE_INCREMENTAL": "true",
        "RAYON_NUM_THREADS": "8",
        "RUST_LOG": "warn,xml5ever=error",
    }
    if args.wpt:
        settings["WPT_DIR"] = str(args.wpt.resolve())
        urls = gzip.decompress((ROOT / "blitz/results/parity/focus/review.txt.gz").read_bytes()).decode().splitlines()
        selected = [url for url in urls if url.startswith(("css/css-counter-styles/", "css/css-lists/"))
                    or (url.startswith("css/CSS2/generated-content/") and "counter" in url)]
        selection = output / "urls.txt"
        selection.write_text("\n".join(selected) + "\n")
        settings["BLITZ_TEST_URLS"] = str(selection)
    env = dict(os.environ, **settings)
    record = {"source_trees": TREES, "patch_sha256": sha(PATCH), "environment": settings,
              "rustc": subprocess.check_output(["rustc", "--version"], text=True).strip(),
              "cargo_lock_sha256": sha(engine / "Cargo.lock"), "runs": {}}

    def save():
        (output / "validation.json").write_text(json.dumps(record, indent=2) + "\n")

    def run(label, command):
        start = time.monotonic()
        with (output / (label + ".log")).open("w") as log:
            result = subprocess.run(command, cwd=engine, env=env, stdout=log, stderr=subprocess.STDOUT)
        entry = {"command": [str(s) for s in command], "exit_code": result.returncode,
                 "seconds": round(time.monotonic() - start, 3)}
        record["runs"][label] = entry
        save()
        print(label, result.returncode, entry["seconds"], flush=True)
        return result.returncode

    cargo = ["cargo", "--config", config]
    test_files = "tests/blitz-tests/tests/*"
    # Test-only preimage uses the exact same assertions and harness as the candidate.
    git(engine, "apply", "--index", "--whitespace=error-all", "--include=" + test_files, str(PATCH))
    record["baseline_tree_with_tests"] = git(engine, "write-tree")
    test_source = engine / "tests/blitz-tests/tests/counter_bytes.rs"
    record["test_source_sha256"] = sha(test_source)
    outcomes, reports = {}, {}
    save()
    with open("/tmp/browser-engine-experiments-security-build.lock", "a") as lock:
        print("Waiting for shared engine build lock", flush=True)
        fcntl.flock(lock, fcntl.LOCK_EX)
        print("Acquired build lock", flush=True)
        for variant in ("before", "after"):
            if variant == "after":
                git(engine, "apply", "--index", "--whitespace=error-all", "--exclude=" + test_files, str(PATCH))
                record["candidate_tree"] = git(engine, "write-tree")
                assert sha(test_source) == record["test_source_sha256"]
                save()
            label = variant + "-integration"
            code = run(label, cargo + ["test", "--offline", "--locked", "--release", "-p", "blitz-tests",
                                      "--test", "all", "counter", "--jobs", "2", "--", "--test-threads=1"])
            text = (output / (label + ".log")).read_text()
            rows = dict(re.findall(r"^test (\S+) \.\.\. (ok|FAILED|ignored)$", text, re.MULTILINE))
            if code not in (0, 101) or not rows:
                raise RuntimeError(f"Integration build or harness failed; inspect {label}.log")
            outcomes[variant] = rows
            record["integration"] = outcomes
            save()
            if args.wpt:
                with filter_runner(engine):
                    code = run(variant + "-wpt-build", cargo + ["build", "--offline", "--locked", "--release",
                               "-p", "wpt", "--no-default-features", "--features", "cpu", "--jobs", "2"])
                    if code:
                        raise RuntimeError("WPT build failed")
                    binary = Path(settings["CARGO_TARGET_DIR"]) / "release/wpt"
                    record[variant + "_wpt_binary_sha256"] = sha(binary)
                    # Keep the shared WPT lock even though this Blitz harness
                    # normally loads fixtures directly, without a WPT server.
                    with open("/tmp/browser-engine-experiments-security-wpt.lock", "a") as wpt_lock:
                        fcntl.flock(wpt_lock, fcntl.LOCK_EX)
                        code = run(variant + "-wpt", [binary, "--renderer", "vello-cpu", "full", "--verbose"])
                    if code:
                        raise RuntimeError("WPT runner failed")
                    report = output / (variant + "-wpt.json")
                    shutil.copyfile(engine / "wpt/output/wptreport.json", report)
                    reports[variant] = read_report(report, PIN, WPT_PIN)
                    record.setdefault("wpt", {})[variant] = {
                        "urls": len(reports[variant]), "digest": status_digest(reports[variant])}
                    save()
            expected_engine = record["candidate_tree"] if variant == "after" else record["baseline_tree_with_tests"]
            for crate, tree in dict(TREES, blitz=expected_engine).items():
                if git(workspace / crate, "write-tree") != tree or git(workspace / crate, "diff", "--name-only"):
                    raise ValueError(f"Source changed during {variant} tests: {crate}")
    if outcomes["before"].keys() != outcomes["after"].keys():
        raise ValueError("Integration test inventory changed")
    record["integration_changes"] = {name: [outcomes["before"][name], status]
        for name, status in outcomes["after"].items() if outcomes["before"][name] != status}
    if reports:
        if reports["before"].keys() != reports["after"].keys():
            raise ValueError("WPT inventory changed")
        record["wpt_changes"] = {url: [reports["before"][url], status]
            for url, status in reports["after"].items() if reports["before"][url] != status}
        record["wpt_regressions"] = [issue for url, after in reports["after"].items()
            for issue in losses("counter-bytes", url, reports["before"][url], after)]
    save()
    if any(status == "FAILED" for status in outcomes["after"].values()):
        raise SystemExit("Candidate has failing integration tests; inspect individual failures")
    if record.get("wpt_regressions"):
        raise SystemExit("Candidate has WPT regressions; inspect individual failures")


if __name__ == "__main__":
    main()
