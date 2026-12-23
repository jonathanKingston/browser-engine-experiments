"""Test components/webrtc on libwebrtc, for each stack of pending entries that changes it."""
import argparse
import os
from pathlib import Path
import re
import subprocess

from land_servo import pending
from replay_servo import CRATES, local_sources
from servo_pending import PENDING, metadata
from servo_score import DATA, PINS
from setup import git

# The crate and the parts of the media code that it uses.
TOUCHES = re.compile(r"^diff --git a/components/(webrtc|media/(webrtc|streams))/", re.MULTILINE)
# The feature does not compile before this entry. It needs no mention once it has landed.
BACKEND = "rtclibtransports"


def touches_webrtc(patch):
    return patch.name.endswith(".patch") and bool(TOUCHES.search(patch.read_text()))


def load_parents():
    """Map every pending entry to the ones it builds on."""
    parents = {}
    for directory in (DATA / PENDING).iterdir():
        entry = metadata(directory)
        parents[directory.name] = {entry["after"], entry.get("lands_after", entry["after"])}
    return parents


def ancestors(name, parents):
    """Include the entry itself, and leave out landed stages."""
    found, queue = set(), [name]
    while queue:
        name = queue.pop()
        if name in parents and name not in found:
            found.add(name)
            queue.extend(parents[name])
    return found


def stacks(parents, touching, changed=None):
    """Return the last entry of each stack, or of those with a changed entry.

    Entries from different stacks can conflict until they are rebased, so test them apart.
    """
    above = {name: ancestors(name, parents) for name in touching}
    tips = [name for name in touching
            if not any(name in above[other] for other in touching if other != name)]
    return sorted(name for name in tips if changed is None or above[name] & changed)


def choose(commit=None):
    """List the entries to apply for each run. An empty list is the end of the series."""
    parents = load_parents()
    touching = [name for name in parents
                if any(map(touches_webrtc, (DATA / PENDING / name).iterdir()))]
    backend = [BACKEND] if BACKEND in parents else []
    if commit is None:
        return [[name, *backend] for name in stacks(parents, touching)] or [backend]
    paths = git(DATA.parent, "diff", "--name-only", "--no-renames", "--diff-filter=d", commit, "HEAD",
                "--", "servo/pending", "servo/patches").splitlines()
    paths = [path for path in map(Path, paths) if touches_webrtc(DATA.parent / path)]
    changed = {path.parent.name for path in paths if path.parts[1] == PENDING}
    runs = [[name, *backend] for name in stacks(parents, touching, changed)]
    if any(path.parts[1] != PENDING for path in paths):
        runs.append(backend)
    return runs


def materialize(out, trees):
    """Write the trees to worktrees, because the replay only resumes from landed stages."""
    root = out / "webrtc"
    for repo, tree in trees.items():
        path = root / repo
        if not path.exists():
            git(out / repo, "worktree", "add", "--detach", "--no-checkout", path, "HEAD")
        git(path, "read-tree", "--reset", "-u", tree)
    return root


def test(out, names):
    entries, stages = pending(out, names)
    print("Testing the series with", *([entry["name"] for entry in entries] or ["no entries"]), flush=True)
    trees = (stages or PINS["patches"])[-1]["trees"]
    root = materialize(out, trees)
    env = dict(os.environ, CARGO_INCREMENTAL="0", CARGO_PROFILE_DEV_DEBUG="0",
               CARGO_TARGET_DIR=str(out / "webrtc-target"))
    with local_sources(root, [key for key in CRATES if key in trees]) as config:
        subprocess.run(["cargo", "test", "-p", "servo-webrtc", "--features", "libwebrtc",
                        "--locked", "--config", config], check=True, cwd=root / "servo", env=env)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--out", type=Path, help="replay directory")
    action.add_argument("--list", action="store_true", help="only print the stacks to test")
    parser.add_argument("--changed-since", metavar="COMMIT",
                        help="only test stacks with a patch that changed since this commit")
    args = parser.parse_args()
    runs = choose(args.changed_since)
    if args.list:
        for names in runs:
            print(*(names or ["the end of the series"]))
        return
    if not runs:
        print("No patch for components/webrtc changed")
        return
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    for names in runs:
        test(out, names)


if __name__ == "__main__":
    main()
