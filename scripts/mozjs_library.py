"""Build the SpiderMonkey library for all of our patches, and record the published one.

The workflow mozjs-library.yml builds and publishes it. See servo/notes/spidermonkey.md."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from urllib.request import urlopen

from replay_servo import CRATES, locked_crate
from servo_score import DATA, PINS, REBASES, archived_pins
from setup import checkout, git

RELEASES = "https://github.com/jonathanKingston/browser-engine-experiments/releases/download"
RECORD = DATA / "mozjs-library.json"
SYSTEM = "x86_64-Linux"
ARCHIVE = "libmozjs-x86_64-unknown-linux-gnu.tar.gz"
# The features that Servo's default build turns on.
FEATURES = "intl,jit,libz-sys"


def patches(pins=PINS, data=DATA):
    """Return the pinned revision, and each patch with the tree it leads to. The landed ones come first."""
    revision, tree, found = pins.get("mozjs"), None, []
    for stage in pins["patches"]:
        if file := stage["files"].get("mozjs"):
            tree = stage["trees"]["mozjs"]
            found.append((data / file, tree))
    waiting = {}
    for path in sorted(data.glob("pending/*/mozjs.patch")):
        entry = json.loads((path.parent / "stage.json").read_text())
        revision = revision or entry.get("sources", {}).get("mozjs")
        before = entry["before"].get("mozjs")
        if before in waiting:
            raise ValueError(f"{path.parent.name} and {waiting[before][0].parent.name} patch the same source")
        waiting[before] = path, entry["trees"]["mozjs"]
    while tree in waiting:
        path, tree = waiting.pop(tree)
        found.append((path, tree))
    # A rebase keeps pending measurements at the source trees they were made on.
    # Only a chain rooted at a known archived tip can be left out of this build.
    for move in reversed(REBASES):
        if not waiting:
            break
        old = archived_pins(move)
        if old.get("mozjs") == revision:
            continue
        prior = old["patches"][-1]["trees"].get("mozjs")
        while prior and prior in waiting:
            path, prior = waiting.pop(prior)
            print(f"{path.parent.name} still needs refitting to the new SpiderMonkey pin", file=sys.stderr)
    if waiting:
        raise ValueError(f"Not based on the other patches: {', '.join(p.parent.name for p, _ in waiting.values())}")
    if not found or not revision:
        raise ValueError("No patch for SpiderMonkey")
    return revision, found


def tag(tree):
    return f"spidermonkey-{locked_crate('mozjs').version.split('-')[0]}-{tree[:12]}"


def prepare(out, revision, found):
    out.parent.mkdir(parents=True, exist_ok=True)
    checkout(out, CRATES["mozjs"].repo, revision)
    for path, tree in found:
        git(out, "apply", "--index", "--whitespace=error-all", path.resolve())
        if git(out, "write-tree") != tree:
            raise ValueError(f"Wrong tree after {path}")


def build(out):
    if f"{platform.machine()}-{platform.system()}" != SYSTEM:
        raise ValueError(f"The library is only for {SYSTEM}")
    target = out / "target"
    env = dict(os.environ, MOZJS_FROM_SOURCE="1", MOZJS_CREATE_ARCHIVE="1", CARGO_TARGET_DIR=str(target))
    subprocess.run(["cargo", "build", "--release", "-p", "mozjs_sys",
                    "--no-default-features", "--features", FEATURES], cwd=out, env=env, check=True)
    return target / ARCHIVE


def record(tree, path=RECORD):
    """Pin the published library, so that a build notices if the file ever changes."""
    url = f"{RELEASES}/{tag(tree)}/{ARCHIVE}"
    with urlopen(url) as response:
        sha256 = hashlib.sha256(response.read()).hexdigest()
    path.write_text(json.dumps({"tree": tree, "system": SYSTEM, "url": url, "sha256": sha256}, indent=2) + "\n")
    print(sha256)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--tag", action="store_true", help="print the name of the release for the patches")
    action.add_argument("--build", type=Path, metavar="DIR", help="build the library in this new directory")
    action.add_argument("--record", action="store_true",
                        help="download the published library, and write its hash to servo/mozjs-library.json")
    parser.add_argument("--save", type=Path, help="copy the built library to this directory")
    args = parser.parse_args()
    revision, found = patches()
    tree = found[-1][1]
    if args.tag:
        print(tag(tree))
    elif args.record:
        record(tree)
    else:
        out = args.build.resolve()
        prepare(out, revision, found)
        archive = build(out)
        if args.save:
            args.save.mkdir(parents=True, exist_ok=True)
            archive = shutil.copy2(archive, args.save)
        print(hashlib.sha256(Path(archive).read_bytes()).hexdigest(), archive)


if __name__ == "__main__":
    main()
