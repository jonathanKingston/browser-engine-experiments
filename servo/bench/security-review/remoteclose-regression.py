"""Run the same local/remote sandbox-close matrix before and after the candidate.

Usage: python3 remoteclose-regression.py BINARY OUTPUT.json
Exit zero means all six candidate expectations passed. The runner opens only local
test windows and closes them on completion. A denied same-origin case can expose
an older upstream omission; do not attribute every failure to remoteclose.patch.
"""
import http.server
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
from urllib.parse import parse_qs, urlencode, urlparse

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scripts"))
from servo_browser import Browser

original = tempfile.TemporaryDirectory
def compatible(*args, **kwargs):
    kwargs.pop("ignore_cleanup_errors", None)
    return original(*args, **kwargs)
tempfile.TemporaryDirectory = compatible

CASES = [(origin, extra, expected) for origin in ["same", "cross"] for extra, expected in [
    ("", False), (" allow-top-navigation", True),
    (" allow-top-navigation-by-user-activation", False)]]


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path)
        query = parse_qs(path.query, keep_blank_values=True)
        if path.path == "/victim":
            host = "localhost" if query["origin"][0] == "cross" else "127.0.0.1"
            extra = query["extra"][0]
            body = ('<script>onmessage=()=>{window.childReady=true}</script>'
                f'<iframe sandbox="allow-scripts allow-same-origin{extra}" '
                f'src="http://{host}:{self.server.server_port}/child"></iframe>')
        elif path.path == "/child":
            body = "<script>onmessage=()=>{top.close()};parent.postMessage('ready','*')</script>"
        else:
            body = "<title>close regression runner</title>"
        data = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def main():
    binary, output = sys.argv[1:]
    output = Path(output)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    rows = []
    try:
        with Browser(binary, log=str(output.with_suffix(".log"))) as browser:
            browser.call("POST", "/url", {"url": f"http://127.0.0.1:{server.server_port}/"})
            root = browser.call("GET", "/window")
            for origin, extra, expected in CASES:
                row = {"origin": origin, "sandbox": "allow-scripts allow-same-origin" + extra,
                    "transient_activation": False, "expected_closed": expected}
                try:
                    browser.call("POST", "/window", {"handle": root})
                    url = f"http://127.0.0.1:{server.server_port}/victim?" + urlencode({"origin": origin, "extra": extra})
                    browser.run("window.testWindow = window.open(arguments[0])", url)
                    deadline = time.monotonic() + 5
                    handles = []
                    while time.monotonic() < deadline:
                        handles = browser.call("GET", "/window/handles")
                        if len(handles) > 1:
                            break
                        time.sleep(0.05)
                    popup = next(handle for handle in handles if handle != root)
                    browser.call("POST", "/window", {"handle": popup})
                    while time.monotonic() < deadline and not browser.run("return !!window.childReady"):
                        time.sleep(0.05)
                    if not browser.run("return !!window.childReady"):
                        raise RuntimeError("child did not become ready")
                    browser.run("frames[0].postMessage('close', '*')")
                    time.sleep(0.4)
                    row["closed"] = popup not in browser.call("GET", "/window/handles")
                    row["pass"] = row["closed"] == expected
                    if not row["closed"]:
                        browser.call("DELETE", "/window")
                except Exception as error:
                    row.update(error=str(error), passed=False)
                rows.append(row)
                print(json.dumps(row), flush=True)
    finally:
        server.shutdown()
        output.write_text(json.dumps({"binary": binary, "results": rows,
            "provenance": "No same-pin build provenance is implied by this path."}, indent=2) + "\n")
    return 0 if all(row.get("pass") for row in rows) and len(rows) == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
