"""Check the Servo PR jobs against the live merge ref, also just before merging.

From a checkout of refs/pull/N/merge with both parents available, run:
python3 -I .github/ci/servo_preview.py OWNER/REPO N EXPECTED_HEAD BASE_BRANCH
This reads public Git refs and the GitHub CLI's read-only Actions and Git APIs.
"""
import argparse
import json
import re
import subprocess
import sys


PATHS = ("servo", "scripts", "tests", ".github/workflows/servo.yml")
SHA = r"[0-9a-f]{40}"
DISCOVER = "Run python3 -m unittest discover -s tests"
REQUIRED = {
    "verify": "Apply the series to clean checkouts",
    "previous": "Apply the original series to the original Servo pin",
    "dashboard": "Run python3 scripts/servo_dashboard.py --out .runs/servo-dashboard",
}


def read(*command):
    return subprocess.check_output(command, text=True, timeout=60).strip()


def succeeded(item):
    return item["status"] == "completed" and item["conclusion"] == "success"


def successful_attempt(run, head):
    if run is None:
        return None
    if (run["path"] != PATHS[-1] or run["event"] != "pull_request" or
            run["head_sha"] != head or not succeeded(run)):
        raise ValueError("Servo checks did not succeed on the expected head")
    return run["id"], run["run_attempt"]


def checkout(run, jobs, number, head):
    """Require one successful checkout receipt per job on this same attempt."""
    run_id, attempt = successful_attempt(run, head)
    if sorted(job["name"] for job in jobs) != sorted(REQUIRED):
        raise ValueError("Missing or unexpected Servo PR jobs")
    commits = set()
    for job in jobs:
        role = job["name"]
        if (job["head_sha"] != head or job["run_id"] != run_id or
                job["run_attempt"] != attempt or not succeeded(job)):
            raise ValueError(f"{role} did not pass on the expected run and attempt")
        steps = job["steps"]
        receipts = [step for step in steps if step["name"].startswith("PR ")]
        if len(receipts) != 1 or not succeeded(receipts[0]):
            raise ValueError(f"Missing successful checkout in {role}")
        match = re.fullmatch(rf"PR {number} checkout ({SHA})", receipts[0]["name"])
        if not match:
            raise ValueError(f"Wrong checkout receipt in {role}")
        commits.add(match[1])
        for task in (REQUIRED[role], DISCOVER):
            found = [s for s in steps if s["name"] == task]
            if task == DISCOVER and role != "previous":
                if found:
                    raise ValueError("Unexpected duplicate Python discovery")
            elif len(found) != 1 or not succeeded(found[0]) or found[0]["number"] <= receipts[0]["number"]:
                raise ValueError(f"{role} did not complete {task} after checkout")
    if len(commits) != 1:
        raise ValueError("Servo jobs tested different checkouts")
    return commits.pop()


def check(repo, number, head, base):
    if not re.fullmatch(SHA, head) or number <= 0:
        raise ValueError("Expected a PR number and full head SHA")

    def api(path):
        return json.loads(read("gh", "api", f"repos/{repo}/{path}"))

    def page(path, key):
        result = api(path)
        if result["total_count"] != len(result[key]):
            raise ValueError(f"Incomplete {key} listing")
        return result[key]

    def latest_servo():
        runs = page(f"actions/runs?head_sha={head}&event=pull_request&per_page=100", "workflow_runs")
        return max((r for r in runs if r["path"] == PATHS[-1]), key=lambda r: r["run_number"], default=None)

    # Compare the actual two parents, in order. A refreshed synthetic commit
    # can have a different timestamp while representing the same integration.
    merge, parent, tip, tree = read("git", "rev-parse", "HEAD", "HEAD^@", "HEAD^{tree}").split()
    if tip != head:
        raise ValueError("Local preview is for a different PR head")
    changed = read("git", "diff-tree", "-r", "--no-renames", "--name-only", parent, merge, "--", *PATHS)
    run = latest_servo()
    if run is not None:
        attempt = f"actions/runs/{run['id']}/attempts/{run['run_attempt']}"
        jobs = page(f"{attempt}/jobs?per_page=100", "jobs")
        tested = checkout(run, jobs, number, head)
        commit = api(f"git/commits/{tested}")
        if (commit["sha"] != tested or [p["sha"] for p in commit["parents"]] != [parent, head]
                or commit["tree"]["sha"] != tree):
            raise ValueError("Servo tested different parents or tree. Refresh the PR on its intended base.")
        print(f"Servo run {run['id']}, attempt {run['run_attempt']}, checkout {tested}")
    elif changed:
        raise ValueError("Servo changes require completed PR jobs")
    else:
        print("No Servo paths changed")

    # Read the public refs together, after the checks. A stale event or a
    # missing/conflicted preview must not authorize the old integration.
    expected = {f"refs/heads/{base}": parent, f"refs/pull/{number}/head": head,
                f"refs/pull/{number}/merge": merge}
    # A rerun can start while we check the jobs and their checkout.
    if successful_attempt(latest_servo(), head) != successful_attempt(run, head):
        raise ValueError("The latest Servo run or attempt changed. Check again.")
    refs = read("git", "ls-remote", "--refs", f"https://github.com/{repo}.git", *expected)
    if {ref: sha for sha, ref in (line.split() for line in refs.splitlines())} != expected:
        raise ValueError("The base, head or merge ref changed. Check the live preview again.")
    print(f"PR {number} base {parent} head {head} tree {tree} preview {merge}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo")
    parser.add_argument("number", type=int)
    parser.add_argument("head")
    parser.add_argument("base")
    try:
        check(**vars(parser.parse_args()))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        sys.exit(f"Cannot confirm the Servo integration. {error}")
