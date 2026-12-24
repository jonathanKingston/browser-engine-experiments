"""Compare root-filter tiles or check the two root-table-background swatches.

Save a viewport screenshot after the frames have loaded, at 800 by 600 CSS
pixels with device scale 1 and no browser chrome. Run with one PNG for the
table example, or two PNGs of the same filter page to compare all 16 tiles.
root-filter-edges.chromium.png and root-filter-group.chromium.png beside this
file are such screenshots from headless Chromium 159, to compare a build with.
Requires Pillow, available in the WPT environment.
"""

import argparse

from PIL import Image, ImageChops


def pixels(path):
    with Image.open(path) as image:
        if image.size != (800, 600):
            raise ValueError(f"Expected an 800 by 600 screenshot, got {image.size}")
        return image.convert("RGB")


def compare(actual, expected, columns, rows):
    differences = ImageChops.difference(actual, expected)
    failures = []
    for y in range(rows):
        for x in range(columns):
            box = (x * 128, y * 96, (x + 1) * 128, (y + 1) * 96)
            maximum = max(high for low, high in differences.crop(box).getextrema())
            if maximum > 1:
                failures.append((1 + y * columns + x, maximum))
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("screenshot")
    parser.add_argument("reference", nargs="?")
    args = parser.parse_args()
    actual = pixels(args.screenshot)
    if args.reference:
        failures = compare(actual, pixels(args.reference), 4, 4)
    else:
        # A half-red background at 80% opacity over white.
        expected = Image.new("RGB", actual.size, (255, 153, 153))
        failures = compare(actual, expected, 2, 1)
    if failures:
        raise SystemExit(f"Tile and largest channel difference: {failures}")
    print("All tiles match within one RGB channel level.")


if __name__ == "__main__":
    main()
