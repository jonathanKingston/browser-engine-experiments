"""Check which script errors a page may read. WPT only covers errors while a script first runs.

Run from the repository root: muted-errors.py BROWSER [-- ARGS]
BROWSER is servoshell or another browser that takes a URL as its last argument.

A page must only see "Script error." from a script of another origin, unless the script was
requested with CORS.
"""
import argparse
import http.server
import json
import subprocess
import sys
import tempfile
import threading
import urllib.parse

THROW = 'throw new Error("secret");'
CASES = {
    "run": THROW,
    "timer": "setTimeout(() => { %s });" % THROW,
    "microtask": "queueMicrotask(() => { %s });" % THROW,
    "listener": 'addEventListener("probe", () => { %s }); setTimeout(() => dispatchEvent(new Event("probe")));' % THROW,
    "native": "setTimeout(() => { null.secret; });",
}
WINDOW_CASES = {
    "observer": """new MutationObserver(() => { %s }).observe(document.body, {attributes: true});
        document.body.title = "changed";""" % THROW,
    "frame": "requestAnimationFrame(() => { %s });" % THROW,
}
# Servo's version of mozjs does not say whether these are muted.
GAPS = {
    "string": 'setTimeout(() => { throw "secret"; });',
    "exception": 'setTimeout(() => { throw new DOMException("secret"); });',
}
REPORT = 'event => fetch("/report?" + encodeURIComponent(JSON.stringify([%s, event.message, event.filename, event.lineno, event.colno, event.error === null])))'
MUTED = ["Script error.", "", 0, 0, True]


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        kind, body, headers = "text/html", "", {}
        if url.path == "/report":
            self.server.reports.append(json.loads(urllib.parse.unquote(url.query)))
            self.server.reported.set()
        elif url.path == "/script.js":
            kind, body = "text/javascript", {**CASES, **WINDOW_CASES, **GAPS}[url.query]
            headers["Access-Control-Allow-Origin"] = "*"
        elif url.path == "/worker.js":
            kind = "text/javascript"
            body = f'addEventListener("error", {REPORT % json.dumps("worker")});\n' \
                   f'importScripts({json.dumps(urllib.parse.unquote(url.query))});'
        elif url.path == "/window":
            script, attribute = json.loads(urllib.parse.unquote(url.query))
            body = f'<!doctype html><body><script>addEventListener("error", {REPORT % json.dumps("window")})</script>' \
                   f'<script src="{script}" {attribute}></script>'
        elif url.path == "/owner":
            body = f'<!doctype html><script>new Worker("/worker.js?{url.query}").onerror = ' \
                   f'{REPORT % json.dumps("owner")}</script>'
        body = body.encode()
        self.send_response(200)
        for name, value in {"Content-Type": kind, "Content-Length": len(body), **headers}.items():
            self.send_header(name, str(value))
        self.end_headers()
        self.wfile.write(body)


def serve():
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.reports, server.reported = [], threading.Event()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def load(command, server, path, expected):
    """Return the reports of a page, after as many as expected and a short wait for others."""
    server.reports.clear()
    with tempfile.TemporaryFile() as log:
        browser = subprocess.Popen([*command, f"http://127.0.0.1:{server.server_port}{path}"], stdout=log, stderr=log)
        try:
            for _ in range(expected):
                server.reported.wait(15)
                server.reported.clear()
            server.reported.wait(0.3)
            server.reported.clear()
        finally:
            browser.terminate()
            browser.wait()
    return list(server.reports)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("browser")
    parser.add_argument("arguments", nargs="*", default=["--headless", "--temporary-storage",
                                                       "--pref=network_http_proxy_uri="])
    args = parser.parse_args()
    command = [args.browser, *args.arguments]
    page, other = serve(), serve()
    failures = 0

    def check(name, path, muted, known=False, expected=1):
        nonlocal failures
        reports = load(command, page, path, expected)
        right = len(reports) == expected and all(
            (report[1:] == MUTED) if muted else ("secret" in report[1] and report[2]) for report in reports)
        failures += not right and not known
        print("PASS" if right else "KNOWN" if known else "FAIL", name, "" if right else reports, flush=True)

    quote = urllib.parse.quote
    for case in [*CASES, *WINDOW_CASES, *GAPS]:
        script = f"/script.js?{case}"
        remote = f"http://localhost:{other.server_port}{script}"
        check(f"{case}, same origin", "/window?" + quote(json.dumps([script, ""])), False)
        check(f"{case}, cross-origin", "/window?" + quote(json.dumps([remote, ""])), True, case in GAPS)
        check(f"{case}, cross-origin with CORS", "/window?" + quote(json.dumps([remote, "crossorigin"])), False)
    for case in ("timer", "microtask", "listener", "native"):
        script = f"/script.js?{case}"
        remote = f"http://localhost:{other.server_port}{script}"
        check(f"{case}, cross-origin worker import", "/owner?" + quote(remote), True, expected=2)
    print(failures, "failures")
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())
