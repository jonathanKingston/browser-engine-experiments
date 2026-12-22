"""Run local document-lifetime reductions on an existing, read-only Servo replay."""
import argparse
import hashlib
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import socket
import subprocess
import threading
import time

HERE = Path(__file__).resolve().parent


class Pages(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        path, _, mode = self.path.partition("?")
        mime = "text/html"
        code = 200
        cache = "no-store"
        location = None
        if path == "/anchor":
            body = (HERE / "anchor.html").read_bytes()
        elif path == "/resume":
            body = (HERE / "resume.html").read_bytes()
        elif path == "/timing":
            body = (HERE / "timing.html").read_bytes()
        elif path in ("/document", "/missing", "/redirect"):
            self.server.requests.append([mode, path])
            body = b"<!doctype html><title>test</title>"
            if path == "/document":
                if mode == "cache":
                    cache = "max-age=3600"
            elif path == "/redirect":
                code = 302
                location = f"http://127.0.0.1:{self.server.other}/missing?{mode}"
                time.sleep(0.12)
            else:
                code = 404
                time.sleep(0.06)
        elif path == "/download":
            body = (HERE / "download.html").read_bytes()
        elif path == "/destination":
            self.server.requests.append([mode, bool(self.headers.get("Referer"))])
            body = b"" if mode in ("empty", "policy", "rel") else b"<!doctype html><title>Destination</title>"
            if mode == "no-content":
                code = 204
        elif path in ("/objects", "/intrinsic"):
            body = (HERE / (path[1:] + ".html")).read_bytes()
        elif path == "/child":
            body = b"<!doctype html><title>Active child</title>"
        elif path == "/broken.png":
            mime, body = "image/png", b"invalid"
        elif path == "/child.svg":
            mime = "image/svg+xml"
            attrs = {
                "unsized": "",
                "fixed": 'width="100" height="50"',
                "viewbox": 'viewBox="0 0 100 50"',
                "percent": 'width="100%" height="100%"',
                "styled": 'style="width:100px;height:50px"',
            }[mode]
            body = (f'<svg xmlns="http://www.w3.org/2000/svg" {attrs}>'
                    '<rect width="100%" height="100%" fill="green"/></svg>').encode()
        else:
            self.send_error(404)
            return
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        if location:
            self.send_header("Location", location)
        if mode.endswith("-tao"):
            self.send_header("Timing-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)


def invoke(port, method, path, params=None):
    conn = HTTPConnection("127.0.0.1", port, timeout=20)
    try:
        payload = json.dumps(params) if params is not None else None
        conn.request(method, path, payload, {"Content-Type": "application/json"})
        res = conn.getresponse()
        value = json.loads(res.read())["value"]
        if res.status >= 400:
            raise RuntimeError(str(value)[:300])
        return value
    finally:
        conn.close()


def exercise(port, server, probe, resume):
    session = invoke(port, "POST", "/session", {"capabilities": {"alwaysMatch": {}}})
    prefix = "/session/" + session["sessionId"]
    origin = f"http://127.0.0.1:{server.server_port}/"

    def post(path, data):
        return invoke(port, "POST", prefix + path, data)

    def js(code):
        return post("/execute/sync", {"script": code, "args": []})

    try:
        if probe == "anchor":
            rows = []
            for mode in ("always", "conditional"):
                post("/url", {"url": origin + "anchor?" + mode})
                events = js("return window.activate(" + json.dumps(mode) + ")")
                time.sleep(.65)
                rows.append(dict(mode=mode, events=events, path=js("return location.pathname"),
                                 requests=[r for r in server.requests if r[0] == mode]))
                print(json.dumps(rows[-1]), flush=True)
            return rows
        if probe == "resume":
            # Run the pinned resume code in a diagnostic page with a sentinel callback.
            # Surface thrown exceptions verbatim without waiting on a missing callback.
            script = """
                let state = "no callback";
                try {
                  (function() {
            """ + resume + """
                  }).call(window, location.href, value => { state = value; });
                } catch (error) {
                  state = String(error);
                }
                return {path:location.pathname, state};
            """
            rows = []
            for mode in ("policy", "rel", "cancel", "no-content"):
                post("/url", {"url": origin + "resume?" + mode})
                before = js(script)
                element = post("/element", {"using": "css selector", "value": "#go"})
                post("/element/" + next(iter(element.values())) + "/click", {})
                first = js(script)
                time.sleep(0.65)
                rows.append(dict(mode=mode, before=before, first=first, settled=js(script),
                                 requests=[r for r in server.requests if r[0] == mode]))
                print(json.dumps(rows[-1]), flush=True)
            return rows
        if probe == "download":
            rows = []
            for mode in ("ordinary", "empty", "download", "cancel", "no-content"):
                print("Starting", mode, flush=True)
                post("/url", {"url": origin + "download?" + mode})
                assert js("return window.resumeProbe()") == "live"
                element = post("/element", {"using": "css selector", "value": "#go"})
                post("/element/" + next(iter(element.values())) + "/click", {})
                time.sleep(0.65)
                result = js("""return {path:location.pathname, marker:window.marker || null,
                          callback:typeof window.resumeProbe, event:window.name};""")
                result.update(mode=mode, requests=[r for r in server.requests if r[0] == mode])
                print(json.dumps(result), flush=True)
                rows.append(result)
            return rows
        post("/url", {"url": origin + probe})
        for _ in range(250):
            if js("return !!window.finished"):
                rows = js("return window.observations")
                if probe == "timing":
                    for row in rows:
                        row["requests"] = [path for mode, path in server.requests if row.get("mode") == mode]
                return rows
            time.sleep(.1)
        raise RuntimeError("Incomplete control")
    finally:
        try:
            invoke(port, "DELETE", prefix)
        except (TimeoutError, ConnectionError):
            print("WebDriver did not acknowledge shutdown", flush=True)


def run(engine, binary, probe, output, wpt):
    resume = None
    if probe == "resume":
        path = wpt / "tools/wptrunner/wptrunner/executors/testharness_webdriver_resume.js"
        if hashlib.sha256(path.read_bytes()).hexdigest() != "20ac4dfc139d63f308fe4aa121cdb915c82ec1738fd909f968223ad627be1ea4":
            raise ValueError("Different WPT resume script")
        resume = path.read_text()
    executable = engine / "target/release" / binary
    digest = hashlib.sha256(executable.read_bytes()).hexdigest()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with (
        ThreadingHTTPServer(("127.0.0.1", 0), Pages) as server,
        ThreadingHTTPServer(("127.0.0.1", 0), Pages) as other,
        output.with_suffix(".log").open("xb") as log,
    ):
        server.requests = other.requests = []
        server.other, other.other = other.server_port, server.server_port
        for listener in (server, other):
            threading.Thread(target=listener.serve_forever, daemon=True).start()
        args = [executable, "--webdriver=" + str(port), "--hard-fail", "--headless",
                "--temporary-storage", "--enable-experimental-web-platform-features",
                "--window-size", "800x600", "--prefs-file", "resources/wpt-prefs.json",
                "--pref=network_http_proxy_uri=", "--pref=network_https_proxy_uri=", "about:blank"]
        proc = subprocess.Popen(args, cwd=engine, stdout=log, stderr=subprocess.STDOUT,
                                env=dict(os.environ, RAYON_NUM_THREADS="3"))
        try:
            for _ in range(150):
                try:
                    invoke(port, "GET", "/status")
                    break
                except ConnectionRefusedError:
                    time.sleep(.1)
            rows = exercise(port, server, probe, resume)
            result = dict(binary=binary, sha256=digest, probe=probe, observations=rows)
            with output.open("x") as stream:
                json.dump(result, stream, indent=2)
                stream.write("\n")
        finally:
            server.shutdown()
            other.shutdown()
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("servo", type=Path)
    parser.add_argument("binary", choices=["clampbutton", "iframesvg", "zerometrics"])
    parser.add_argument("probe", choices=["download", "objects", "timing", "resume", "anchor", "intrinsic"])
    parser.add_argument("output", type=Path)
    parser.add_argument("--wpt", type=Path)
    args = parser.parse_args()
    if args.probe == "resume" and args.wpt is None:
        parser.error("The resume control requires --wpt")
    run(args.servo.resolve(), args.binary, args.probe, args.output, args.wpt)
