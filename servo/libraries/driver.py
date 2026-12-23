"""A small WebDriver client and test server for the library apps."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

ELEMENT = "element-6066-11e4-a52e-4f735466cecf"
KEYS = {"Enter": "\ue007", "Escape": "\ue00c", "Tab": "\ue004", "Left": "\ue012", "Right": "\ue014",
        "Home": "\ue011", "End": "\ue010", "Backspace": "\ue003", "Shift": "\ue008",
        "Up": "\ue013", "Down": "\ue015", "Control": "\ue009", "Space": " "}
REPORTER = b"""<script>
window.__errors = [];
addEventListener('error', (e) => __errors.push('error: ' + (e.message || 'could not load ' + (e.target.src || e.target.href))), true);
addEventListener('unhandledrejection', (e) => __errors.push('rejection: ' + (e.reason && e.reason.stack || e.reason)));
for (const name of ['error', 'warn']) {
  const old = console[name];
  console[name] = (...args) => { __errors.push('console.' + name + ': ' + args.map(String).join(' ').slice(0, 600)); old.apply(console, args); };
}
</script>"""


class Failure(Exception):
    pass


class Gone(Exception):
    """The browser exited or stopped answering."""


class Handler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    root = None

    def log_message(self, *args):
        pass

    def send(self, body, kind, status=200):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def stream(self, app):
        page = (app / "stream.html").read_bytes().replace(b"<head>", b"<head>" + REPORTER)
        before, after = page.split(b"<!--ssr-->")
        chunks = [c.encode() for c in json.loads((app / "stream.json").read_text())]
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        for chunk in [before, *chunks, after]:
            self.wfile.write(b"%x\r\n%s\r\n" % (len(chunk), chunk))
            self.wfile.flush()
            time.sleep(0.3)
        self.wfile.write(b"0\r\n\r\n")

    def do_GET(self):
        path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        if path == "/api/data":
            time.sleep(0.3)
            return self.send(b'{"message":"from the server"}', "application/json")
        if path == "/favicon.ico":
            return self.send(b"", "image/x-icon")
        app = self.root / path.split("/")[1]
        file = (self.root / path.lstrip("/")).resolve()
        if app.is_dir() and path.endswith("/stream.html"):
            return self.stream(app)
        if not file.is_relative_to(self.root) or not app.is_dir():
            return self.send(b"not found", "text/plain", 404)
        if not file.is_file():
            if file.suffix:
                return self.send(b"not found", "text/plain", 404)
            file = app / "index.html"  # The router's own paths.
        body = file.read_bytes()
        if file.suffix == ".html":
            body = body.replace(b"<head>", b"<head>" + REPORTER, 1)
        elif file.suffix == ".js":
            # A chunk that no page names is loaded on demand. Delay it, so its fallback shows.
            pages = b"".join(p.read_bytes() for p in app.glob("*.html"))
            if file.name.encode() not in pages:
                time.sleep(0.3)
        return self.send(body, self.guess_type(str(file)))


class Quiet(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass


def serve(root):
    handler = type("Apps", (Handler,), {"root": root.resolve()})
    server = Quiet(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Browser:
    """One browser process. kind is chromium or servo."""

    def __init__(self, kind, binary, chromedriver=None, extra=()):
        self.kind, self.binary, self.chromedriver, self.extra = kind, str(binary), chromedriver, list(extra)
        self.process = None

    def start(self):
        self.port = free_port()
        self.temporary = tempfile.mkdtemp(prefix="libraries-")
        env = {k: os.environ[k] for k in ("PATH", "HOME", "TMPDIR") if k in os.environ}
        env.update(LANG="C.UTF-8", LIBGL_ALWAYS_SOFTWARE="1", RAYON_NUM_THREADS="3")
        if self.kind == "chromium":
            command = [self.chromedriver, f"--port={self.port}"]
            wanted = {"goog:chromeOptions": {"binary": self.binary, "args": [
                "--headless=new", "--no-sandbox", "--window-size=1024,768", "--disable-background-networking",
                f"--user-data-dir={self.temporary}/profile", *self.extra]}}
        else:
            command = [self.binary, "--headless", "--window-size=1024x768", "--temporary-storage",
                       "--enable-experimental-web-platform-features", f"--webdriver={self.port}",
                       "--pref=network_http_proxy_uri=", "--pref=network_https_proxy_uri=", *self.extra,
                       "about:blank"]
            wanted = {}
        self.log = Path(self.temporary) / "log.txt"
        with self.log.open("wb") as log:
            self.process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
                                            env=env, start_new_session=True)
        self.session = None
        deadline = time.monotonic() + 30
        while True:
            try:
                reply = self.call("POST", "/session", {"capabilities": {"alwaysMatch": wanted}}, raw=True)
                break
            except (Gone, Failure):
                if time.monotonic() > deadline or self.process.poll() is not None:
                    raise Gone(f"could not start: {self.tail()}") from None
                time.sleep(0.2)
        self.session = reply["sessionId"]
        self.call("POST", "/timeouts", {"script": 10000, "pageLoad": 20000, "implicit": 0})
        if self.kind == "chromium":
            # Headless pages start without focus, so focus events would not fire.
            self.call("POST", "/goog/cdp/execute", {"cmd": "Emulation.setFocusEmulationEnabled", "params": {"enabled": True}})

    def tail(self):
        return self.log.read_bytes()[-1500:].decode("utf-8", "replace")

    def stop(self):
        if self.process:
            try:
                os.killpg(self.process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            self.process.wait()
            shutil.rmtree(self.temporary, ignore_errors=True)
            self.process = None

    def call(self, method, path, body=None, raw=False):
        base = "" if raw else f"/session/{self.session}"
        data = json.dumps(body or {}).encode() if method == "POST" else None
        request = urllib.request.Request(f"http://127.0.0.1:{self.port}{base}{path}", data, method=method,
                                         headers={"Content-Type": "application/json"})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(request, timeout=30) as reply:
                return json.load(reply)["value"]
        except urllib.error.HTTPError as error:
            value = json.loads(error.read() or b"{}").get("value") or {}
            raise Failure(f"{path.rsplit('/', 1)[-1]}: {value.get('error')}: {value.get('message', '')[:200]}") from None
        except (OSError, ValueError) as error:
            state = self.process.poll() if self.process else None
            what = f"exited with {state}" if state is not None else f"no answer ({error})"
            raise Gone(f"browser {what}; {self.tail()[-600:]}") from None

    # Page helpers. Clicks and typing are real WebDriver input.
    def open(self, url):
        self.call("POST", "/url", {"url": url})

    def js(self, body, *args):
        return self.call("POST", "/execute/sync", {"script": body, "args": list(args)})

    def find(self, css):
        return self.call("POST", "/element", {"using": "css selector", "value": css})[ELEMENT]

    def click(self, css):
        self.call("POST", f"/element/{self.find(css)}/click")

    def keys(self, *keys):
        """Press keys on whatever has focus. Names in KEYS are special; A+B holds A."""
        actions = []
        for key in keys:
            parts = key.split("+") if len(key) > 1 and "+" in key else [key]
            if len(parts) == 1 and key not in KEYS:
                parts = None
            for sequence in ([parts] if parts else [[c] for c in key]):
                codes = [KEYS.get(p, p) for p in sequence]
                actions += [{"type": "keyDown", "value": c} for c in codes]
                actions += [{"type": "keyUp", "value": c} for c in reversed(codes)]
        self.call("POST", "/actions", {"actions": [{"type": "key", "id": "k", "actions": actions}]})

    def move(self, css, x=0, y=0):
        self.call("POST", "/actions", {"actions": [{
            "type": "pointer", "id": "m", "parameters": {"pointerType": "mouse"},
            "actions": [{"type": "pointerMove", "duration": 0, "x": x, "y": y,
                         "origin": {ELEMENT: self.find(css)}}]}]})

    def text(self, css):
        return self.js("return document.querySelector(arguments[0])?.textContent ?? null", css)

    def until(self, body, expected, *args, timeout=4):
        """Poll until the script returns the expected value."""
        deadline = time.monotonic() + timeout
        while True:
            got = self.js(body, *args)
            if got == expected and type(got) is type(expected):
                return
            if time.monotonic() > deadline:
                raise Failure(f"wanted {expected!r}, got {got!r} from `{body}` {list(args) or ''}")
            time.sleep(0.03)

    def expect(self, css, expected, **options):
        self.until("return document.querySelector(arguments[0])?.textContent ?? null", expected, css, **options)
