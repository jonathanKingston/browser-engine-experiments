"""Check that the SVG `use` element paints what it refers to, from `href` and `xlink:href`.

Each case is a cell of 80 by 80 pixels with one inline SVG. This writes three pages of them:

    test       the markup of each case, then its changes from script
    fresh      the markup that those changes lead to, with no script
    reference  the expected shapes written out, with no `use` element

It loads each in the build and saves a screenshot. In every cell, the three pictures must be
equal, the marker that every SVG draws directly must be blue, and the middle must have the
expected colour: green where the reference is drawn and white where nothing is. No cell may hold
red, which is what the wrong target draws. Two blank pages therefore fail. With --chromium, the
test and fresh pages are also loaded in headless Chromium with Playwright for Node.js and held to the same
checks, and --save-chromium keeps that picture of the test page. Run it from the repository root:

    python3 servo/bench/svg-use-paint.py --binary BUILD --out .runs/svg-use-paint

Requires Pillow, available in the WPT environment.
"""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import subprocess
import sys
import threading

from PIL import Image

CELL, COLUMNS = 80, 10
GREEN, RED, BLUE, WHITE = (0, 128, 0), (255, 0, 0), (0, 0, 255), (255, 255, 255)
SVG = '<svg width="80" height="80" xmlns:xlink="http://www.w3.org/1999/xlink">'
MARK = '<rect width="8" height="8" fill="blue"/>'


def box(colour="green", more=""):
    return f'<rect{more} x="10" y="10" width="60" height="60" fill="{colour}"/>'


def targets(i):
    """A separate SVG that holds the shapes a case refers to, before the SVG that uses them."""
    return (f'<svg width="0" height="0"><defs>{box("green", f" id=g{i}")}{box("red", f" id=r{i}")}'
            f'<rect id="s{i}" width="30" height="30" fill="green"/></defs></svg>')


# Each case has a name, the markup inside its cell, script that changes it, the markup that the
# script leads to, and whether the box is drawn in the end. `$` stands for the number of the case.
# The markup comes after `targets()`, unless it starts with `!`.
def case(name, markup, script="", fresh=None, drawn=True):
    return name, markup, script, markup if fresh is None else fresh, drawn


def use(attributes, more=""):
    return f"{SVG}{MARK}<use id=u$ {attributes} />{more}</svg>"


CASES = [
    case("href", use('href="#g$"')),
    case("xlink:href", use('xlink:href="#g$"')),
    case("both, href wins", use('href="#g$" xlink:href="#r$"')),
    case("both, in the other order", use('xlink:href="#r$" href="#g$"')),
    case("empty href wins", use('href="" xlink:href="#r$"'), drawn=False),
    case("href to a missing element wins", use('href="#none$" xlink:href="#r$"'), drawn=False),
    case("href in the same SVG", f"!{SVG}{MARK}<defs>{box('green', ' id=g$')}</defs><use href='#g$'/></svg>"),
    case("xlink:href in the same SVG", f"!{SVG}{MARK}<defs>{box('green', ' id=g$')}</defs><use xlink:href='#g$'/></svg>"),
    case("both in the same SVG",
         f"!{SVG}{MARK}<defs>{box('green', ' id=g$')}{box('red', ' id=r$')}</defs><use href='#g$' xlink:href='#r$'/></svg>"),
    case("href to a later SVG", f"!{use('href=#g$')}" + targets("$")),
    case("xlink:href to a later SVG", f"!{use('xlink:href=#g$')}" + targets("$")),
    case("xlink:href to a later element", f"!{SVG}{MARK}<use xlink:href='#g$'/><defs>{box('green', ' id=g$')}</defs></svg>"),
    case("xlink:href to a hidden SVG",
         f"!<svg style='display: none'>{box('green', ' id=g$')}</svg>{use('xlink:href=#g$')}"),
    case("no declared prefix", '<svg width="80" height="80">' + MARK + '<use xlink:href="#g$"/></svg>'),
    case("missing target, href", use('href="#none$"'), drawn=False),
    case("missing target, xlink:href", use('xlink:href="#none$"'), drawn=False),
    case("no reference", use(""), drawn=False),
    case("nested, xlink:href twice",
         f"!<svg width=0 height=0><defs>{box('green', ' id=g$')}<g id=n$><use xlink:href='#g$'/></g></defs></svg>"
         + use('xlink:href="#n$"')),
    case("nested, href then xlink:href",
         f"!<svg width=0 height=0><defs>{box('green', ' id=g$')}{box('red', ' id=r$')}"
         f"<g id=n$><use xlink:href='#g$'/></g></defs></svg>" + use('href="#n$" xlink:href="#r$"')),
    case("nested, xlink:href then both",
         f"!<svg width=0 height=0><defs>{box('green', ' id=g$')}{box('red', ' id=r$')}"
         f"<g id=n$><use href='#g$' xlink:href='#r$'/></g></defs></svg>" + use('xlink:href="#n$"')),
    case("nested three deep in the same SVG",
         f"!{SVG}{MARK}<defs>{box('green', ' id=g$')}<g id=n$><use xlink:href='#g$'/></g>"
         f"<g id=m$><use xlink:href='#n$'/></g></defs><use xlink:href='#m$'/></svg>"),
    case("symbol with a view box",
         f"!<svg width=0 height=0><symbol id=g$ viewBox='0 0 6 6'><rect width=6 height=6 fill=green /></symbol></svg>"
         + use('xlink:href="#g$" x="10" y="10" width="60" height="60"')),
    case("four placed copies",
         use('xlink:href="#s$" x="10" y="10"',
             '<use xlink:href="#s$" x="40" y="10"/><use xlink:href="#s$" transform="translate(10 40)"/>'
             '<use xlink:href="#s$" x="20" y="20" transform="translate(20 20)"/>')),
    case("a reference to itself", use('xlink:href="#u$"'), drawn=False),
    # Only the use element that would repeat one of its ancestors is in error.
    case("a cycle of two",
         f"!{SVG}{MARK}<defs><g id=a$><use xlink:href='#b$'/></g><g id=b$>{box()}<use xlink:href='#a$'/></g></defs>"
         "<use xlink:href='#a$'/></svg>"),
    case("a cycle of two in another SVG",
         f"!<svg width=0 height=0><defs><g id=a$><use xlink:href='#b$'/></g>"
         f"<g id=b$>{box()}<use xlink:href='#a$'/></g></defs></svg>" + use('xlink:href="#a$"')),
    case("a chain of forty",
         f"!<svg width=0 height=0><defs>{box('green', ' id=k$-0')}"
         + "".join(f"<g id=k$-{n + 1}><use xlink:href='#k$-{n}'/></g>" for n in range(40))
         + "</defs></svg>" + use('xlink:href="#k$-40"')),
    # Changes from script.
    case("set xlink:href", use(""), "u$.setAttributeNS(XLINK, 'xlink:href', '#g$')", use('xlink:href="#g$"')),
    case("set xlink:href with another prefix", use(""), "u$.setAttributeNS(XLINK, 'other:href', '#g$')",
         use('xlink:href="#g$"')),
    case("set href", use(""), "u$.setAttribute('href', '#g$')", use('href="#g$"')),
    case("change xlink:href", use('xlink:href="#r$"'), "u$.setAttributeNS(XLINK, 'href', '#g$')",
         use('xlink:href="#g$"')),
    case("change href", use('href="#r$"'), "u$.setAttribute('href', '#g$')", use('href="#g$"')),
    case("change href through baseVal", use('href="#r$"'), "u$.href.baseVal = '#g$'", use('href="#g$"')),
    case("change xlink:href through baseVal", use('xlink:href="#r$"'), "u$.href.baseVal = '#g$'",
         use('xlink:href="#g$"')),
    case("add href over xlink:href", use('xlink:href="#r$"'), "u$.setAttribute('href', '#g$')",
         use('xlink:href="#r$" href="#g$"')),
    case("remove href, leaving xlink:href", use('href="#r$" xlink:href="#g$"'), "u$.removeAttribute('href')",
         use('xlink:href="#g$"')),
    case("change the xlink:href that loses", use('href="#g$" xlink:href="#none$"'),
         "u$.setAttributeNS(XLINK, 'href', '#r$')", use('href="#g$" xlink:href="#r$"')),
    case("remove xlink:href", use('xlink:href="#r$"'), "u$.removeAttributeNS(XLINK, 'href')", use(""), drawn=False),
    case("remove href", use('href="#r$"'), "u$.removeAttribute('href')", use(""), drawn=False),
    case("xlink:href to a missing element", use('xlink:href="#r$"'), "u$.setAttributeNS(XLINK, 'href', '#none$')",
         use('xlink:href="#none$"'), drawn=False),
    case("an attribute named xlink:href in no namespace", use(""), "u$.setAttribute('xlink:href', '#r$')", use(""),
         drawn=False),
    case("add the use element", f"{SVG}{MARK}</svg>",
         "{ const u = document.createElementNS(SVGNS, 'use'); u.setAttributeNS(XLINK, 'xlink:href', '#g$');"
         " c$.querySelectorAll('svg')[1].append(u); }",
         f"{SVG}{MARK}<use xlink:href='#g$'/></svg>"),
    # Changes to the target, which is in another SVG.
    case("change the fill of the target",
         f"!<svg width=0 height=0><defs>{box('red', ' id=t$')}</defs></svg>" + use('xlink:href="#t$"'),
         "t$.setAttribute('fill', 'green')",
         f"!<svg width=0 height=0><defs>{box('green', ' id=t$')}</defs></svg>" + use('xlink:href="#t$"')),
    case("change the fill of the target, href",
         f"!<svg width=0 height=0><defs>{box('red', ' id=t$')}</defs></svg>" + use('href="#t$"'),
         "t$.setAttribute('fill', 'green')",
         f"!<svg width=0 height=0><defs>{box('green', ' id=t$')}</defs></svg>" + use('href="#t$"')),
    case("change the size of the target",
         f"!<svg width=0 height=0><defs><rect id=t$ x=10 y=10 width=80 height=5 fill=green /></defs></svg>"
         + use('xlink:href="#t$"'),
         "t$.setAttribute('width', 60); t$.setAttribute('height', 60)",
         f"!<svg width=0 height=0><defs>{box('green', ' id=t$')}</defs></svg>" + use('xlink:href="#t$"')),
    case("change a child of the target",
         f"!<svg width=0 height=0><defs><g id=t$>{box('red')}</g></defs></svg>" + use('xlink:href="#t$"'),
         "t$.firstChild.setAttribute('fill', 'green')",
         f"!<svg width=0 height=0><defs><g id=t$>{box('green')}</g></defs></svg>" + use('xlink:href="#t$"')),
    case("add a child to the target",
         f"!<svg width=0 height=0><defs><g id=t$></g></defs></svg>" + use('xlink:href="#t$"'),
         f"t$.innerHTML = '{box()}'",
         f"!<svg width=0 height=0><defs><g id=t$>{box('green')}</g></defs></svg>" + use('xlink:href="#t$"')),
    case("change the target of a nested use",
         f"!<svg width=0 height=0><defs>{box('green', ' id=g$')}{box('red', ' id=r$')}"
         f"<g id=n$><use id=i$ xlink:href='#r$'/></g></defs></svg>" + use('xlink:href="#n$"'),
         "i$.setAttributeNS(XLINK, 'href', '#g$')",
         f"!<svg width=0 height=0><defs>{box('green', ' id=g$')}{box('red', ' id=r$')}"
         f"<g id=n$><use id=i$ xlink:href='#g$'/></g></defs></svg>" + use('xlink:href="#n$"')),
    case("remove the target", use('xlink:href="#r$"'), "r$.remove()",
         f"!<svg width=0 height=0></svg>" + use('xlink:href="#r$"'), drawn=False),
    case("remove the SVG of the target", use('xlink:href="#r$"'), "r$.ownerSVGElement.remove()",
         "!" + use('xlink:href="#r$"'), drawn=False),
    case("add the target",
         "!<svg id=d$ width=0 height=0></svg>" + use('xlink:href="#t$"'),
         f"d$.innerHTML = '{box('green', ' id=t$')}'",
         f"!<svg width=0 height=0>{box('green', ' id=t$')}</svg>" + use('xlink:href="#t$"')),
    case("add the SVG of the target",
         "!" + use('xlink:href="#t$"'),
         f"c$.insertAdjacentHTML('afterbegin', '<svg width=0 height=0>{box('green', ' id=t$')}</svg>')",
         f"!<svg width=0 height=0>{box('green', ' id=t$')}</svg>" + use('xlink:href="#t$"')),
    case("give the target its name",
         f"!<svg width=0 height=0><defs>{box('green', ' id=x$')}</defs></svg>" + use('xlink:href="#t$"'),
         "x$.id = 't$'",
         f"!<svg width=0 height=0><defs>{box('green', ' id=t$')}</defs></svg>" + use('xlink:href="#t$"')),
    case("move the name to another element",
         f"!<svg width=0 height=0><defs>{box('red', ' id=t$')}{box('green', ' id=x$')}</defs></svg>"
         + use('xlink:href="#t$"'),
         "{ const old = t$; old.id = 'y$'; x$.id = 't$'; }",
         f"!<svg width=0 height=0><defs>{box('red', ' id=y$')}{box('green', ' id=t$')}</defs></svg>"
         + use('xlink:href="#t$"')),
    case("an earlier element takes the name",
         f"!<svg width=0 height=0><defs>{box('green', ' id=x$')}{box('red', ' id=t$')}</defs></svg>"
         + use('xlink:href="#t$"'),
         "x$.id = 't$'",
         f"!<svg width=0 height=0><defs>{box('green', ' id=t$')}{box('red', ' id=t$')}</defs></svg>"
         + use('xlink:href="#t$"')),
    case("move the use element", use('xlink:href="#s$"'), "u$.setAttribute('x', 10); u$.setAttribute('y', 40)",
         use('xlink:href="#s$" x="10" y="40"'), drawn=None),
]

PAGE = """<!doctype html>
<html class="reftest-wait">
<meta charset="utf-8">
<title>The SVG use element: %s</title>
<style>
html, body { margin: 0; background: white }
body { display: flex; flex-wrap: wrap; width: %dpx }
.c { width: 80px; height: 80px; overflow: hidden; position: relative }
.c > svg { display: block; position: absolute; left: 0; top: 0 }
</style>
<body>
%s
<script>
const XLINK = "http://www.w3.org/1999/xlink", SVGNS = "http://www.w3.org/2000/svg";
const frame = () => new Promise(resolve => requestAnimationFrame(() => setTimeout(resolve, 30)));
addEventListener("load", async () => {
  await frame(); await frame();
  const failed = [];
  [%s].forEach((change, number) => { try { change(); } catch (error) { failed.push(number + " " + error); } });
  await frame(); await frame();
  console.log("RESULT " + (failed.join("; ") || "done"));
  document.documentElement.className = "";
});
</script>
"""


def pages():
    """The HTML of the three pages."""
    cells = {"test": [], "fresh": [], "reference": []}
    changes = []
    for number, (name, markup, script, fresh, drawn) in enumerate(CASES):
        expected = SVG + MARK
        if drawn:
            expected += box()
        elif drawn is None:
            expected += '<rect x="10" y="40" width="30" height="30" fill="green"/>'
        expected += "</svg>"
        for mode, text in (("test", markup), ("fresh", fresh), ("reference", "!" + expected)):
            text = text[1:] if text.startswith("!") else targets("$") + text
            cells[mode].append(f'<div class="c" id="c{number}"><!-- {name} -->{text.replace("$", str(number))}</div>')
        if script:
            changes.append(f"() => {{ {script.replace('$', str(number))} }}")
    return {mode: PAGE % (mode, CELL * COLUMNS, "\n".join(rows), ", ".join(changes) if mode == "test" else "")
            for mode, rows in cells.items()}


def servo(binary, url, image):
    image.unlink(missing_ok=True)
    command = [binary, "--headless", f"--window-size={CELL * COLUMNS}x600", "--temporary-storage", "--exit",
               "--output", image, url]
    try:
        log = subprocess.run(command, capture_output=True, timeout=60).stdout.decode(errors="replace")
    except subprocess.TimeoutExpired:
        return "timed out"
    return next((line for line in log.splitlines() if line.startswith("RESULT ")), "no result")


NODE = """
const { chromium } = require("playwright");
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: %d, height: 600 }, deviceScaleFactor: 1 });
  for (let i = 1; i < process.argv.length; i += 2) {
    await page.goto(process.argv[i]);
    await page.waitForFunction("document.documentElement.className == ''");
    await page.screenshot({ path: process.argv[i + 1] });
  }
  console.log(browser.version());
  await browser.close();
})();
"""


def chromium(urls, images):
    """Save a picture of each URL with Playwright for Node.js, and return the version."""
    command = ["node", "-e", NODE % (CELL * COLUMNS), "--"]
    for url, image in zip(urls, images):
        command += [url, str(image)]
    done = subprocess.run(command, capture_output=True, timeout=120, text=True)
    if done.returncode:
        raise SystemExit(done.stderr)
    return done.stdout.strip()


def check(pictures):
    """Return the failures in pictures, a dictionary of page name to image."""
    failures = []
    for number, (name, *_, drawn) in enumerate(CASES):
        left, top = number % COLUMNS * CELL, number // COLUMNS * CELL
        crops = {page: image.crop((left, top, left + CELL, top + CELL)) for page, image in pictures.items()}
        for page, crop in crops.items():
            problems = []
            pixels = crop.load()
            if pixels[4, 4] != BLUE:
                problems.append(f"the marker is {pixels[4, 4]}")
            middle = pixels[25, 55]
            wanted = WHITE if drawn is False else GREEN
            if middle != wanted:
                problems.append(f"the box is {middle}, not {wanted}")
            colours = [pixels[x, y] for y in range(CELL) for x in range(CELL)]
            red = sum(1 for r, g, b in colours if r > 128 and g < 100 and b < 100)
            if red:
                problems.append(f"{red} red pixels")
            green = colours.count(GREEN)
            wanted = {False: 0, None: 900}.get(drawn, 3600)
            if green != wanted:
                problems.append(f"{green} green pixels, not {wanted}")
            if "reference" in crops and page != "reference" and crop.tobytes() != crops["reference"].tobytes():
                problems.append("differs from the reference")
            if problems:
                failures.append(f"{number} {name}, {page}: " + ", ".join(problems))
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--binary", type=Path, help="servoshell to check")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--chromium", action="store_true", help="check headless Chromium too")
    parser.add_argument("--save-chromium", type=Path, help="copy Chromium's picture of the test page here")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for mode, html in pages().items():
        (args.out / f"{mode}.html").write_text(html, encoding="utf-8")

    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=args.out))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/"
    modes = ["test", "fresh", "reference"]
    status = 0
    browsers = []
    if args.binary:
        results = [servo(args.binary.resolve(), f"{base}{mode}.html", args.out / f"{mode}.servo.png") for mode in modes]
        if results != ["RESULT done"] * 3:
            print(f"Servo: {dict(zip(modes, results))}")
            status = 1
        browsers.append("servo")
    if args.chromium:
        version = chromium([f"{base}{mode}.html" for mode in modes], [args.out / f"{mode}.chromium.png" for mode in modes])
        print(f"Chromium {version}")
        if args.save_chromium:
            shutil.copyfile(args.out / "test.chromium.png", args.save_chromium)
        browsers.append("chromium")
    server.shutdown()
    for browser in browsers:
        pictures = {}
        for mode in modes:
            path = args.out / f"{mode}.{browser}.png"
            if path.exists():
                with Image.open(path) as image:
                    pictures[mode] = image.convert("RGB")
        failures = check(pictures) if len(pictures) == 3 else ["a screenshot is missing"]
        cells = len({failure.split(" ", 1)[0] for failure in failures})
        print(f"{browser}: {len(CASES) - cells} of {len(CASES)} cases pass")
        for failure in failures:
            print("  " + failure)
        status = status or bool(failures)
    return int(status)


if __name__ == "__main__":
    sys.exit(main())
