"""Check that lists, counters and quotes are the same after changes from script as in a fresh page.

`list-changes.html` builds lists of several kinds, a counter on paragraphs and nested quotes. It
inserts, removes and moves items, changes `start`, `value`, `display` and the counter properties,
and lays the page out after each change. At the end it prints the rectangle of every element and
the document as markup. This loads that markup in a second page, which lays it out once, and
compares the rectangles and the two screenshots. Run it from the repository root:

    python3 servo/bench/list-changes.py --binary BUILD --out .runs/list-changes

Requires Pillow, available in the WPT environment.
"""
import argparse
from pathlib import Path
import subprocess
import sys
import urllib.parse

from PIL import Image, ImageChops

PAGE = Path(__file__).with_name("list-changes.html")
RECTANGLES = """<script>
var all = document.querySelectorAll("*"), out = [];
for (var i = 0; i < all.length - 1; i++) {
  var r = all[i].getBoundingClientRect();
  out.push(all[i].tagName + ":" + Math.round(r.left * 8) + "," + Math.round(r.top * 8) + "," +
           Math.round(r.width * 8) + "," + Math.round(r.height * 8));
}
console.log("GEOM " + out.join(" "));
</script>"""


def load(binary, page, picture):
    """Return the lines that the page logged."""
    result = subprocess.run(
        [binary, "--headless", "-x", "--enable-experimental-web-platform-features",
         "--window-size", "1024x740", "-o", str(picture), str(page)],
        capture_output=True, text=True, timeout=180)
    return (result.stdout + result.stderr).splitlines()


def logged(lines, prefix):
    found = [line[len(prefix):] for line in lines if line.startswith(prefix)]
    if len(found) != 1:
        sys.exit(f"expected one {prefix.strip()} line, found {len(found)}")
    return found[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--binary", required=True)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    changed = load(args.binary, PAGE.resolve(), args.out / "changed.png")
    errors = [line for line in changed if line.startswith("ERR ")]
    fresh_page = args.out / "fresh.html"
    fresh_page.write_text(urllib.parse.unquote(logged(changed, "DOM ")) + RECTANGLES)
    fresh = load(args.binary, fresh_page.resolve(), args.out / "fresh.png")

    before, after = logged(changed, "GEOM ").split(), logged(fresh, "GEOM ").split()
    differing = [pair for pair in zip(before, after) if pair[0] != pair[1]]
    pictures = [Image.open(args.out / name).convert("RGB") for name in ("changed.png", "fresh.png")]
    box = ImageChops.difference(*pictures).getbbox() if pictures[0].size == pictures[1].size else "size"
    print(f"{len(before)} elements after the changes, {len(after)} in the fresh page, "
          f"{len(differing)} with another rectangle; pictures differ in {box}; "
          f"{len(errors)} script errors")
    for pair in differing[:10]:
        print("  ", *pair)
    if errors or differing or len(before) != len(after) or box:
        sys.exit(1)


if __name__ == "__main__":
    main()
