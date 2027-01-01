"""Run frozen custom suites on a verified build; keep each suite's raw outcomes.

Requires Python 3.11+. --preflight verifies provenance and writes the exact plan
without starting a browser. WPT and native component checks have separate runners.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SUITES = ("csp-adoption", "csp-adoption-disabled", "csp-reporting", "csp-observer",
          "remote-close", "familiarity", "process-local", "balance", "balance-disabled")
ADOPTION_CASES = """domparser template createHTMLDocument inert-clone active-import active-assignment
domparser-getter-while-inert template-getter-while-inert empty-source tiny-source large-source
remove-before-adoption remove-after-adoption remove-after-compilation replace-while-inert
replace-after-adoption window-forwarded-body-handler window-forwarded-frameset-handler
inert-body-forwarded-handler-remains-ignored move-uncompiled-to-allow move-uncompiled-to-enforce
deferred-handler-state-retained-after-move blocked-active-handler-not-resurrected
idl-handler-on-inert-element raw-active-inert-active-getter compiled-active-inert-active-getter
compiled-handler-preserved-on-move""".split()
REPORTING_CASES = """parser-near parser-far document-write set-attribute inner-html
insert-adjacent-html replacement-initial replacement-new empty tiny newlines moderate-long
function-assignment""".split()
FAMILIARITY_CASES = """same-disowned csp-opaque-disowned error-document-disowned disowned-cross-to-same
disowned-same-to-cross reopen-disowned reused-owner newly-sandboxed-creator escaped-disowned""".split()
CLOSE_CASES = [f"{origin}-{name}" for origin in ("same", "cross") for name in (
    "denied", "allowed", "activation-missing", "activation-present", "click-denied",
    "restrict-attribute", "relax-attribute", "restrict-reload", "relax-reload",
    "own-popup", "disowned")] + ["cross-disowned-unsandboxed", "history", "stale", "coop"]
BALANCE_CASES = """empty one small threshold-1024 threshold-1025 large forced-breaks first-line
first-indent hanging-indent negative-indent zero-width-hanging one-width-hanging ten-width-hanging
pre-wrap break-spaces punctuation soft-hyphens cloned-edges nested-cloned-edges clamp clamp-ellipsis
vertical vertical-lr wrap-off wrap-back-on tiny-width huge-width small-again empty-again
display-rebuild""".split()
PAYLOAD_CASES = """cross-site-messageerror storage worker delayed-worker-port clone-failure-and-repeat
discard-unstarted-port worker-teardown broadcast-live-and-closed broadcast-no-other-recipients""".split()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def files_in(directory):
    require(directory.is_dir(), f"Missing directory: {directory}")
    files = {p.relative_to(directory).as_posix(): p for p in sorted(directory.rglob("*"))
             if p.is_file()}
    require(files, f"Empty directory: {directory}")
    return files


def verify_build(args):
    record = json.loads(args.record.read_text())
    require(record.get("kind") == "build" and record.get("exit_code") == 0
            and record.get("source_postcheck") == "pass" and not record.get("error"),
            "The build record must have kind=build, exit_code=0 and source_postcheck=pass")
    require(record.get("finished_at_unix"), "The build record is not finished")
    trees = record.get("source_trees", {})
    require(trees.get("servo"), "The build record has no Servo source tree")
    binary = Path(record["binary"]).expanduser().resolve(strict=True)
    require(binary.is_file() and os.access(binary, os.X_OK), f"Not an executable: {binary}")
    require(digest(binary) == record.get("binary_sha256"), "Binary SHA-256 differs from the build record")
    if "binary_size" in record:
        require(binary.stat().st_size == record["binary_size"], "Binary size differs from the build record")
    resources = binary.parent / "resources"
    if args.resources:
        require(args.resources.resolve(strict=True) == resources.resolve(strict=True),
                "--resources must be the binary's sibling resources directory used by Servo")
    actual = {name: digest(path) for name, path in files_in(resources).items()}
    require("wpt-prefs.json" in actual, "Runtime resources omit wpt-prefs.json")
    proof = {"path": str(resources), "files": actual, "servo_source_tree": trees["servo"],
             "resources_tree": None}
    repo = args.source_repo.resolve(strict=True) if args.source_repo else None
    if repo:
        proof["resources_tree"] = subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", trees["servo"] + ":resources"], text=True).strip()
        proof["repository"] = str(repo)
    saved = record.get("resources")
    if saved:
        recorded_tree = saved.get("source_tree")
        if recorded_tree == trees["servo"]:
            proof["recorded_tree_kind"] = "servo source root"
        else:
            require(repo, "Resource-subtree manifest needs --source-repo to verify the exact Servo:resources tree")
            require(recorded_tree == proof["resources_tree"], "Recorded resource subtree differs from the Servo source tree")
            proof["recorded_tree_kind"] = "resources subtree"
        proof["recorded_source_tree"] = recorded_tree
        require(saved.get("files") == actual, "Runtime resources differ from the build's resource manifest")
        proof["verification"] = "build resource manifest"
    else:
        require(repo, "Legacy build record needs --source-repo to verify runtime resources")
        output = subprocess.check_output(["git", "-C", str(repo), "ls-tree", "-rz",
                                          trees["servo"] + ":resources"])
        expected = {}
        for entry in output.split(b"\0"):
            if not entry:
                continue
            metadata, name = entry.split(b"\t", 1)
            mode, kind, object_id = metadata.decode().split()
            require(kind == "blob" and mode in ("100644", "100755"),
                    "Unexpected resource entry in the recorded source tree")
            expected[name.decode()] = object_id
        require(set(expected) == set(actual), "Runtime resource file selection differs from the source tree")
        for name, object_id in expected.items():
            data = (resources / name).read_bytes()
            blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
            require(blob == object_id, f"Runtime resource differs from source tree: {name}")
        proof.update(verification="exact Git source tree", repository=str(repo), git_blobs=expected)
    return record, binary, proof


def suite_plan(name, binary, out, tree, balance_runner):
    bench = ROOT / "servo/bench"
    folder = out / name
    result = folder / "results.json"
    if name.startswith("csp-adoption"):
        runner = bench / "cspadoption/probe.py"
        assets = [runner, runner.with_name("regression.html")]
        argv = ["--engine", "servo", "--binary", str(binary), "--output", str(result),
                "--source-tree", tree]
        if name.endswith("-disabled"):
            argv += ["--pref", "compat_csp_adopted_handler_policy_enabled=false",
                     "--expect-deferred-check", "disabled"]
    elif name in ("csp-reporting", "csp-observer"):
        runner = bench / "csp-handler-positions" / ("run.py" if name == "csp-reporting" else "report_observer.py")
        assets = [runner, runner.with_name("probe.js" if name == "csp-reporting" else "report-observer.js")]
        if name == "csp-observer":
            assets.append(runner.with_name("run.py"))
        argv = ["--binary", str(binary), "--output", str(result)]
    elif name in ("remote-close", "familiarity"):
        runner = bench / "remote-close" / ("check.py" if name == "remote-close" else "familiarity.py")
        assets = [runner]
        if name == "familiarity":
            assets.append(runner.with_name("check.py"))
        argv = [str(binary), str(folder)]
    elif name == "process-local":
        runner = bench / "process-local/run.py"
        assets = [runner, runner.with_name("payloads.js")]
        argv = ["--repo", str(ROOT), "--binary", str(binary), "--out", str(folder)]
    else:
        runner = balance_runner or bench / "balancework/integration.py"
        assets = [runner, runner.with_name("integration.html")]
        argv = ["--binary", str(binary), "--output", str(result)]
        if name.endswith("-disabled"):
            argv.append("--disable-balance")
    # External balance fixtures import their own repository's Browser helper.
    helper = runner.resolve().parents[3] / "scripts/servo_browser.py"
    assets.append(helper)
    inputs = {str(path.resolve(strict=True)): digest(path) for path in assets}
    return {"suite": name, "argv": [sys.executable, str(runner.resolve()), *argv],
            "cwd": str(ROOT), "result": str(result), "inputs_sha256": inputs,
            "status": "not-run", "exit_code": None}


def named_rows(rows, names, label):
    require(isinstance(rows, list), f"{label}: missing rows")
    found = [row.get("name") for row in rows]
    require(len(found) == len(names) and set(found) == set(names), f"{label}: missing, extra or duplicate cases")
    return rows


def checks_in(rows, flag, label):
    require(isinstance(rows, list) and rows, f"{label}: missing assertions")
    require(all(isinstance(row.get(flag), bool) and isinstance(row.get("name"), str)
                for row in rows), f"{label}: incomplete assertions")
    require(len({row["name"] for row in rows}) == len(rows), f"{label}: duplicate assertions")
    return [{"name": label + "/" + row["name"], "pass": row[flag]} for row in rows]


def validate_result(name, data, binary_hash):
    require(data.get("binary_sha256") == binary_hash, "Suite result identifies a different binary")
    outcomes = []
    if name.startswith("csp-"):
        adoption = name.startswith("csp-adoption")
        modes = ("enforce", "report-only", "allow", "nonce", "hash-only", "hash-unsafe") if adoption else ("enforce", "report-only")
        rows = data.get("results", {})
        require(set(rows) == set(modes), "Missing or extra CSP modes")
        names = ADOPTION_CASES if adoption else (REPORTING_CASES if name == "csp-reporting" else ["parser-observer", "dynamic-observer"])
        for mode in modes:
            row = rows[mode]
            require(row.get("done") is True and "error" not in row, f"{mode}: incomplete page execution")
            cases = named_rows(row.get("cases"), names, mode)
            before = len(outcomes)
            for case in cases:
                require("error" not in case, f"{mode}/{case['name']}: fixture error")
                key, flag = ("assertions", "passed") if adoption else ("checks", "pass")
                outcomes += checks_in(case.get(key), flag, mode + "/" + case["name"])
            if not adoption:
                outcomes += checks_in(row.get("checks"), "pass", mode)
            count = 162 if adoption else (48 if name == "csp-observer" else (132 if mode == "enforce" else 142))
            require(len(outcomes) - before == count, f"{mode}: partial assertion selection")
    elif name in ("remote-close", "familiarity"):
        for row in named_rows(data.get("results"), CLOSE_CASES if name == "remote-close" else FAMILIARITY_CASES, name):
            require("error" not in row and isinstance(row.get("pass"), bool), f"{row['name']}: fixture error or missing outcome")
            outcomes.append({"name": row["name"], "pass": row["pass"]})
    elif name == "process-local":
        profiles = data.get("profiles", [])
        expected = [(flags, headers) for flags in (["--single-process"], ["--single-process", "--force-ipc"], ["--multiprocess"])
                    for headers in (False, True)]
        require(len(profiles) == len(expected), "Missing payload profiles")
        for row, (flags, headers) in zip(profiles, expected):
            label = "+".join(flags) + ("/isolated-headers" if headers else "/plain")
            isolated = headers and flags == ["--multiprocess"]
            require(row.get("mode") == flags and row.get("coop_coep") is headers
                    and row.get("expected_isolation") is isolated, f"{label}: wrong profile")
            require("error" not in row, f"{label}: fixture error")
            names = ["admission"] + ["wasm/" + case for case in PAYLOAD_CASES]
            if isolated:
                names += ["empty-shared-buffer", "mixed-worker"] + ["sab/" + case for case in PAYLOAD_CASES]
            for case in named_rows(row.get("tests"), names, label):
                outcomes.append({"name": label + "/" + case["name"], "pass": "error" not in case})
            require(row.get("shutdown_queued", {}).get("ports") == 32
                    and isinstance(row.get("shutdown_exit_code"), int), f"{label}: incomplete shutdown observation")
            outcomes.append({"name": label + "/graceful-shutdown", "pass": row["shutdown_exit_code"] == 0})
    else:
        result = data.get("result")
        require(isinstance(result, dict) and isinstance(result.get("supported"), bool), "Missing balance result")
        enabled = name == "balance"
        outcomes.append({"name": "feature-support", "pass": result["supported"] == enabled})
        for row in named_rows(result.get("results"), BALANCE_CASES, name):
            require(isinstance(row.get("matches"), bool) and isinstance(row.get("changed"), dict)
                    and isinstance(row.get("fresh"), dict), f"{row['name']}: incomplete geometry result")
            outcomes.append({"name": row["name"] + "/fresh-layout", "pass": row["matches"]})
            if enabled and row["name"].endswith("width-hanging"):
                require(isinstance(row.get("improves"), bool), f"{row['name']}: missing balance quality observation")
                outcomes.append({"name": row["name"] + "/variance", "pass": row["improves"]})
            if not enabled:
                wrap = row["changed"].get("style", {}).get("wrap")
                require(isinstance(wrap, str), f"{row['name']}: missing computed wrap style")
                outcomes.append({"name": row["name"] + "/disabled", "pass": wrap != "balance"})
    return outcomes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", required=True, type=Path, help="Completed build JSON; never modified")
    parser.add_argument("--out", required=True, type=Path, help="New output directory; existing paths are refused")
    parser.add_argument("--source-repo", type=Path, help="Read-only Git provider for legacy resource verification")
    parser.add_argument("--resources", type=Path, help="Assert the binary's sibling resource directory")
    parser.add_argument("--suite", action="append", choices=SUITES, help="Repeatable; default is every suite")
    parser.add_argument("--balance-runner", type=Path, help="Explicit integration.py while balance fixtures are not imported")
    parser.add_argument("--match", type=Path, help="Require the same suite selection and frozen inputs as an earlier summary.json")
    parser.add_argument("--allow-assertion-failures", action="store_true", help="Accept complete baseline assertion failures; never incomplete results")
    parser.add_argument("--preflight", action="store_true", help="Verify inputs and write the plan without launching browsers")
    args = parser.parse_args()
    require(sys.version_info >= (3, 11), "Use Python 3.11 or newer")
    args.record = args.record.expanduser().resolve(strict=True)
    args.out = args.out.expanduser().resolve()
    require(not args.out.exists(), f"Output must be fresh: {args.out}")
    names = args.suite or list(SUITES)
    require(len(names) == len(set(names)), "A suite may only be selected once")
    record, binary, resources = verify_build(args)
    plans = [suite_plan(name, binary, args.out, record["source_trees"]["servo"], args.balance_runner) for name in names]
    inputs = {path: sha for plan in plans for path, sha in plan["inputs_sha256"].items()}
    inputs[str(Path(__file__).resolve())] = digest(Path(__file__))
    if args.match:
        previous = json.loads(args.match.read_text())
        require(previous.get("inputs_sha256") == inputs, "Inputs differ from --match summary")
        require([row["suite"] for row in previous.get("suites", [])] == names,
                "Suite selection differs from --match summary")
        require(previous.get("python") == sys.version, "Python version differs from --match summary")
        require(previous.get("build_features") == record.get("features"),
                "Build features differ from --match summary")
    args.out.mkdir(parents=True)
    shutil.copyfile(args.record, args.out / "build-record.json")
    write_json(args.out / "resources-verification.json", resources)
    snapshots = {}
    for index, (path, sha) in enumerate(sorted(inputs.items())):
        folder = args.out / "inputs" / str(index)
        folder.mkdir(parents=True)
        shutil.copyfile(path, folder / Path(path).name)
        require(digest(folder / Path(path).name) == sha, f"Input changed while taking snapshot: {path}")
        snapshots[path] = str((folder / Path(path).name).relative_to(args.out))
    summary = {"scope": "Separate bounded custom suites; no aggregate browser security score.",
               "status": "preflight" if args.preflight else "running", "python": sys.version,
               "platform": platform.platform(), "argv": sys.argv, "build_record": str(args.record),
               "build_record_sha256": digest(args.record), "binary": str(binary),
               "binary_sha256": record["binary_sha256"], "source_trees": record["source_trees"],
               "build_features": record.get("features"), "build_environment": record.get("environment"),
               "inputs_sha256": inputs, "input_snapshots": snapshots,
               "match": str(args.match.resolve()) if args.match else None,
               "allow_assertion_failures": args.allow_assertion_failures,
               "started_at_unix": time.time(), "suites": plans}
    summary_path = args.out / "summary.json"
    write_json(summary_path, summary)
    if args.preflight:
        print(f"Preflight passed; no browsers started. Plan: {summary_path}")
        return 0
    failed = False
    for plan in plans:
        folder = Path(plan["result"]).parent
        folder.mkdir()
        plan["started_at_unix"] = time.time()
        plan["status"] = "running"
        write_json(summary_path, summary)
        try:
            require(all(digest(Path(path)) == sha for path, sha in inputs.items()), "Runner or fixture changed after preflight")
            require(digest(binary) == record["binary_sha256"], "Binary changed after preflight")
            require({name: digest(path) for name, path in files_in(binary.parent / "resources").items()} == resources["files"],
                    "Runtime resources changed after preflight")
            with (folder / "runner.log").open("wb") as log:
                result = subprocess.run(plan["argv"], cwd=plan["cwd"], stdout=log, stderr=subprocess.STDOUT,
                                        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
            plan["exit_code"] = result.returncode
            require(result.returncode in (0, 1), "Suite process did not exit with a normal assertion status")
            data = json.loads(Path(plan["result"]).read_text())
            outcomes = validate_result(plan["suite"], data, record["binary_sha256"])
            assertion_failures = any(not row["pass"] for row in outcomes)
            require(result.returncode == int(assertion_failures), "Suite exit status disagrees with individual outcomes")
            require(all(digest(Path(path)) == sha for path, sha in inputs.items()), "Runner or fixture changed during execution")
            require(digest(binary) == record["binary_sha256"], "Binary changed during execution")
            require({name: digest(path) for name, path in files_in(binary.parent / "resources").items()} == resources["files"],
                    "Runtime resources changed during execution")
            plan["outcomes"] = outcomes
            plan["status"] = "assertion-failures" if assertion_failures else "pass"
            failed |= assertion_failures and not args.allow_assertion_failures
        except (OSError, ValueError, KeyError, TypeError) as error:
            plan["status"] = "incomplete"
            plan["error"] = str(error)
            failed = True
        finally:
            plan["finished_at_unix"] = time.time()
            plan["artifacts_sha256"] = {name: digest(path) for name, path in files_in(folder).items()} if any(folder.iterdir()) else {}
            write_json(summary_path, summary)
        print(json.dumps({key: plan.get(key) for key in ("suite", "status", "exit_code", "error")}), flush=True)
    summary["status"] = "failed" if failed else "complete"
    summary["finished_at_unix"] = time.time()
    write_json(summary_path, summary)
    return int(failed)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        print(f"Preflight failed: {error}", file=sys.stderr)
        raise SystemExit(2)
