"""Verify and run the mandatory 404-page process-mode batch and complete tab suite.

--preflight starts no browser or Servo process. Pending-stage labels are normalized only in
report copies after exact-source and preference checks; raw reports are retained.
--save-prepared imports a completed batch only after its source map is active.
"""
import argparse
import copy
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
HELPER_SPEC = importlib.util.spec_from_file_location("security_custom_run", HERE / "run.py")
HELPERS = importlib.util.module_from_spec(HELPER_SPEC)
HELPER_SPEC.loader.exec_module(HELPERS)
digest, files_in, require = HELPERS.digest, HELPERS.files_in, HELPERS.require
verify_build, write_json = HELPERS.verify_build, HELPERS.write_json
sys.path.insert(0, str(ROOT / "scripts"))
import servo_modes
from replay_servo import binary_name, built_media, built_webrtc
from replay_servo_harness import check_harness, manifest as harness_manifest
from servo_results import process_flag
from servo_score import PINS, reference, source_pins

LOCK = Path("/tmp/browser-engine-experiments-security-wpt.lock")
H2FLOW_TREE = "12e99620beb9a973f9dfe0a70f2d718eca103845"
PAGES_SHA256 = "7ff2c2f8aa802699c77c138334c3d3689e8c17f987c2bb8fb3cf9ecfcb26d74e"
MODES = {"single": "single-process", "multi": "process-per-site"}
ORDER = (("single", 1), ("multi", 1), ("multi", 2), ("single", 2))
PORTS = (8000, 8001, 8002, 8003, 8443, 8444, 8445, 8446, 8888, 8889, 9000)
RESUME_COMMIT = "5a72a3bf1abc184db31bf340bcd243204505677e"
RESUME_WRAPPER = "5b5d0c7ad3c67dddedcb6da108b2196859d0533ddab1d134bd710362adbb1067"
RESUME_TABS = "f2b350114b1d762f8556620ac25f5c6360403dc5203bd7dd88963474a61fd2ae"
CLEANUP_TABS = "fc3972c2d4c0fce3435119dbf2af93b7161e9d0c4a206403045864714139dfec"


def read_json(path):
    return json.loads(path.read_text())


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def tabs_module():
    path = ROOT / "servo/bench/webdriver-tabs.py"
    spec = importlib.util.spec_from_file_location("security_mode_tabs", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    require(len(module.CASES) == 26 and module.KNOWN == {},
            "The frozen tab inventory/KNOWN changed; review before updating this wrapper")
    return module


def check_harness_inputs(wpt):
    pins = harness_manifest("h2flow")
    require(pins["wpt"] == PINS["wpt"] and pins["trees"]["h2flow"] == H2FLOW_TREE,
            "Wrong pinned h2flow harness")
    check_harness(wpt, PINS["wpt"], "h2flow")
    require(digest(wpt / pins["tests"]) == pins["tests_sha256"], "Harness test hash differs")
    return pins


def inventory(manifest, wpt):
    pages = ROOT / "servo/bench/multiprocess-urls.txt"
    require(digest(pages) == PAGES_SHA256, "Mandatory 404-page inventory changed")
    urls = pages.read_text().split()
    require(len(urls) == len(set(urls)) == 404, "Missing or duplicate mandatory URLs")
    pinned, _ = reference()
    require(all(url.startswith("/") and url[1:] in pinned for url in urls),
            "Mandatory URL is outside the pinned inventory")
    data = read_json(manifest)
    require(data.get("url_base") == "/", "Unexpected WPT manifest URL base")
    selected = {}

    def visit(node, prefix=""):
        for name, value in node.items():
            path = prefix + name
            if isinstance(value, dict):
                visit(value, path + "/")
                continue
            for item in value[1:]:
                url = item[0] or "/" + path
                if not url.startswith("/"):
                    url = "/" + url
                if url in urls:
                    require(url not in selected, f"Duplicate manifest URL: {url}")
                    contents = (wpt / path).read_bytes()
                    blob = hashlib.sha1(b"blob " + str(len(contents)).encode() + b"\0" + contents).hexdigest()
                    require(blob == value[0], f"Manifest source hash differs: {path}")
                    selected[url] = {"path": path, "git_blob": blob,
                                     "sha256": hashlib.sha256(contents).hexdigest()}

    for kind in ("testharness", "reftest", "crashtest", "wdspec", "test262"):
        visit(data["items"].get(kind, {}))
    require(set(selected) == set(urls), "WPT manifest omits mandatory URLs")
    return urls, selected


def stage_proof(stage, alias, trees, repo):
    require(re.fullmatch("[a-z]+", stage), "Use a lowercase measured stage name")
    active = source_pins()
    require(alias in active, "Runner stage must exist in active pins")
    require(all(process_flag(alias, mode) == flag for mode, flag in (
        ("single-process", "--single-process"), ("process-per-site", "--multiprocess"))),
        "Runner alias has different process-mode semantics")
    if stage in active:
        require(active[stage] == trees, "Active measured stage differs from the build source map")
        identity = {"kind": "active source map"}
    else:
        pending = ROOT / "servo/pending" / stage / "stage.json"
        require(pending.is_file() and read_json(pending).get("trees") == trees,
                "Pending measured stage differs from the frozen build source map")
        identity = {"kind": "pending source map", "path": str(pending), "sha256": digest(pending)}
    exact = git(repo, "show", trees["servo"] + ":resources/wpt-prefs.json")
    alias_prefs = git(repo, "show", active[alias]["servo"] + ":resources/wpt-prefs.json")
    require(exact == alias_prefs, "Runner alias preferences differ from the exact build")
    return {"measured_stage": stage, "runner_stage": alias, "identity": identity,
            "alias_source_trees": active[alias], "source_trees": trees,
            "prefs_sha256": hashlib.sha256(exact).hexdigest(),
            "normalization": "Only run_info.browser_version in copied WPT reports changes"}


def link_or_copy(source, target):
    try:
        os.link(source, target)
        return "hardlink"
    except OSError:
        shutil.copy2(source, target)
        return "copy"


def verify_files(hashes):
    for name, expected in hashes.items():
        require(digest(Path(name)) == expected, f"Input changed: {name}")


def check_resources(path, expected):
    actual = {name: digest(file) for name, file in files_in(path).items()}
    require(actual == expected, f"Staged runtime resources changed: {path}")


def wait_for_ports():
    # Same lock/port protocol as close-lifecycle/wpt_pair.py. Never kill an owner
    # or unlink the advisory lock, including after a failed run.
    while True:
        occupied = []
        for port in PORTS:
            with socket.socket() as sock:
                sock.settimeout(.2)
                if sock.connect_ex(("127.0.0.1", port)) == 0:
                    occupied.append(port)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            try:
                sock.bind(("127.0.0.1", 11000))
            except OSError:
                occupied.append(11000)
        if not occupied:
            return
        print(f"Waiting for pre-existing WPT listeners: {occupied}", flush=True)
        time.sleep(15)


def run_command(command, log):
    env = {key: value for key, value in os.environ.items() if "proxy" not in key.lower()}
    env.update(PYTHONDONTWRITEBYTECODE="1", UV_OFFLINE="true")
    with log.open("x") as stream:
        return subprocess.run(command, cwd=ROOT, env=env, stdout=stream,
                              stderr=subprocess.STDOUT).returncode


def validate_report(report, mode, proof, urls):
    info = report["run_info"]
    require(info.get("product") == "servo" and info.get("revision") == PINS["wpt"]
            and info.get("harness") == "h2flow", "Wrong WPT product, revision or harness")
    require(info.get("browser_version") == proof["runner_stage"], "Wrong raw WPT stage label")
    flag = "--multiprocess" if mode == "multi" else "--single-process"
    require(info.get("process_mode") == MODES[mode] and info.get("process_flag") == flag
            and info.get("multiprocess", False) is (mode == "multi"), "Unverified WPT process mode")
    names = [row["test"] for row in report["results"]]
    require(len(names) == len(set(names)) == 404 and set(names) == set(urls),
            "WPT report has missing, extra or duplicate pages")
    normalized = copy.deepcopy(report)
    normalized["run_info"]["browser_version"] = proof["measured_stage"]
    return normalized


def validate_tabs(data, stage, module):
    require(data.get("build") == stage and data.get("modes") == ["single", "multi"],
            "Tab suite used a different build or modes")
    require(data.get("all_cases") == sorted(module.CASES)
            and set(data.get("cases", {})) == set(module.CASES), "Incomplete tab inventory")
    wrong, known, outcomes = set(), set(), []
    for name, modes in data["cases"].items():
        require(set(modes) == {"single", "multi"}, f"Missing tab modes: {name}")
        for mode, rows in modes.items():
            require(len(rows) == 1, f"Expected one full tab run per mode: {name}/{mode}")
            row = rows[0]
            require(set(row) == {"result", "panics"} and isinstance(row["panics"], list),
                    f"Malformed tab outcome: {name}/{mode}")
            accepted, reason = module.judge(name, mode, row)
            if not accepted:
                wrong.add(name)
            elif reason:
                known.add(name)
            outcomes.append({"name": name, "mode": mode, "accepted": accepted,
                             "reason": reason, **row})
    require(data.get("wrong") == sorted(wrong) and data.get("known") == sorted(known - wrong),
            "Tab summary differs from individual outcomes")
    return outcomes


def prepare(args):
    require(not args.out.exists(), "Use a fresh output directory")
    trees = read_json(args.trees)
    require(trees and all(re.fullmatch("[0-9a-f]{40}", value) for value in trees.values()),
            "Invalid frozen source manifest")
    build, binary, resources = verify_build(args)
    require(build["source_trees"] == trees, "Build does not match the frozen source manifest")
    require(built_media(binary) == "dummy" and built_webrtc(binary) == "rtc",
            "This frozen validation plan requires the dummy-media/rtc build")
    proof = stage_proof(args.stage, args.runner_stage or args.stage, trees, args.source_repo)
    harness = check_harness_inputs(args.wpt)
    urls, selected_sources = inventory(args.manifest, args.wpt)
    tabs = tabs_module()
    out = args.out.resolve()
    target = out / "servo/target/release"
    target.mkdir(parents=True)
    named = target / args.stage
    binary_method = link_or_copy(binary, named)
    require(not named.is_symlink() and named.resolve().parents[2] == out / "servo",
            "Tab binary must resolve inside its staged Servo directory")
    alias = target / binary_name(proof["runner_stage"], "rtc", media_stack="dummy")
    if alias != named:
        link_or_copy(named, alias)
    shutil.copytree(resources["path"], out / "servo/resources")
    # Servo also searches beside its executable; the tabs helper explicitly uses
    # engine/resources. Both point only inside this isolated prepared workspace.
    (target / "resources").symlink_to(Path("../../resources"), target_is_directory=True)
    (out / "meta").mkdir()
    shutil.copy2(args.manifest, out / "meta/MANIFEST.json")
    shutil.copy2(ROOT / "servo/bench/multiprocess-urls.txt", out / "urls.txt")
    shutil.copy2(args.record, out / "original-build.json")
    shutil.copy2(args.trees, out / "source-trees.json")
    write_json(out / "resources-verification.json", resources)
    scripts = ["servo_wpt.py", "servo_modes.py", "servo_results.py", "servo_score.py",
               "replay_servo.py", "replay_servo_harness.py", "setup.py", "servo_sanitizer.py"]
    inputs = [Path(__file__), HERE / "run.py", ROOT / "servo/bench/webdriver-tabs.py",
              ROOT / "servo/bench/multiprocess-urls.txt", ROOT / "servo/harness/h2flow.json",
              ROOT / "servo/harness/h2flow.patch", *(ROOT / "scripts" / name for name in scripts),
              args.record, args.trees, args.manifest, Path(args.python).resolve()]
    inputs += [out / "original-build.json", out / "source-trees.json", out / "urls.txt",
               out / "meta/MANIFEST.json", out / "resources-verification.json", binary, named, alias]
    common = [str(args.python), str(ROOT / "scripts/servo_wpt.py"), "--out", str(out),
              "--wpt", str(args.wpt), "--harness", "h2flow", "--stage", proof["runner_stage"],
              "--webrtc", "rtc", "--media-stack", "dummy"]
    checks = [{"mode": mode, "command": common + ["--process-mode", value, "--check-process-mode"]}
              for mode, value in MODES.items()]
    runs = []
    for mode, number in ORDER:
        name = f"{mode}{number}"
        runs.append({"name": name, "mode": mode, "status": "not-run",
                     "command": common + ["--process-mode", MODES[mode], "--processes", "4",
                         "--urls", str(out / "urls.txt"), "--report", str(out / f"{name}-report.json"),
                         "--raw-log", str(out / f"{name}-raw.log")]})
    plan = {"kind": "prepared process-mode batch", "runtime_status": "not-run",
            "save_batch": not args.no_save,
            "out": str(out), "binary": str(binary), "binary_sha256": build["binary_sha256"],
            "staged_binary": str(named), "binary_staging": binary_method,
            "source_trees": trees, "stage_proof": proof, "wpt": str(args.wpt),
            "wpt_revision": PINS["wpt"], "harness": harness, "expectations": "empty",
            "selection": urls, "selected_sources": selected_sources,
            "inputs_sha256": {str(path.resolve()): digest(path) for path in inputs},
            "resources": resources, "resource_paths": [str(out / "servo/resources"), str(target / "resources")],
            "process_checks": checks, "runs": runs, "tabs_cases": sorted(tabs.CASES),
            "tabs_expected": {name: expected for name, (_, expected) in tabs.CASES.items()},
            "tabs_known": {}, "tabs_command": [str(args.python), str(ROOT / "servo/bench/webdriver-tabs.py"),
                str(named), "--mode", "single", "--mode", "multi", "--jobs", "1", "--out", str(out / "tabs.json")],
            "lock": str(LOCK), "python": str(args.python), "wrapper_argv": sys.argv}
    write_json(out / "prepared.json", plan)
    return plan


def postcheck(plan):
    verify_files(plan["inputs_sha256"])
    check_harness_inputs(Path(plan["wpt"]))
    for path in plan["resource_paths"]:
        check_resources(Path(path), plan["resources"]["files"])
    require(set(files_in(Path(plan["out"]) / "meta")) == {"MANIFEST.json"},
            "Expectation metadata appeared during validation")


def execute(plan):
    out = Path(plan["out"])
    plan["started_at_unix"] = time.time()
    plan["runtime_status"] = "running"
    write_json(out / "run.json", plan)
    with LOCK.open("a") as lock:
        print(f"Waiting for {LOCK}", flush=True)
        fcntl.flock(lock, fcntl.LOCK_EX)
        postcheck(plan)
        wait_for_ports()
        for check in plan["process_checks"]:
            check["exit_code"] = run_command(check["command"], out / f"check-{check['mode']}.log")
            write_json(out / "run.json", plan)
            require(check["exit_code"] == 0, "Binary failed explicit process-mode check")
        for run in plan["runs"]:
            wait_for_ports()
            name, mode = run["name"], run["mode"]
            run["started_at_unix"] = time.time()
            run["exit_code"] = run_command(run["command"], out / f"{name}-run.log")
            run["finished_at_unix"] = time.time()
            write_json(out / "run.json", plan)
            log = (out / f"{name}-run.log").read_text(errors="replace")
            require(run["exit_code"] == 0 and not any(message in log for message in (
                "Address already in use", "Failed to start HTTP server", "Failed to start websocket server",
                "Operation not permitted")), f"Invalid WPT execution: {name}")
            observed = re.findall(r"Up to (\d+) content processes ran at once", log)
            require(len(observed) == 1 and ((int(observed[0]) > 0) == (mode == "multi")),
                    f"Missing or contradictory process observation: {name}")
            run["observed_content_processes"] = int(observed[0])
            report_path = out / f"{name}-report.json"
            require(report_path.is_file(), f"Missing verified final WPT report: {name}")
            normalized = validate_report(read_json(report_path), mode, plan["stage_proof"], plan["selection"])
            copy_path = out / f"{name}-normalized.json"
            write_json(copy_path, normalized)
            run.update(status="complete", report_sha256=digest(report_path),
                       normalized_sha256=digest(copy_path), raw_sha256=digest(out / f"{name}-raw.log"))
            postcheck(plan)
            write_json(out / "run.json", plan)
        execute_tabs(plan)
    plan.update(runtime_status="complete", finished_at_unix=time.time(), final_provenance_postcheck=True)
    write_json(out / "run.json", plan)
    return finish(out, plan)


def execute_tabs(plan):
    out = Path(plan["out"])
    wait_for_ports()
    plan["tabs_started_at_unix"] = time.time()
    write_json(out / "run.json", plan)
    plan["tabs_exit_code"] = run_command(plan["tabs_command"], out / "tabs-run.log")
    plan["tabs_finished_at_unix"] = time.time()
    write_json(out / "run.json", plan)
    require(plan["tabs_exit_code"] in (0, 1), "Abnormal tab-suite exit")
    plan["tabs_outcomes"] = validate_tabs(read_json(out / "tabs.json"),
                                          plan["stage_proof"]["measured_stage"], tabs_module())
    require((plan["tabs_exit_code"] == 0) == all(row["accepted"] for row in plan["tabs_outcomes"]),
            "Tab exit code differs from individual outcomes")
    postcheck(plan)


def prepare_resume(previous, out, no_save):
    """Accept only the reviewed cleanup-only transition; never rerun or edit WPT raws."""
    require(not out.exists(), "Use a fresh output directory for a tab resume")
    original = read_json(previous / "run.json")
    require(original.get("runtime_status") != "complete" and not (previous / "tabs.json").exists(),
            "Resume is only for the incomplete original tab attempt")
    require([(row["name"], row["mode"]) for row in original["runs"]] ==
            [(f"{mode}{number}", mode) for mode, number in ORDER], "Wrong original run selection")
    require(all(row.get("status") == "complete" and row.get("exit_code") == 0
                for row in original["runs"]), "All four verified WPT runs are required")
    require({row["mode"] for row in original["process_checks"]} == set(MODES)
            and all(row.get("exit_code") == 0 for row in original["process_checks"]),
            "Original process-mode checks did not complete")
    wrapper, helper = Path(__file__).resolve(), ROOT / "servo/bench/webdriver-tabs.py"
    exceptions = {str(wrapper): RESUME_WRAPPER, str(helper): RESUME_TABS}
    require(digest(helper) == CLEANUP_TABS, "Tab helper is not the reviewed cleanup-only correction")
    for path, expected in original["inputs_sha256"].items():
        if path in exceptions:
            require(expected == exceptions[path], f"Unrecognized original helper: {path}")
        else:
            require(digest(Path(path)) == expected, f"Original input changed: {path}")
    require(set(exceptions) <= set(original["inputs_sha256"]), "Original helper identities are missing")
    for run in original["runs"]:
        name = run["name"]
        for suffix, key in (("report.json", "report_sha256"), ("normalized.json", "normalized_sha256"),
                            ("raw.log", "raw_sha256")):
            require(digest(previous / f"{name}-{suffix}") == run[key], "Original WPT evidence changed")
        normalized = validate_report(read_json(previous / f"{name}-report.json"), run["mode"],
                                     original["stage_proof"], original["selection"])
        require(normalized == read_json(previous / f"{name}-normalized.json"), "Original normalization differs")
    out.mkdir(parents=True)
    (out / "meta").mkdir()
    for path in (previous / "meta/MANIFEST.json", previous / "urls.txt", previous / "original-build.json",
                 previous / "source-trees.json", previous / "resources-verification.json"):
        shutil.copy2(path, out / path.relative_to(previous))
    shutil.copy2(previous / "run.json", out / "previous-run.json")
    for path in previous.glob("tabs-*"):
        if path.is_file():
            shutil.copy2(path, out / ("previous-" + path.name))
    for run in original["runs"]:
        for suffix in ("report.json", "normalized.json", "raw.log", "run.log"):
            shutil.copy2(previous / f"{run['name']}-{suffix}", out / f"{run['name']}-{suffix}")
    for mode in MODES:
        shutil.copy2(previous / f"check-{mode}.log", out / f"check-{mode}.log")
    compatibility = {"kind": "verified WPT reuse after cleanup-only tab helper correction",
                     "previous_run": str(previous / "run.json"),
                     "previous_run_sha256": digest(previous / "run.json"),
                     "previous_commit": RESUME_COMMIT, "changed_helpers": {},
                     "wpt_runs_reexecuted": 0, "tab_cases_unchanged": 26,
                     "note": "Original WPT commands and times describe the earlier execution. Only the full tab suite is rerun."}
    for path, expected in exceptions.items():
        name = Path(path).name
        contents = git(ROOT, "show", RESUME_COMMIT + ":" + str(Path(path).relative_to(ROOT)))
        require(hashlib.sha256(contents).hexdigest() == expected, "Original committed helper hash differs")
        (out / ("previous-" + name)).write_bytes(contents)
        compatibility["changed_helpers"][path] = {"before_sha256": expected, "after_sha256": digest(Path(path))}
    patch = git(ROOT, "diff", RESUME_COMMIT, "--", str(wrapper.relative_to(ROOT)), str(helper.relative_to(ROOT)))
    (out / "cleanup-resume.patch").write_bytes(patch)
    compatibility["patch_sha256"] = digest(out / "cleanup-resume.patch")
    write_json(out / "resume-compatibility.json", compatibility)
    plan = copy.deepcopy(original)
    plan.update(out=str(out), runtime_status="not-run", resumed_from=str(previous),
                save_batch=original.get("save_batch", False) and not no_save)
    for key in ("finished_at_unix", "tabs_exit_code", "tabs_outcomes", "final_provenance_postcheck"):
        plan.pop(key, None)
    plan["tabs_command"][-1] = str(out / "tabs.json")
    for path in exceptions:
        plan["inputs_sha256"][path] = digest(Path(path))
    for path in out.iterdir():
        if path.is_file() and path.name.startswith(("previous-", "cleanup-", "resume-")):
            plan["inputs_sha256"][str(path)] = digest(path)
    postcheck(plan)
    write_json(out / "prepared.json", plan)
    return plan


def resume_tabs(plan):
    out = Path(plan["out"])
    plan.update(runtime_status="running", started_at_unix=time.time())
    with LOCK.open("a") as lock:
        print(f"Waiting for {LOCK}", flush=True)
        fcntl.flock(lock, fcntl.LOCK_EX)
        postcheck(plan)
        execute_tabs(plan)
    plan.update(runtime_status="complete", finished_at_unix=time.time(), final_provenance_postcheck=True)
    write_json(out / "run.json", plan)
    return finish(out, plan)


def finish(out, plan):
    groups = {mode: [servo_modes.read(out / f"{mode}{number}-normalized.json", mode == "multi")
                    for number in (1, 2)] for mode in MODES}
    builds = [build for group in groups.values() for _, build in group]
    require(all(build == builds[0] for build in builds), "The four WPT runs differ in build configuration")
    single, multi = ([rows for rows, _ in groups[mode]] for mode in MODES)
    different, unstable = servo_modes.compare(single, multi)
    batch = servo_modes.record("batch", builds[0], [2, 2], single, different, unstable, read_json(out / "tabs.json"))
    write_json(out / "batch-prepared.json", batch)
    evidence = [out / "run.json", out / "batch-prepared.json", out / "tabs.json", out / "tabs-run.log"]
    evidence += [out / f"check-{mode}.log" for mode in MODES]
    for run in plan["runs"]:
        evidence += [out / f"{run['name']}-{suffix}" for suffix in
                     ("report.json", "normalized.json", "raw.log", "run.log")]
    proof = {"kind": "source-verified completed batch awaiting active-stage import",
             "stage": plan["stage_proof"]["measured_stage"], "source_trees": plan["source_trees"],
             "binary_sha256": plan["binary_sha256"], "inputs_sha256": plan["inputs_sha256"],
             "evidence_sha256": {str(path): digest(path) for path in evidence},
             "different": different, "unstable": unstable, "saved": False}
    write_json(out / "batch-proof.json", proof)
    if plan["save_batch"] and proof["stage"] in source_pins():
        save_prepared(out)
    else:
        reason = "--no-save was requested" if not plan["save_batch"] else "Measured stage is pending"
        print(f"{reason}; prepared batch retained without changing dashboard results.", flush=True)
    return bool(different or batch["tabs"]["wrong"])


def save_prepared(out):
    proof, plan = read_json(out / "batch-proof.json"), read_json(out / "run.json")
    require(plan.get("runtime_status") == "complete" and plan.get("finished_at_unix")
            and plan.get("final_provenance_postcheck") is True,
            "Cannot import a preflight or incomplete batch")
    require(proof["source_trees"] == source_pins().get(proof["stage"]),
            "Measured source map is not the active stage; leave the prepared batch unchanged")
    require(proof["source_trees"] == plan["source_trees"] and proof["binary_sha256"] == plan["binary_sha256"],
            "Batch proof and completed run identities differ")
    verify_files(proof["evidence_sha256"])
    # Pending stage metadata can acquire measured reports during promotion. The
    # frozen source manifest, build, binary, harness and helper hashes stay fixed.
    verify_files(proof["inputs_sha256"])
    tabs = tabs_module()
    validate_tabs(read_json(out / "tabs.json"), proof["stage"], tabs)
    for run in plan["runs"]:
        normalized = validate_report(read_json(out / f"{run['name']}-report.json"),
                                     run["mode"], plan["stage_proof"], plan["selection"])
        require(normalized == read_json(out / f"{run['name']}-normalized.json"), "Normalized report changed")
    destination = servo_modes.SAVED / f"batch-{proof['stage']}.json"
    require(not destination.exists(), "Saved batch already exists; do not overwrite it")
    command = [plan["python"], str(ROOT / "scripts/servo_modes.py"), "--single",
               *(str(out / f"single{number}-normalized.json") for number in (1, 2)), "--multi",
               *(str(out / f"multi{number}-normalized.json") for number in (1, 2)),
               "--tabs", str(out / "tabs.json"), "--save", "batch"]
    code = run_command(command, out / "save-batch.log")
    require(code in (0, 1) and destination.is_file(), "Batch import did not produce a record")
    require(read_json(destination) == read_json(out / "batch-prepared.json"), "Saved batch differs from prepared record")
    write_json(out / "saved-batch.json", {"command": command, "exit_code": code,
               "path": str(destination), "sha256": digest(destination)})
    print(f"Saved source-verified batch: {destination}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", type=Path)
    parser.add_argument("--trees", type=Path, help="Frozen full source-tree manifest")
    parser.add_argument("--source-repo", type=Path, help="Read-only source object provider")
    parser.add_argument("--resources", type=Path, help="Optional explicit binary-sibling resources")
    parser.add_argument("--wpt", type=Path, help="Full prepared h2flow checkout")
    parser.add_argument("--manifest", type=Path, help="Cached pinned WPT MANIFEST.json; no expectations")
    parser.add_argument("--python", type=Path, help="Python 3.11+ with the WPT runner dependencies")
    parser.add_argument("--stage", help="Actual measured stage, including a pending stage")
    parser.add_argument("--runner-stage", help="Explicit active alias with byte-identical preferences")
    parser.add_argument("--out", type=Path, help="Fresh isolated output directory")
    parser.add_argument("--preflight", action="store_true", help="Verify and stage only; start no browser or Servo process")
    parser.add_argument("--no-save", action="store_true", help="Keep prepared evidence without importing dashboard counts")
    parser.add_argument("--resume-tabs", type=Path, help="Reuse verified WPT runs after the reviewed tab cleanup correction")
    parser.add_argument("--save-prepared", type=Path, help="Import this completed batch after exact-source promotion")
    args = parser.parse_args()
    require(sys.version_info >= (3, 11), "Use Python 3.11 or newer")
    if args.save_prepared:
        require(not any((args.record, args.trees, args.source_repo, args.resources, args.wpt,
                         args.manifest, args.python, args.stage, args.runner_stage, args.out, args.preflight,
                         args.no_save, args.resume_tabs)),
                "--save-prepared takes no other options")
        with LOCK.open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            save_prepared(args.save_prepared.resolve())
        return 0
    if args.resume_tabs:
        require(args.out and not any((args.record, args.trees, args.source_repo, args.resources, args.wpt,
                                     args.manifest, args.python, args.stage, args.runner_stage)),
                "--resume-tabs requires --out and accepts only --no-save or --preflight")
        with LOCK.open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            plan = prepare_resume(args.resume_tabs.resolve(), args.out.resolve(), args.no_save)
        return 0 if args.preflight else resume_tabs(plan)
    for name in ("record", "trees", "source_repo", "wpt", "manifest", "python", "stage", "out"):
        require(getattr(args, name), f"Missing --{name.replace('_', '-')}")
        if isinstance(getattr(args, name), Path):
            # Resolving a venv's Python symlink changes sys.prefix and loses its
            # WPT dependencies. Hash the real executable but invoke the venv path.
            path = getattr(args, name)
            setattr(args, name, path.absolute() if name == "python" else path.resolve())
    # Harness verification uses Git write-tree, which briefly locks its index.
    # Serialize preparation too, then release before execute() acquires the lock.
    with LOCK.open("a") as lock:
        print(f"Waiting for {LOCK} before preparation", flush=True)
        fcntl.flock(lock, fcntl.LOCK_EX)
        plan = prepare(args)
    print(json.dumps({"prepared": str(args.out), "pages": 404, "runs": 4,
                      "tab_cases": 26, "runtime_status": "not-run"}), flush=True)
    return 0 if args.preflight else execute(plan)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print(f"Mode validation failed: {error}", file=sys.stderr)
        raise SystemExit(2)
