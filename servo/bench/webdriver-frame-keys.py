"""Check the first key in same-origin and cross-origin frames in a temporary browser.

A page may already have a focused field, or redirect focus in an event handler.
Each observation reads the value and event targets as soon as Send Keys returns.
"""
import argparse
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from threading import Thread

if not __debug__:
    raise SystemExit("Enable assertions by removing -O or -OO and unsetting PYTHONOPTIMIZE.")

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from servo_browser import Browser  # noqa: E402


@contextmanager
def pages():
    class Page(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path in ("/same", "/cross"):
                site = "127.0.0.1" if self.path == "/same" else "localhost"
                body = f'<iframe src="http://{site}:{self.server.server_port}/input"></iframe>'
            elif self.path == "/input":
                body = "<input id=x>"
            else:
                self.send_error(404)
                return
            data = ("<!doctype html>" + body).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Page) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


def output(**record):
    print(json.dumps(record, separators=(",", ":")), flush=True)
    return record


def key_trial(browser, origin, site, prefocus, trial):
    def find(selector):
        return browser.call("POST", "/element", {"using": "css selector", "value": selector})

    # Observe event names and target tags in the parent and child of this local fixture only.
    observe = """
        window.seen = [];
        for (const name of ['keydown', 'input', 'keyup'])
            document.addEventListener(name, e => seen.push([name, e.target.localName]), true);
    """
    browser.call("POST", "/url", {"url": origin + "/" + site})
    browser.run(observe)
    browser.call("POST", "/frame", {"id": find("iframe")})
    element = find("#x")["element-6066-11e4-a52e-4f735466cecf"]
    # Both variants use one script call before Send Keys. Only the control sets focus.
    active = browser.run(observe + """
        const target = document.querySelector('#x');
        if (arguments[0]) target.focus();
        return document.activeElement === target;
    """, prefocus)
    result = browser.call("POST", f"/element/{element}/value", {"text": "a"})
    assert result is None
    value, focused, child = browser.run("""
        const input = document.querySelector('#x');
        return [input.value, document.activeElement === input, window.seen];
    """)
    browser.call("POST", "/frame", {"id": None})
    parent = browser.run("return window.seen")
    return output(trial=trial, site=site, prefocus=prefocus, active=active, value=value,
                  focused=focused, child=child, parent=parent)


def redirect(browser, origin, site, trial):
    def find(css):
        return browser.call("POST", "/element", {"using": "css selector", "value": css})

    browser.call("POST", "/url", {"url": origin + "/" + site})
    browser.call("POST", "/frame", {"id": find("iframe")})
    element = find("#x")["element-6066-11e4-a52e-4f735466cecf"]
    browser.run("""
        const first = document.querySelector('#x');
        const next = document.createElement('input');
        next.id = 'other';
        document.body.append(next);
        first.addEventListener('focus', () => next.focus(), { once: true });
        window.seen = [];
        for (const name of ['keydown', 'input', 'keyup'])
            document.addEventListener(name, e => seen.push([name, e.target.id]), true);
    """)
    assert browser.call("POST", f"/element/{element}/value", {"text": "a"}) is None
    first, second, focus, events = browser.run("""
        return [document.querySelector('#x').value, document.querySelector('#other').value,
                document.activeElement.id, window.seen];
    """)
    browser.call("POST", "/frame", {"id": None})
    return output(trial=trial, site=site, redirected=True, first=first, second=second,
                  focus=focus, events=events)


def delivered(row):
    names = ["keydown", "input", "keyup"]
    if row.get("redirected"):
        return (row["first"] == "" and row["second"] == "a" and row["focus"] == "other" and
                row["events"] == [[name, "other"] for name in names])
    return (row["active"] == row["prefocus"] and row["value"] == "a" and row["focused"] and
            not row["parent"] and row["child"] == [[name, "input"] for name in names])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--log", type=Path)
    parser.add_argument("--reverse", action="store_true")
    args = parser.parse_args()
    rows = []
    with Browser(args.binary, args=["--multiprocess"], log=args.log) as driver, pages() as base:
        for i in range(1, 25):
            for frame in (("cross", "same") if args.reverse else ("same", "cross")):
                rows.append(key_trial(driver, base, frame, False, i))
                if i % 4 == 0:
                    rows.append(key_trial(driver, base, frame, True, i))
                    rows.append(redirect(driver, base, frame, i))
    failures = sum(not delivered(row) for row in rows)
    if failures:
        raise SystemExit(f"Unexpected frame input in {failures} of {len(rows)} cases")


if __name__ == "__main__":
    main()
