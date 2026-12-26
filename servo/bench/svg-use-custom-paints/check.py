"""Compare SVG use paints with an independent HTML reference. Requires Pillow."""

import argparse
import base64
import json
from pathlib import Path
import sys
import tempfile
import time

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scripts"))
import servo_browser
from replay_servo import process_flags


def changed_pixels(left, right):
    r, g, b = ImageChops.difference(left, right).split()
    return sum(ImageChops.lighter(ImageChops.lighter(r, g), b).histogram()[1:])


def sample(image, rows):
    return [["#%02x%02x%02x" % image.getpixel((x, 16 + 32 * row))
             for x in (30, 90)] for row in range(rows)]


def check(browser, out):
    def capture(name):
        # Allow the class change to reach paint. The automatic case also uses reftest-wait.
        time.sleep(0.5)
        path = out / (name + ".png")
        path.write_bytes(base64.b64decode(browser.call("GET", "/screenshot")))
        return Image.open(path).convert("RGB")

    def visit(name, file, fragment=""):
        browser.call("POST", "/url", {"url": (HERE / file).as_uri() + fragment})
        return capture(name)

    def update(name):
        browser.run("window.recolor(); return true;")
        return capture(name)

    page = "svg-use-custom-paints.html"
    reference = visit("reference", "svg-use-custom-paints-ref.html")
    initial = visit("initial", page, "#manual")
    updated = update("updated")
    automatic = visit("automatic", page)
    browser.call("POST", "/url", {"url": "about:blank"})
    fresh = visit("fresh", page, "#fresh")
    edges = visit("edges", "paint-edges.html")
    changed = update("edges-updated")
    fixed = [["#ff8800"] * 2, ["#000000"] * 2, ["#cc3300"] * 2]
    return {
        "initial": sample(initial, 3) == [
            ["#841015", "#ad2400"], ["#5a238a", "#3bc3ed"], ["#111111", "#cccccc"]
        ],
        "updated": changed_pixels(updated, reference) == 0,
        "automatic": changed_pixels(automatic, reference) == 0,
        "fresh": changed_pixels(fresh, reference) == 0,
        "stroke and fill": sample(edges, 4) == [["#006600"] * 2, *fixed],
        "stroke and fill after change": sample(changed, 4) == [["#2255cc"] * 2, *fixed],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("servo", type=Path)
    parser.add_argument("out", type=Path, help="new output directory")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    servo_browser.WINDOW = (720, 600)
    binary = args.servo.resolve()
    with tempfile.TemporaryDirectory() as home:
        flags = [*process_flags(binary), "--device-pixel-ratio=1", "--hard-fail",
                 "--config-dir", str(Path(home) / "profile")]
        env = {"HOME": home, "LIBGL_ALWAYS_SOFTWARE": "1", "TZ": "UTC"}
        if sys.platform.startswith("linux"):
            env["XDG_RUNTIME_DIR"] = home
        with servo_browser.Browser(binary, args=flags, log=args.out / "browser.log", env=env) as browser:
            results = check(browser, args.out)
    print(json.dumps(results))
    (args.out / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
