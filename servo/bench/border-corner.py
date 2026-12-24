#!/usr/bin/env python3
"""Check that a build paints a border corner the same whatever it painted before it.

Uses the adjacent HTML file. Takes a screenshot of each case after several numbers of
other boxes, with a build from before the `borderpixelcentres` stage and with one that
has it. With the newer build a corner that is shown at the size it was drawn must not
depend on that number. No case may differ from the older build by more than one colour
level, and a case reached from script must match the same case loaded directly.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys
import tempfile

PAGE = Path(__file__).resolve().with_suffix(".html")
ROOT = next((d for d in PAGE.parents if (d / "servo/pins.json").is_file()), Path.cwd())
sys.path.insert(0, str(ROOT / "scripts"))

from servo_pictures import compare, decode  # noqa: E402

UNSCALED = ("plain", "colours", "rounded", "narrow", "dashed", "dotted", "double", "groove",
            "outset", "moved", "movedhalf", "doubled", "faded", "overlap", "wide", "scrolled",
            "large", "none")
# Smooth sampling of a stretched or turned copy still depends on where the copy is kept.
SCALED = ("scaled", "turned", "tilted", "huge")
FILLS = (0, 1, 2, 5, 13, 21, 28)
CHANGES = (("scaled", "plain"), ("plain", "scaled"), ("turned", "plain"), ("plain", "turned"),
           ("rounded", "plain"), ("plain", "rounded"), ("doubled", "plain"), ("none", "plain"),
           ("plain", "none"), ("scrolled", "plain"), ("wide", "narrow"), ("huge", "plain"))
# The other boxes are to the right of this part of the picture.
WIDTH = 400


def screenshot(binary, url, path):
    command = [binary, "--headless", "--exit", "--temporary-storage", "--hard-fail",
               "--window-size", "800x600", "--device-pixel-ratio", "1", "--output", path, url]
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        env = dict(os.environ, TMPDIR=tmp)
        for key in ("XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_RUNTIME_DIR"):
            env[key] = str(Path(tmp) / key)
            os.mkdir(env[key], 0o700)
        subprocess.run(command, cwd=binary.parents[2], env=env, timeout=120, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path, help="a build without the stage")
    parser.add_argument("after", type=Path, help="a build with it")
    parser.add_argument("--out", type=Path, required=True, help="new directory for the screenshots")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    before, after, out = args.before.resolve(), args.after.resolve(), args.out.resolve()
    out.mkdir(parents=True)

    page = PAGE.as_uri()
    jobs = {}
    for case in UNSCALED + SCALED:
        for fill in FILLS:
            jobs[f"before-{case}-{fill}"] = before, f"{page}?case={case}&fill={fill}"
            jobs[f"after-{case}-{fill}"] = after, f"{page}?case={case}&fill={fill}"
    for first, case in CHANGES:
        jobs[f"after-{first}-to-{case}"] = after, f"{page}?from={first}&case={case}&fill=5"
    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(lambda item: screenshot(*item[1], out / (item[0] + ".png")), jobs.items()))

    pictures = {}

    def differing(a, b):
        for name in (a, b):
            if name not in pictures:
                width, height, rows = decode((out / (name + ".png")).read_bytes())
                pictures[name] = WIDTH, height, [row[:3 * WIDTH] for row in rows]
        summary = compare(pictures[a], pictures[b])[0]
        return summary["pixels"], summary["largest"]

    failures = []
    print(f"{'case':10} {'before varies':>14} {'after varies':>13} {'after, before':>14} {'largest':>8}")
    for case in UNSCALED + SCALED:
        was = max(differing(f"before-{case}-{fill}", f"before-{case}-0")[0] for fill in FILLS)
        now = max(differing(f"after-{case}-{fill}", f"after-{case}-0")[0] for fill in FILLS)
        changed = [differing(f"after-{case}-{fill}", f"before-{case}-{fill}") for fill in FILLS]
        pixels, largest = max(pixels for pixels, _ in changed), max(largest for _, largest in changed)
        print(f"{case:10} {was:14} {now:13} {pixels:14} {largest:8}")
        if case in UNSCALED and now:
            failures.append(f"{case} depends on what was painted before it, in {now} pixels")
        if largest > 1:
            failures.append(f"{case} differs from the older build by {largest} levels")
    for first, case in CHANGES:
        changed = differing(f"after-{first}-to-{case}", f"after-{case}-5")[0]
        print(f"{first} to {case}: {changed}")
        if changed:
            failures.append(f"{case} reached from {first} differs from a direct load in {changed} pixels")
    if failures:
        raise SystemExit("\n".join(failures))
    print("Every case is as expected.")


if __name__ == "__main__":
    main()
