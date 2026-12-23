"""Test components/webrtc on libwebrtc, with a pending entry and the ones it builds on."""
import argparse
import os
from pathlib import Path
import subprocess

from land_servo import pending
from replay_servo import CRATES, local_sources
from setup import git


def materialize(out, trees):
    """Write the trees to worktrees, because the replay only resumes from landed stages."""
    root = out / "webrtc"
    for repo, tree in trees.items():
        path = root / repo
        if not path.exists():
            git(out / repo, "worktree", "add", "--detach", "--no-checkout", path, "HEAD")
        git(path, "read-tree", "--reset", "-u", tree)
    return root


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", metavar="NAME", help="last pending entry to apply")
    parser.add_argument("--out", type=Path, required=True, help="replay directory")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    _, stages = pending(out, [args.name])
    trees = stages[-1]["trees"]
    root = materialize(out, trees)
    env = dict(os.environ, CARGO_INCREMENTAL="0", CARGO_PROFILE_DEV_DEBUG="0",
               CARGO_TARGET_DIR=str(out / "webrtc-target"))
    with local_sources(root, [key for key in CRATES if key in trees]) as config:
        subprocess.run(["cargo", "test", "-p", "servo-webrtc", "--features", "libwebrtc",
                        "--timings", "--locked", "--config", config],
                       check=True, cwd=root / "servo", env=env)


if __name__ == "__main__":
    main()
