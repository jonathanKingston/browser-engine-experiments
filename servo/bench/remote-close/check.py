"""Check Window.close() authorization using local documents and a fresh Servo per case.

Run with Python 3.11+ from the repository root:
    python3 servo/bench/remote-close/check.py /path/to/servoshell .runs/close

The oracle observes actual WebDriver window handles independently of the calling
document. A retained window only counts as a pass if the caller ran the check.
"""

import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from queue import Empty, Queue
import sys
from threading import Thread
import time
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from servo_browser import Browser


# Record the input state before close() can tear down this document. Keep the
# click and close in the same task, including for an out-of-process iframe.
FRAME = b"""<!doctype html>
<style>body { margin: 0 } button { width: 100vw; height: 100vh }</style>
<button>Close</button>
<script>
let popup;
function requestClose(event) {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/attempt", false);
    xhr.send(JSON.stringify({active: navigator.userActivation.isActive, popup: !!popup,
                             trustedClick: event.type === "click" && event.isTrusted}));
    const target = popup || top;
    target.close();
    parent.postMessage({closed: target.closed}, "*");
}
document.querySelector("button").onclick = requestClose;
onmessage = event => {
    if (event.source !== parent) return;
    if (event.data === "close") requestClose(event);
    else if (event.data.url) popup = open(event.data.url);
};
parent.postMessage("ready", "*");
</script>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path
        body = FRAME if path == "/frame" else b"<!doctype html><title>Window control</title>"
        self.send_response(200)
        if path == "/coop":
            self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        size = int(self.headers.get("Content-Length", 0))
        if self.path != "/attempt" or not 0 < size <= 256:
            self.send_error(400)
            return
        self.server.attempts.put(json.loads(self.rfile.read(size)))
        self.send_response(204)
        self.end_headers()

    def log_message(self, *args):
        pass


def wait_for(condition, description):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        if value := condition():
            return value
        time.sleep(0.05)
    raise RuntimeError(f"Timed out waiting for {description}")


def select(browser, handle):
    browser.call("POST", "/window", {"handle": handle})


def new_window(browser, root, url):
    handles = wait_for(lambda: set(browser.call("GET", "/window/handles")) - {root}, "second window")
    handle, = handles
    select(browser, handle)
    wait_for(lambda: browser.run("return location.href === arguments[0] && document.readyState === 'complete'",
                                 url), "window load")
    return handle


def add_frame(browser, url, extra):
    browser.run("""
        const frame = document.createElement("iframe");
        if (arguments[1] !== null)
            frame.setAttribute("sandbox", "allow-scripts allow-same-origin " + arguments[1]);
        frame.src = arguments[0];
        window.onmessage = e => {
            if (e.source !== frame.contentWindow) return;
            if (e.data === "ready") window.childReady = true;
            else window.afterClose = e.data;
        };
        document.body.append(frame);
    """, url, extra)
    wait_for(lambda: browser.run("return !!window.childReady"), "iframe load")


def trigger(browser, server, click=False, popup=False):
    if click:
        browser.call("POST", "/actions", {"actions": [{
            "type": "pointer", "id": "mouse", "parameters": {"pointerType": "mouse"},
            "actions": [{"type": "pointerMove", "x": 75, "y": 50, "duration": 0},
                        {"type": "pointerDown", "button": 0}, {"type": "pointerUp", "button": 0}],
        }]})
    else:
        browser.run("frames[0].postMessage('close', '*')")
    try:
        attempt = server.attempts.get(timeout=5)
    except Empty:
        raise RuntimeError("The frame did not attempt to close the window") from None
    if attempt != {"active": click, "trustedClick": click, "popup": popup}:
        raise RuntimeError(f"Unexpected target or user activation: {attempt}")
    return attempt


def observe(browser, handle, expected):
    # Wait for the queued close, allowing an observation interval even for a denial.
    deadline = time.monotonic() + (3 if expected else 0.6)
    while True:
        if handle not in browser.call("GET", "/window/handles"):
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.05)


def run_case(browser, server, case):
    local = f"http://127.0.0.1:{server.server_port}"
    other = f"http://localhost:{server.server_port}"
    browser.call("POST", "/url", {"url": local + "/"})
    root = browser.call("GET", "/window")
    result = {}
    kind = case["kind"]
    if kind == "ancestor":
        url = local + "/top"
        browser.run("window.popup = open(arguments[0])", url)
        target = new_window(browser, root, url)
        add_frame(browser, (other if case["cross"] else local) + "/frame", case["sandbox"])
        if "mutated_sandbox" in case:
            browser.run("""
                const frame = document.querySelector('iframe');
                frame.setAttribute('sandbox', 'allow-scripts allow-same-origin ' + arguments[0]);
                if (arguments[1]) {
                    window.childReady = false;
                    frame.src = frame.src + '?updated';
                }
            """, case["mutated_sandbox"], case["reload"])
            wait_for(lambda: browser.run("return !!window.childReady"), "updated iframe load")
        result.update(trigger(browser, server, case["click"]))
    elif kind == "opener":
        add_frame(browser, local + "/frame", case["sandbox"])
        url = (other if case["cross"] else local) + "/owned"
        browser.run("frames[0].postMessage({url: arguments[0]}, '*')", url)
        target = new_window(browser, root, url)
        if not browser.run("return opener != null"):
            raise RuntimeError("Expected the sandboxed opener")
        if case["disown"] and not browser.run("opener = null; return opener === null"):
            raise RuntimeError("The popup did not disown its opener")
        select(browser, root)
        result.update(trigger(browser, server, popup=True))
    elif kind == "history":
        # A WebDriver-created top-level window has no script opener. Make its
        # history length > 1 to rule out the one-entry close exception.
        target = browser.call("POST", "/window/new", {"type": "tab"})["handle"]
        select(browser, target)
        browser.call("POST", "/url", {"url": local + "/history"})
        browser.run("history.pushState(null, '', '#second')")
        result["history"] = wait_for(lambda: browser.run("return history.length > 1 && history.length"),
                                     "second history entry")
        add_frame(browser, other + "/frame", "allow-top-navigation")
        result.update(trigger(browser, server))
    else:
        url = other + ("/coop" if kind == "coop" else "/old")
        browser.run("window.old = open(arguments[0], 'target')", url)
        target = new_window(browser, root, url)
        if kind == "coop":
            if not browser.run("return opener === null"):
                raise RuntimeError("COOP did not separate the opener")
        else:
            browser.call("DELETE", "/window")
            select(browser, root)
            browser.run("window.replacement = open(arguments[0], 'target')", other + "/new")
            target = new_window(browser, root, other + "/new")
        select(browser, root)
        wait_for(lambda: browser.run("return old.closed"), "discarded proxy")
        browser.run("old.close()")

    result["closed"] = observe(browser, target, case["expected_closed"])
    result["pass"] = result["closed"] == case["expected_closed"]
    if not result["closed"] and kind in ("ancestor", "opener", "history"):
        # A throw or an incorrectly marked local proxy must not look like a safe denial.
        reply = wait_for(lambda: browser.run("return window.afterClose"), "close() to return")
        result["proxy_closed"] = reply["closed"]
        result["pass"] = result["pass"] and reply["closed"] is False
    return result


def cases():
    for cross in (False, True):
        origin = "cross" if cross else "same"
        for name, sandbox, click, expected in [
            ("denied", "", False, False),
            ("allowed", "allow-top-navigation", False, True),
            ("activation-missing", "allow-top-navigation-by-user-activation", False, False),
            ("activation-present", "allow-top-navigation-by-user-activation", True, True),
            ("click-denied", "", True, False),
        ]:
            yield dict(name=f"{origin}-{name}", kind="ancestor", cross=cross,
                       sandbox=sandbox, click=click, expected_closed=expected)
        # Changing an iframe's sandbox attribute affects its next document, not
        # the flags of the currently loaded document. Reload both directions.
        for reload in (False, True):
            for relax in (False, True):
                before = "" if relax else "allow-top-navigation"
                after = "allow-top-navigation" if relax else ""
                yield dict(name=f"{origin}-{'relax' if relax else 'restrict'}-"
                                f"{'reload' if reload else 'attribute'}",
                           kind="ancestor", cross=cross, sandbox=before,
                           mutated_sandbox=after, reload=reload, click=False,
                           expected_closed=relax if reload else not relax)
        yield dict(name=f"{origin}-own-popup", kind="opener", cross=cross,
                   sandbox="allow-popups", disown=False, expected_closed=True)
        # Disowning removes the opener link. Same-origin windows still satisfy
        # https://html.spec.whatwg.org/multipage/#familiar-with independently.
        yield dict(name=f"{origin}-disowned", kind="opener", cross=cross,
                   sandbox="allow-popups", disown=True, expected_closed=not cross)
    yield dict(name="cross-disowned-unsandboxed", kind="opener", cross=True,
               sandbox=None, disown=True, expected_closed=False)
    for kind in ("history", "stale", "coop"):
        yield dict(name=kind, kind=kind, expected_closed=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--case", action="append", choices=[row["name"] for row in cases()])
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    with args.binary.open("rb") as binary:
        digest = hashlib.file_digest(binary, "sha256").hexdigest()
    report = {"binary_sha256": digest,
              "fixture_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "results": rows}
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            for case in cases():
                if args.case and case["name"] not in args.case:
                    continue
                server.attempts = Queue()
                try:
                    with Browser(args.binary, log=args.output / (case["name"] + ".log")) as browser:
                        result = run_case(browser, server, case)
                except Exception as error:
                    result = {"error": str(error), "pass": False}
                rows.append({**case, **result})
                print(json.dumps(rows[-1]), flush=True)
                (args.output / "results.json").write_text(json.dumps(report, indent=2) + "\n")
        finally:
            server.shutdown()
    return 0 if all(row["pass"] for row in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
