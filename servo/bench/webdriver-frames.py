"""Check Switch To Frame against Window's own indices and legacy frame elements.

Run with python3 servo/bench/webdriver-frames.py PATH_TO_SERVO. All pages are local.
"""
import argparse
from pathlib import Path
import sys
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from servo_browser import Browser, WebDriverError  # noqa: E402


def check_frames(browser):
    failures = []

    def check(frame, expected):
        try:
            browser.call("POST", "/frame", {"id": frame})
        except WebDriverError as error:
            actual = str(error).split(":", 1)[0]
        else:
            actual = browser.run("return window.frameElement?.id")
            browser.call("POST", "/frame/parent")
        if actual != expected:
            failures.append(f"Frame {frame!r} expected {expected}, got {actual}")

    # The second frame is prepended, so tree order differs from window[0], window[1].
    indices = browser.run("""
        const first = document.createElement("iframe");
        first.id = "first";
        document.body.append(first);
        const second = document.createElement("iframe");
        second.id = "second";
        document.body.prepend(second);
        const host = document.createElement("div");
        document.body.append(host);
        host.attachShadow({mode: "open"}).innerHTML = '<iframe id="shadow"></iframe>';
        return Array.from(window.frames, child => child.frameElement.id);
    """)
    if indices != ["first", "second"]:
        raise AssertionError(f"Unexpected window indices {indices}")
    for index, expected in enumerate(indices):
        check(index, expected)
    check(len(indices), "no such frame")
    check(browser.run("return document.querySelector('iframe')"), "second")
    browser.run("document.getElementById('first').remove()")
    check(0, "second")
    check(1, "no such frame")
    check(browser.run("return document.body.appendChild(document.createElement('object'))"), "no such frame")

    page = '<!doctype html><frameset rows="*,*"><frame id="top"><frame id="bottom"></frameset>'
    browser.call("POST", "/url", {"url": "data:text/html," + quote(page)})
    for name in ("top", "bottom"):
        frame = browser.call("POST", "/element", {"using": "css selector", "value": "#" + name})
        check(frame, name)
    if failures:
        raise AssertionError("\n".join(failures))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    with Browser(parser.parse_args().binary) as browser:
        try:
            check_frames(browser)
        finally:
            browser.call("DELETE", "")
    print("Frame checks passed")
