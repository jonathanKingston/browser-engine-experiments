"""Load real pages in Servo and Chrome and compare what happened.

Each page loads once per browser, one at a time, with a pause between loads. The
check never signs in or submits a form. Screenshots and page details stay in
--out, which belongs outside the repository. The summary has no page content.
"""
import argparse
import base64
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import statistics
import time
from urllib.parse import urlsplit

from servo_browser import WINDOW, Browser, WebDriverError
from setup import ROOT

SITES = ROOT / "servo/bench/site-compare"
OBSERVE = SITES / "observe.js"
MEASURE = SITES / "measure.js"
FIELD = """
const usable = (node) => {
  const box = node.getBoundingClientRect();
  return box.width > 20 && box.height > 8 && !node.disabled && !node.readOnly &&
    getComputedStyle(node).visibility === "visible";
};
return [...document.querySelectorAll(
  "input:not([type]), input[type=text], input[type=search], textarea")].find(usable) || null;
"""
WORD = "servo"


def pages(path):
    """Read "group URL" lines. Blank lines and # comments are ignored."""
    chosen = []
    for line in Path(path).read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            kind, url = line.split()
            if urlsplit(url).scheme != "https" or not urlsplit(url).hostname:
                raise ValueError(f"Expected an https address: {url}")
            chosen.append((kind, url))
    urls = [url for _, url in chosen]
    if len(set(urls)) != len(urls):
        raise ValueError("A page is listed twice")
    return chosen


def attempt(record, name, action):
    """Record an action's result, or the reason it failed."""
    try:
        record[name] = action()
    except (WebDriverError, OSError) as error:
        record[name] = {"failed": str(error)[:200]}


def scroll(browser):
    """Send one wheel turn. True if the page moved, None if it is too short to."""
    if not browser.run("return document.documentElement.scrollHeight > innerHeight + 200"):
        return None
    browser.call("POST", "/actions", {"actions": [{"type": "wheel", "id": "wheel", "actions": [
        {"type": "scroll", "x": 500, "y": 400, "deltaX": 0, "deltaY": 300, "duration": 0}]}]})
    time.sleep(0.5)
    moved = browser.run("return scrollY")
    browser.run("scrollTo(0, 0)")
    return moved > 0


def typing(browser):
    """Click the first visible text field and type. None if the page has no field."""
    field = browser.run(FIELD)
    if not field:
        return None
    element = next(iter(field.values()))
    browser.call("POST", f"/element/{element}/click")
    browser.call("POST", f"/element/{element}/value", {"text": WORD})
    return WORD in (browser.run("return arguments[0].value", field) or "")


def visit(browser, url, shot, settle, chrome=False):
    record = {}
    if chrome:
        browser.call("POST", "/goog/cdp/execute", {
            "cmd": "Page.addScriptToEvaluateOnNewDocument", "params": {"source": OBSERVE.read_text()}})
        # Chrome's window size includes its toolbar. Give the page all of it, as Servo does.
        browser.call("POST", "/goog/cdp/execute", {
            "cmd": "Emulation.setDeviceMetricsOverride", "params": {
                "width": WINDOW[0], "height": WINDOW[1], "deviceScaleFactor": 1, "mobile": False}})
    browser.call("POST", "/timeouts", {"pageLoad": 45000, "script": 20000})
    start = time.monotonic()
    attempt(record, "load", lambda: browser.call("POST", "/url", {"url": url}, 60))
    record["seconds"] = round(time.monotonic() - start, 1)
    time.sleep(settle)
    attempt(record, "page", lambda: browser.run(MEASURE.read_text()))

    def screenshot():
        shot.write_bytes(base64.b64decode(browser.call("GET", "/screenshot")))
    attempt(record, "screenshot", screenshot)
    attempt(record, "scroll", lambda: scroll(browser))
    attempt(record, "typing", lambda: typing(browser))
    attempt(record, "responds", lambda: browser.run("return 1 + 1") == 2)
    record["alive"] = browser.alive
    return record


def layout(left, right):
    """Share of elements found in both pages whose boxes agree, and the share found in both.

    The vertical position counts from the previous shared element. Otherwise one
    taller paragraph near the top would count against everything below it.
    """
    shared = [key for key in left if key in right]
    if not shared:
        return 0.0, 0.0
    same = above = below = 0
    for key in shared:
        (x, y, *size), (x2, y2, *size2) = left[key], right[key]
        pairs = zip((x, y - above, *size), (x2, y2 - below, *size2))
        same += all(abs(a - b) <= max(2, 0.02 * abs(b)) for a, b in pairs)
        above, below = y, y2
    return same / len(shared), len(shared) / max(len(left), len(right))


def pixels(left, right):
    """Mean difference between two screenshots, from 0 to 1, after shrinking both."""
    from PIL import Image, ImageChops, ImageStat
    images = [Image.open(io.BytesIO(p.read_bytes())).convert("RGB").resize((256, 192))
              for p in (left, right)]
    return statistics.mean(ImageStat.Stat(ImageChops.difference(*images)).mean) / 255


def outcome(record):
    """One word for how far a page got."""
    if not record.get("alive"):
        return "crash"
    if record.get("responds") is not True:
        return "hang"
    if record["load"] is not None:
        return "timeout" if "timeout" in record["load"]["failed"] else "error"
    return "loaded" if record["page"].get("boxes") else "blank"


def compare(record, control, shots):
    """Summarise one browser's visit against the control browser's visit."""
    page, other = record["page"], control["page"]
    row = {"outcome": outcome(record), "seconds": record["seconds"],
           "scroll": record["scroll"] if not isinstance(record["scroll"], dict) else "failed",
           "typing": record["typing"] if not isinstance(record["typing"], dict) else "failed"}
    if "boxes" in page:
        mine, theirs = page["errors"] or [], other.get("errors") or []
        row["errors"] = len(mine)
        # Messages differ between engines, so only the count says a page is worse off.
        row["extra_errors"] = max(0, len(mine) - len(theirs))
        if "boxes" in other:
            same, found = layout(page["boxes"], other["boxes"])
            row.update(boxes=round(same, 3), shared=round(found, 3),
                       height=round(page["size"][1] / max(1, other["size"][1]), 3))
    if all(path.is_file() for path in shots):
        row["pixels"] = round(pixels(*shots), 3)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", type=Path, default=SITES / "sites.txt")
    parser.add_argument("--only", help="comma-separated groups from the list")
    parser.add_argument("--servo", action="append", required=True, metavar="NAME=PATH")
    parser.add_argument("--chrome", type=Path, required=True)
    parser.add_argument("--chromedriver", type=Path, required=True)
    parser.add_argument("--certificate", type=Path, help="extra certificate authority for Servo")
    parser.add_argument("--out", type=Path, required=True, help="private directory for page details")
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--pause", type=float, default=2, help="seconds between loads")
    parser.add_argument("--settle", type=float, default=3, help="seconds to wait after load")
    args = parser.parse_args()
    out = args.out.resolve()
    if out.is_relative_to(ROOT) and not out.is_relative_to(ROOT / ".runs"):
        parser.error("Keep page details out of the repository, for example in .runs")
    builds = dict(item.split("=", 1) for item in args.servo)
    chosen = [p for p in pages(args.list) if not args.only or p[0] in args.only.split(",")]
    scripts = out / "userscripts"
    scripts.mkdir(parents=True, exist_ok=True)
    (scripts / "observe.js").write_text(OBSERVE.read_text())
    servo_args = [f"--userscripts={scripts}"]
    if args.certificate:
        servo_args += ["--certificate-path", str(args.certificate)]
    rows = []
    for index, (kind, url) in enumerate(chosen):
        records, shots = {}, {}
        for name in ("chrome", *builds):
            folder = out / f"{index:03}"
            folder.mkdir(exist_ok=True)
            shots[name] = folder / f"{name}.png"
            shots[name].unlink(missing_ok=True)
            chrome = name == "chrome"
            try:
                with Browser(args.chrome if chrome else builds[name],
                             args.chromedriver if chrome else None,
                             ["--hide-scrollbars"] if chrome else servo_args,
                             folder / f"{name}.log",
                             {"FONTCONFIG_FILE": str(SITES / "fonts.conf")}) as browser:
                    records[name] = visit(browser, url, shots[name], args.settle, chrome)
            except (WebDriverError, OSError) as error:
                failure = {"failed": str(error)[:200]}
                records[name] = {"load": failure, "seconds": 0, "page": failure, "scroll": failure,
                                 "typing": failure, "alive": False}
            time.sleep(args.pause)
        (out / f"{index:03}/records.json").write_text(json.dumps({"url": url, **records}))
        row = {"url": url, "group": kind}
        for name in records:
            row[name] = compare(records[name], records["chrome"], (shots[name], shots["chrome"]))
        rows.append(row)
        print(json.dumps(row), flush=True)
    args.summary.write_text(json.dumps({
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "builds": sorted(builds),
        "pages": rows}, indent=1) + "\n")


if __name__ == "__main__":
    main()
