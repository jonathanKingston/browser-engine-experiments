#!/usr/bin/env python3
"""Check which images a build samples without interpolation, using the adjacent HTML file.

Takes a screenshot of each case with a build from before the `unscaledimages` stage and
with one that has it. The newer build must paint a scaled or turned image exactly as the
older one does, and not as it paints the image with `image-rendering: pixelated`. Any other
case must match either the older build or its own pixelated picture. With the preference
off every case must match the older build, and a case reached from script must match the
same case loaded directly. The page reduced from Acid2, tile-sampling.html, must match its
pixelated picture.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys
import tempfile

PAGE = Path(__file__).resolve().with_suffix(".html")
REDUCED = PAGE.with_name("tile-sampling.html")
ROOT = next((d for d in PAGE.parents if (d / "servo/pins.json").is_file()), Path.cwd())
sys.path.insert(0, str(ROOT / "scripts"))

from servo_pictures import compare, decode  # noqa: E402

PREFERENCE = "gfx_unscaled_images_nearest_enabled"
UNSCALED = ("plain", "fixed", "odd", "big", "once", "one", "moved", "faded", "rounded", "spaced",
            "natural", "tall", "scrolled", "huge", "nearly", "half", "movedhalf", "scrolledhalf",
            "none")
SCALED = ("wider", "larger", "doubled", "halved", "stretched", "scaled", "scaledtwice", "turned",
          "tilted", "gaps", "fitted", "resized")
CHANGES = (("larger", "plain"), ("plain", "larger"), ("half", "plain"), ("plain", "half"),
           ("scaled", "plain"), ("plain", "scaled"), ("turned", "plain"), ("plain", "turned"),
           ("scrolledhalf", "plain"), ("tall", "scrolled"), ("plain", "fixed"), ("one", "big"),
           ("big", "one"), ("none", "plain"), ("plain", "none"))


def screenshot(binary, url, path, preferences=()):
    command = [binary, "--headless", "--exit", "--temporary-storage", "--hard-fail",
               "--window-size", "800x600", "--device-pixel-ratio", "1", "--output", path,
               *(f"--pref={preference}" for preference in preferences), url]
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
        jobs[f"before-{case}"] = (before, f"{page}?case={case}")
        jobs[f"after-{case}"] = (after, f"{page}?case={case}")
        jobs[f"pixelated-{case}"] = (after, f"{page}?case={case}&pixelated")
        jobs[f"off-{case}"] = (after, f"{page}?case={case}", [PREFERENCE + "=false"])
    for first, case in CHANGES:
        jobs[f"after-{first}-to-{case}"] = (after, f"{page}?from={first}&case={case}")
    for name, binary, query in (("before", before, ""), ("after", after, ""),
                                ("pixelated", after, "?pixelated")):
        jobs[f"{name}-{REDUCED.stem}"] = (binary, REDUCED.as_uri() + query)
    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(lambda item: screenshot(item[1][0], item[1][1], out / (item[0] + ".png"), *item[1][2:]),
                      jobs.items()))

    pictures = {}

    def differing(a, b):
        for name in (a, b):
            if name not in pictures:
                pictures[name] = decode((out / (name + ".png")).read_bytes())
        return compare(pictures[a], pictures[b])[0]["pixels"]

    failures = []
    print(f"{'case':13} {'after, before':>14} {'after, pixelated':>17} {'off, before':>12}")
    for case in UNSCALED + SCALED:
        same = differing(f"after-{case}", f"before-{case}")
        exact = differing(f"after-{case}", f"pixelated-{case}")
        off = differing(f"off-{case}", f"before-{case}")
        print(f"{case:13} {same:14} {exact:17} {off:12}")
        if case in SCALED and same:
            failures.append(f"{case} is scaled or turned and changed in {same} pixels")
        elif case in SCALED and not exact:
            failures.append(f"{case} is scaled or turned and is not smooth")
        elif same and exact:
            failures.append(f"{case} matches neither the older build nor its pixelated picture")
        if off:
            failures.append(f"{case} differs from the older build in {off} pixels with the preference off")
    for first, case in CHANGES:
        changed = differing(f"after-{first}-to-{case}", f"after-{case}")
        print(f"{first} to {case}: {changed}")
        if changed:
            failures.append(f"{case} reached from {first} differs from a direct load in {changed} pixels")
    was = differing(f"before-{REDUCED.stem}", f"pixelated-{REDUCED.stem}")
    now = differing(f"after-{REDUCED.stem}", f"pixelated-{REDUCED.stem}")
    print(f"{REDUCED.name}: {was} pixels off before, {now} after")
    if now:
        failures.append(f"{REDUCED.name} differs from its pixelated picture in {now} pixels")
    if failures:
        raise SystemExit("\n".join(failures))
    print("Every case is as expected.")


if __name__ == "__main__":
    main()
