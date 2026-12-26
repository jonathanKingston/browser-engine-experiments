"""Carry the series onto Servo main, test it and queue one upgrade for GitHub's required checks."""
import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

from replay_servo import HISTORY, SOURCES
from servo_drift import BRANCHES, REBASE, crate_targets, upstream
from servo_rebase_validate import validate
from servo_resolve import resolve_all
from servo_score import PINS, REBASES
from setup import ROOT, git

REPO = HISTORY.removeprefix("https://github.com/").removesuffix(".git")


def gh(*args):
    return subprocess.check_output(["gh", *args], cwd=ROOT, text=True).strip()


def check_rules():
    """Never request a merge if main has lost its required GitHub Actions check."""
    rules = json.loads(gh("api", f"repos/{REPO}/rules/branches/main"))
    if not any(check["context"] == "ci-ok" and check.get("integration_id") == 15368
               for rule in rules if rule["type"] == "required_status_checks"
               for check in rule["parameters"]["required_status_checks"]):
        raise ValueError("main must require ci-ok from GitHub Actions")


def save(path, state):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(state, indent=2) + "\n")
    temp.replace(path)


def target(out, pins):
    """Keep the same target across retries, even when Servo main moves overnight."""
    path = out / "target.json"
    previous = json.loads(path.read_text()) if path.exists() else {}
    if previous.get("pins") == pins and not previous.get("closed"):
        return previous
    revision = upstream(SOURCES["servo"], BRANCHES["servo"])
    if revision == PINS["servo"] or revision == previous.get("closed"):
        return None
    if not re.fullmatch("[0-9a-f]{40}", revision) or any(r["from"] == revision for r in REBASES):
        raise ValueError(f"Unexpected upstream Servo revision {revision}")
    if previous:
        for name in ("checkout", "rebase"):
            if (out / name).exists():
                shutil.rmtree(out / name)
    state = {"pins": pins, "servo": revision, "wpt": PINS["wpt"]}
    save(path, state)
    return state


@contextmanager
def model_server(out, port):
    """Start a local model only on a resolvable conflict. Release it before the builds."""
    url = f"http://127.0.0.1:{port}"
    server = None

    def ready():
        return subprocess.run(["curl", "-fs", "-m", "5", url + "/v1/models"],
                              stdout=subprocess.DEVNULL).returncode == 0

    def start():
        nonlocal server
        if ready():
            return
        program = os.environ.get("MUSE_INFERENCE", Path.home() / "muse-glimmer/venv/bin/muse-inference")
        with (out / "model.log").open("w") as log:
            server = subprocess.Popen([program, "serve", "--host", "127.0.0.1", "--port",
                                       str(port), "--concurrency", "1"], stdout=log, stderr=log)
        for _ in range(60):
            if server.poll() is not None:
                break
            if ready():
                return
            time.sleep(2)
        raise ValueError(f"The model server did not start. See {out / 'model.log'}")

    try:
        yield url, start
    finally:
        if server and server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=15)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


def candidate(out, base, series, report, title):
    """Commit in a disposable clone. Leave the scheduler's checkout on main."""
    with tempfile.TemporaryDirectory(dir=out) as temp:
        repo = Path(temp) / "repo"
        git(ROOT, "clone", "-q", "--shared", "--no-checkout", str(ROOT), str(repo))
        # On a case-insensitive volume Git cannot check out both spellings of Stream.jsx.
        if git(repo, "config", "--default", "false", "--bool", "core.ignorecase") == "true":
            git(repo, "sparse-checkout", "set", "--no-cone", "/*", "!/servo/libraries/react/src/stream.jsx")
        git(repo, "checkout", "-q", "--detach", base)
        notes = out / "rebase/notes.md"
        subprocess.run([sys.executable, "scripts/servo_rebase_record.py", "--base", base,
                        "--series", series, "--report", report,
                        *(["--notes", notes] if notes.exists() else [])], cwd=repo, check=True)
        git(repo, "add", "--", "servo")
        git(repo, "commit", "-qm", title)
        commit = git(repo, "rev-parse", "HEAD")
        # Retain the exact tested commit across a failed push, PR creation or auto-merge request.
        git(ROOT, "fetch", "-q", str(repo), "HEAD")
        git(ROOT, "update-ref", "refs/servo-rebase/validated", commit)
        return commit


def publish(out, state):
    """Resume only our own validated head. Do not reopen a PR or overwrite a branch."""
    commit = state["commit"]
    branch = f"rebase/servo-{state['servo'][:12]}-{state['pins'][:10]}"
    if git(ROOT, "rev-parse", "refs/servo-rebase/validated") != commit:
        raise ValueError("The validated commit has changed")
    prs = json.loads(gh("pr", "list", "-R", REPO, "--head", branch, "--state", "all",
                        "--json", "state,baseRefName,headRefOid,isCrossRepository,isDraft,"
                        "autoMergeRequest,url,mergeable,statusCheckRollup"))
    if prs:
        pr = prs[0]
        if (len(prs) != 1 or pr["isCrossRepository"] or pr["baseRefName"] != "main" or
                pr["headRefOid"] != commit or pr["isDraft"]):
            raise ValueError(f"Unexpected pull request for {branch}. Refusing to merge")
        if pr["state"] == "CLOSED":
            save(out / "target.json", {**state, "closed": state["servo"]})
            print(f"Leaving {pr['url']} closed.")
            return
        url = pr["url"]
        if pr["state"] == "MERGED":
            print(f"{url} merged.")
            return
        if pr["mergeable"] == "CONFLICTING":
            raise ValueError(f"{url} conflicts with main")
        for check in pr["statusCheckRollup"]:
            if (check.get("name") == "ci-ok" and check.get("status") == "COMPLETED" and
                    check.get("conclusion") != "SUCCESS"):
                raise ValueError(f"ci-ok ended with {check['conclusion']} on {url}")
        if pr["autoMergeRequest"]:
            print(f"{url} is queued.")
            return
        if state.get("queued"):
            raise ValueError(f"Auto-merge was disabled on {url}. Leaving it disabled")
    else:
        check_rules()
        ref = "refs/heads/" + branch
        remote = git(ROOT, "ls-remote", "--heads", "origin", ref)
        if remote and remote.split()[0] != commit:
            raise ValueError(f"Another commit already owns {branch}")
        if not remote:
            git(ROOT, "push", "origin", f"{commit}:{ref}")
        body = (f"Move Servo from `{PINS['servo']}` to `{state['servo']}` at the pinned WPT revision. "
                "The complete series applied. The old and new revisions ran the same pages with "
                "and without our patches. See the rebase notes and the saved comparison in this PR.")
        url = gh("pr", "create", "-R", REPO, "--head", branch, "--base", "main",
                 "--title", state["title"], "--body", body)
    print(url, flush=True)
    check_rules()
    gh("pr", "merge", url, "-R", REPO, "--auto", "--merge", "--match-head-commit", commit)
    save(out / "target.json", {**state, "queued": True})


def run(out, publish_changes):
    if (REBASE / "target.json").exists():
        print("A manual Servo rebase is in progress. Leaving it alone.")
        return
    base = git(ROOT, "rev-parse", "HEAD")
    if git(ROOT, "status", "--porcelain"):
        raise ValueError("Use a clean checkout for the nightly rebase")
    if publish_changes:
        if (git(ROOT, "remote", "get-url", "--push", "origin") != HISTORY or
                git(ROOT, "rev-parse", "origin/main") != base):
            raise ValueError(f"Publish only from origin/main of {HISTORY}")
    pins = git(ROOT, "rev-parse", "HEAD:servo/pins.json")
    state = target(out, pins)
    if not state:
        print("No new Servo revision to try.")
        return
    if "commit" not in state:
        revisions = {name: state[name] for name in BRANCHES}
        print(f"Moving Servo {PINS['servo'][:10]} to {state['servo'][:10]}.", flush=True)
        targets = crate_targets(out / "drift", state["servo"])
        with model_server(out, int(os.environ.get("MUSE_PORT", 8765))) as (url, start):
            drift, urls = resolve_all(out, revisions, out / "rebase", chat=url, ensure_server=start,
                                      model=os.environ.get("MUSE_MODEL", "glimmer_1_5"), targets=targets)
        if (drift["series"]["stages"] != len(PINS["patches"]) or drift["crates"] or
                drift["upstream"]["servo"] != state["servo"]):
            raise ValueError("The series is incomplete or on the wrong revision")
        save(out / "drift/drift.json", drift)
        (out / "drift/affected.txt").write_text("".join(url + "\n" for url in urls))
        resolved = [row["name"] for row in drift["stages"] if row["result"] == "resolved"]
        series = out / "drift/series"
        report = validate(out / "validation", series, urls, resolved)
        state["title"] = f"Move the series to Servo {state['servo'][:10]}"
        state["commit"] = candidate(out, base, series, report, state["title"])
        save(out / "target.json", state)
    print(f"Validated {state['commit']}.", flush=True)
    if publish_changes:
        git(ROOT, "fetch", "-q", "origin", "main")
        if (git(ROOT, "rev-parse", "origin/main:servo/pins.json") != pins or
                git(ROOT, "ls-tree", "origin/main", "servo/rebase/target.json")):
            raise ValueError("main changed the series or started a manual rebase. Retry on new main")
        publish(out, state)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true", help="push the upgrade PR and request auto-merge")
    args = parser.parse_args()
    out = ROOT / ".runs/servo-rebase"
    out.mkdir(parents=True, exist_ok=True)
    with (out / "lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error(f"Another run is using {out}")
        run(out, args.publish)


if __name__ == "__main__":
    main()
