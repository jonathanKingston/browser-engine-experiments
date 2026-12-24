#!/usr/bin/env python3
"""Check that a build paints an inline SVG however its xmlns attribute was set.

Takes a screenshot of the adjacent HTML file, and of a reference that draws the same squares
without SVG, and compares every pixel of each box.
"""

import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

PAGE = Path(__file__).resolve().with_suffix(".html")
ROOT = next((d for d in PAGE.parents if (d / "servo/pins.json").is_file()), Path.cwd())
sys.path.insert(0, str(ROOT / "scripts"))

from servo_pictures import decode  # noqa: E402

BOXES = ("parsed", "setAttribute", "setAttributeNS", "innerHTML", "cloneNode", "adoptNode",
         "importNode from XML", "removeAttribute", "outerHTML", "another namespace",
         "script finished")
SIZE = 40
GREEN, BLUE, WHITE = (0, 128, 0), (0, 0, 255), (255, 255, 255)


def screenshot(binary, page, path):
    subprocess.run([binary, "--headless", "--exit", "--temporary-storage", "--hard-fail",
                    "--window-size", "800x600", "--device-pixel-ratio", "1", "--output", path,
                    page.as_uri()], timeout=120, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    rows = decode(path.read_bytes())[2]
    return [[[tuple(row[3 * x:3 * x + 3]) for x in range(box * SIZE, (box + 1) * SIZE)]
             for row in rows[:SIZE]] for box in range(len(BOXES))]


def expected(box):
    if box == len(BOXES) - 1:
        return [[BLUE] * SIZE] * SIZE
    return [[GREEN if 10 <= x < 30 and 10 <= y < 30 else WHITE for x in range(SIZE)]
            for y in range(SIZE)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    binary = args.binary.resolve()
    with tempfile.TemporaryDirectory() as tmp:
        actual = screenshot(binary, PAGE, Path(tmp) / "page.png")
        reference = screenshot(binary, PAGE.with_name(PAGE.stem + "-ref.html"),
                               Path(tmp) / "reference.png")
    # A blank reference would match a blank page.
    if any(reference[box] != expected(box) for box in range(len(BOXES))):
        raise SystemExit("The reference is not painted as it should be")
    failures = 0
    for name, box, wanted in zip(BOXES, actual, reference):
        pixels = sum(a != b for row, other in zip(box, wanted) for a, b in zip(row, other))
        failures += pixels != 0
        print(f"{'FAIL' if pixels else 'PASS'} {name}: {pixels} pixels differ")
    if failures:
        raise SystemExit(f"{failures} of {len(BOXES)} boxes differ")


if __name__ == "__main__":
    main()
