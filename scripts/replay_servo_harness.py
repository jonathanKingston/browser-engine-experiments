"""Replay an optional WPT runner or server patch on a dedicated pinned WPT checkout."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from replay_servo import verify
from setup import ROOT, WPT, check_wpt, checkout, git

DATA = ROOT / "servo/harness"
MANIFESTS = {"servoprocess": "pins.json", "h2flow": "h2flow.json",
             "releaseactions": "releaseactions.json",
             "reftestactions": "reftestactions.json",
             "unhandledrejections": "unhandledrejections.json"}
TESTS = {"servoprocess": "run_lifecycle.py", "h2flow": "run_h2flow.py",
         "releaseactions": "run_releaseactions.py", "reftestactions": "run_releaseactions.py"}


def manifest(name="servoprocess"):
    pins = json.loads((DATA / MANIFESTS[name]).read_text())
    patch = DATA / pins["patch"]
    if hashlib.sha256(patch.read_bytes()).hexdigest() != pins["patch_sha256"]:
        raise ValueError("Unexpected Servo harness patch hash")
    return pins


def prepare(out, source=None, through=None, name="servoprocess"):
    """Resume known staged trees without resetting or committing a checkout."""
    pins = manifest(name)
    through = through or name
    names = ("pristine", "base", name)
    end = names.index(through)
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        checkout(out, source or WPT, pins["wpt"])
    tree = git(out, "write-tree")
    known = [pins["trees"][name] for name in names]
    if tree not in known:
        raise ValueError(f"Unexpected staged WPT tree in {out}")
    start = known.index(tree)
    verify(out, pins["wpt"], tree)
    if start > end:
        raise ValueError("Use a new directory for an earlier harness stage")
    if start != end:
        # The base stage installs the same new unit tests without the fix.
        selection = []
        if through == "base":
            selection.append("--include=" + pins["tests"])
        elif start:
            selection.append("--exclude=" + pins["tests"])
        git(out, "apply", "--index", "--whitespace=error-all", *selection, DATA / pins["patch"])
    verify(out, pins["wpt"], pins["trees"][through])
    git(out, "diff", "--cached", "--check")
    if hashlib.sha256((out / pins["tests"]).read_bytes()).hexdigest() != pins["tests_sha256"]:
        raise ValueError("Unexpected Servo harness test hash")
    print("Verified harness", through, flush=True)
    return through


def check_harness(wpt, revision, name="servoprocess"):
    pins = manifest(name)
    if pins["wpt"] != revision:
        raise ValueError("Servo harness and engine use different WPT revisions")
    return check_wpt(wpt, revision, full=True, tree=pins["trees"][name])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="dedicated WPT checkout")
    parser.add_argument("--source", type=Path, help="fetch the pin from a local WPT clone")
    parser.add_argument("--harness", choices=MANIFESTS, default="servoprocess")
    parser.add_argument("--through", choices=("base", *MANIFESTS), help="default: the chosen harness")
    parser.add_argument("--test", action="store_true", help="run the patch's own tests")
    args = parser.parse_args()
    if args.through not in (None, "base", args.harness):
        parser.error(f"{args.through} is not a stage of {args.harness}")
    if args.test and args.harness not in TESTS:
        parser.error(f"The test of {args.harness} is a page. Run it with servo_wpt.py")
    out = args.out.resolve()
    prepare(out, args.source.resolve() if args.source else None, args.through, args.harness)
    if args.test:
        return subprocess.run([sys.executable, "-B", str(DATA / TESTS[args.harness]), str(out)]).returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
