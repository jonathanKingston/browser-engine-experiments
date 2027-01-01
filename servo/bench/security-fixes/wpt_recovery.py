"""Run the frozen 172-page suite after path recovery, preserving source identities.

This is new recovery orchestration. The actual old/new repository WPT runners
remain byte-identical to their recorded revisions; this wrapper is not presented
as the old close-lifecycle wrapper.
"""
import argparse
from collections import Counter
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
WPT_REVISION = "c154e12b61df783fb65da501f1b414c4a35db3bb"
SELECTION_SHA = "b0601b11d5e03d6943d4417fae0bc3559368fe41bbaf0c18b3d595043b812790"
MANIFEST_SHA = "1886f6e5207804105c8acf645a3bebefd9ee8d1c07815e620f43d19771ce080c"
RUNNERS = {
    "3054": ("quietprocessexit", "d9ab3a4b55211c1e110d084505a4f52b6fc2f6b8edfa05c840be25671e182c15"),
    "3110": ("verticaltextareascrollbar", "5fe5ef0a01ed68a9e953fcb9b46b134d6a1c479578be2b791293ad26f1f702b3"),
}
OLD_WRAPPER_SHA = "73224d4c62e2f94566e7a03a99d0525b76ac41bf2a47f37bb8b605db0069cc4b"


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + "\n")


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def frozen_copy(source, destination):
    if destination.exists():
        require(digest(source) == digest(destination), f"Changed frozen input: {destination}")
    else:
        shutil.copyfile(source, destination)


def wait_for_ports():
    # Older jobs may predate the advisory lock. Wait for their listeners;
    # never stop an unknown owner or consume a report from mixed servers.
    ports = [8000, 8001, 8002, 8003, 8443, 8444, 8445, 8446, 8888, 8889, 9000]
    while True:
        occupied = []
        for port in ports:
            with socket.socket() as sock:
                sock.settimeout(.2)
                if sock.connect_ex(('127.0.0.1', port)) == 0:
                    occupied.append(port)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            try:
                sock.bind(('127.0.0.1', 11000))
            except OSError:
                occupied.append(11000)
        if not occupied:
            return
        print(f'Waiting for pre-existing WPT listeners: {occupied}', flush=True)
        time.sleep(15)


def outcomes(report, selected):
    data = read(report)
    rows = data["results"]
    urls = [row["test"] for row in rows]
    require(len(urls) == len(set(urls)) == 172 and set(urls) == set(selected), "Incomplete or changed WPT selection")
    require(data["run_info"]["revision"] == WPT_REVISION, "Wrong report WPT revision")
    return {"pages": len(rows),
            "page_status_counts": dict(Counter(row["status"] for row in rows)),
            "subtest_status_counts": dict(Counter(test["status"] for row in rows for test in row.get("subtests", []))),
            "nonpassing_subtests": [{"test": row["test"], "name": test["name"], "status": test["status"], "message": test.get("message")}
                                    for row in rows for test in row.get("subtests", []) if test["status"] != "PASS"],
            "nonpassing_pages": [{"test": row["test"], "status": row["status"], "message": row.get("message")}
                                 for row in rows if row["status"] not in ("OK", "PASS")]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variant", choices=["before", "candidate"])
    parser.add_argument("--record", type=Path, required=True)
    parser.add_argument("--trees", type=Path, required=True)
    parser.add_argument("--source-repo", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--wpt", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--selection", type=Path, default=Path(__file__).with_name("wpt-urls.txt"))
    parser.add_argument("--runner", type=Path, required=True)
    parser.add_argument("--runner-version", choices=RUNNERS, required=True)
    parser.add_argument("--pins", type=Path, default=ROOT / "servo/pins.json")
    parser.add_argument("--python", type=Path, required=True)
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    stage, runner_sha = RUNNERS[args.runner_version]
    require(digest(args.runner) == runner_sha, "Wrong selected WPT runner bytes")
    require(digest(args.selection) == SELECTION_SHA, "Changed frozen selection")
    selected = args.selection.read_text().splitlines()
    require(len(selected) == len(set(selected)) == 172, "Wrong selection count")
    require(digest(args.manifest) == MANIFEST_SHA, "Changed pinned manifest")
    pins = read(args.pins)
    require(pins["wpt"] == WPT_REVISION, "Wrong WPT pin")
    selected_stage = next(item for item in pins["patches"] if item["name"] == stage)
    stage_tree = selected_stage["trees"]["servo"]
    custom = module("security_recovery_custom", Path(__file__).with_name("run.py"))
    build, binary, resources = custom.verify_build(SimpleNamespace(record=args.record, source_repo=args.source_repo, resources=None))
    require(build["source_trees"] == read(args.trees), "Build source map differs from frozen manifest")
    require(build["features"] == {"media_stack": "dummy", "webrtc": "rtc"}, "Wrong build features")
    actual_prefs = git(args.source_repo, "show", build["source_trees"]["servo"] + ":resources/wpt-prefs.json")
    stage_prefs = git(args.source_repo, "show", stage_tree + ":resources/wpt-prefs.json")
    require(actual_prefs == stage_prefs, "Build preferences differ from selected stage")
    require(git(args.wpt, "rev-parse", "HEAD").decode().strip() == WPT_REVISION, "Wrong WPT revision")
    require(not git(args.wpt, "status", "--porcelain"), "WPT checkout is dirty")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    prefix = args.variant
    record_path = out / (prefix + "-run.json")
    if record_path.exists():
        require(read(record_path).get("status") == "prepared", "Refuse to overwrite a prior run")
    report = out / (prefix + "-report.json")
    require(not report.exists(), "Report already exists")
    prepared = out / prefix
    engine = prepared / "servo"
    target = engine / "target/release"
    target.mkdir(parents=True, exist_ok=True)
    binary_link = target / (stage + "-rtc")
    if binary_link.is_symlink():
        require(binary_link.resolve() == binary, "Changed binary link")
    else:
        require(not binary_link.exists(), "Unexpected existing binary")
        binary_link.symlink_to(binary)
    resources_link = engine / "resources"
    if resources_link.is_symlink():
        require(resources_link.resolve() == binary.parent / "resources", "Changed resources link")
    else:
        require(not resources_link.exists(), "Unexpected existing resources")
        resources_link.symlink_to(binary.parent / "resources", target_is_directory=True)
    if not (engine / ".git").exists():
        subprocess.run(["git", "init", "-q", str(engine)], check=True)
        objects = Path(git(args.source_repo, "rev-parse", "--git-path", "objects").decode().strip())
        if not objects.is_absolute():
            objects = args.source_repo / objects
        (engine / ".git/objects/info/alternates").write_text(str(objects.resolve()) + "\n")
    require(git(engine, "show", stage_tree + ":resources/wpt-prefs.json") == actual_prefs, "Prepared source store differs")
    meta = prepared / "meta"
    meta.mkdir(exist_ok=True)
    frozen_copy(args.manifest, meta / "MANIFEST.json")
    require(set(meta.iterdir()) == {meta / "MANIFEST.json"}, "Expectation metadata must be empty")
    frozen_copy(args.selection, out / "urls.txt")
    snapshots = out / (prefix + "-inputs")
    snapshots.mkdir(exist_ok=True)
    for source, name in [(args.record, "build.json"), (args.trees, "trees.json"), (args.pins, "pins.json"),
                         (args.runner, "servo_wpt.py"), (Path(__file__), "wpt_recovery.py")]:
        frozen_copy(source, snapshots / name)
    (out / (prefix + "-prefs.json")).write_bytes(actual_prefs)
    write(out / (prefix + "-resources.json"), resources)
    command = [str(args.python), str(args.runner.resolve()), "--out", str(prepared), "--wpt", str(args.wpt.resolve()),
               "--stage", stage, "--webrtc", "rtc", "--media-stack", "dummy", "--processes", "2",
               "--urls", str(out / "urls.txt"), "--report", str(report), "--raw-log", str(out / (prefix + "-raw.log"))]
    if args.runner_version == "3110":
        command += ["--series", str(args.pins.resolve().parent)]
    proof = {"variant": prefix, "status": "prepared", "build_record": str(args.record.resolve()),
             "binary": str(binary), "binary_sha256": build["binary_sha256"], "source_trees": build["source_trees"],
             "wpt_revision": WPT_REVISION, "selection": selected, "selection_sha256": SELECTION_SHA,
             "prefs_sha256": hashlib.sha256(actual_prefs).hexdigest(), "runner": str(args.runner.resolve()),
             "runner_sha256": runner_sha, "wrapper_sha256": digest(__file__), "stage_label": stage,
             "stage_tree": stage_tree, "prefs_mode": "exact-build-matches-selected-stage",
             "prefs_source": build["source_trees"]["servo"] + ":resources/wpt-prefs.json",
             "manifest_sha256": MANIFEST_SHA, "expectations": "empty", "mode": "single-process", "processes": 2,
             "media": "dummy", "webrtc": "rtc", "command": command, "valid_comparison_input": False,
             "recovery": {"old_wrapper_sha256": OLD_WRAPPER_SHA, "scope": "New transparent preparation wrapper; exact frozen runner bytes, selection and settings retained. No claim of byte-identical old wrapper."}}
    write(record_path, proof)
    if args.prepare_only:
        print(json.dumps({"status": "prepared", "record": str(record_path), "pages": 172}))
        return
    lock = Path("/private/tmp/browser-engine-experiments-security-wpt.lock")
    environment = dict(os.environ, PYTHONPATH=str(ROOT / "scripts"))
    with lock.open("a") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        wait_for_ports()
        proof["status"] = "running"
        proof["started_at_unix"] = time.time()
        write(record_path, proof)
        with (out / (prefix + "-run.log")).open("wb") as stream:
            result = subprocess.run(command, cwd=ROOT, env=environment, stdout=stream, stderr=subprocess.STDOUT)
        proof["exit_code"] = result.returncode
        proof["finished_at_unix"] = time.time()
        proof["wpt_postcheck_clean"] = not git(args.wpt, "status", "--porcelain")
        proof["binary_postcheck"] = digest(binary) == build["binary_sha256"]
        proof["input_postcheck"] = digest(args.runner) == runner_sha and digest(args.selection) == SELECTION_SHA and digest(args.manifest) == MANIFEST_SHA
        custom.verify_build(SimpleNamespace(record=args.record, source_repo=args.source_repo, resources=None))
        if report.exists():
            proof["report_sha256"] = digest(report)
            try:
                proof["outcomes"] = outcomes(report, selected)
                proof["valid_comparison_input"] = result.returncode == 0 and all(proof[key] for key in ["wpt_postcheck_clean", "binary_postcheck", "input_postcheck"])
            except (ValueError, KeyError) as error:
                proof["report_error"] = str(error)
        proof["status"] = "complete" if proof["valid_comparison_input"] else "failed"
        write(record_path, proof)
    require(proof["valid_comparison_input"], "WPT run failed validation; see preserved run record")


if __name__ == "__main__":
    main()
