"""Check the Storage Access API in Servo's default configuration, in one process and in several.

WPT always enables the experimental features, so it does not show what a user gets. Run from the
repository root with a Servo build, while its source is still checked out:
servo/cookies/storage-access.py .runs/servo/servo/target/release/STAGE

A page embeds a frame of another site, which asks for its cookies. Headless Servo does not answer
permission requests, and WebDriver sets the permission in the other cases.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import http.client
import http.server
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import tempfile
import threading
import time

# Subdomains of localhost are secure contexts, and each one is a site of its own.
SECURE = ("top.localhost", "embedded.localhost")
INSECURE = ("top.example", "embedded.example")
REFUSED = ["NotAllowedError", False, "", ""]
GRANTED = ["granted", True, "id=first-party", "id=first-party"]
TOKENS = "allow-scripts allow-same-origin"
WITH_TOKEN = TOKENS + " allow-storage-access-by-user-activation"
NO_BLOCKING = "network_third_party_cookie_blocking_enabled=false"

# Name, state of the permission, whether to click, sandbox, sites, preference, expected result.
CASES = [
    ("no click", None, False, None, SECURE, None, REFUSED),
    ("embedder does not answer", None, True, None, SECURE, None, REFUSED),
    ("granted", "granted", True, None, SECURE, None, GRANTED),
    ("denied", "denied", True, None, SECURE, None, REFUSED),
    ("sandboxed", "granted", True, TOKENS, SECURE, None, REFUSED),
    ("sandboxed with the token", "granted", True, WITH_TOKEN, SECURE, None, GRANTED),
    ("insecure", "granted", True, None, INSECURE, None, REFUSED),
    ("cookies not blocked", None, False, None, SECURE, NO_BLOCKING, GRANTED),
]

PAGE = r"""<!doctype html><title>page</title><body style="margin: 0"><script>
window.frame = (url, sandbox) => new Promise(resolve => {
  const element = document.createElement("iframe");
  element.style = "width: 400px; height: 300px; border: 0";
  if (sandbox) element.sandbox = sandbox;
  element.src = url;
  element.onload = () => resolve(true);
  document.body.append(element);
});
window.request = async () => {
  const name = await document.requestStorageAccess().then(() => "granted", error => error.name);
  window.result = [name, await document.hasStorageAccess(), document.cookie,
                   await (await fetch("/cookies", {credentials: "include"})).text()];
};
document.documentElement.style.height = "100%";
document.documentElement.onclick = () => { if (parent !== window) request(); };
</script>"""


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = (self.headers.get("Cookie", "") if self.path == "/cookies" else PAGE).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class Browser:
    """A WebDriver session with the default preferences."""
    def __init__(self, binary, options):
        with socket.socket() as server:
            server.bind(("127.0.0.1", 0))
            self.port = server.getsockname()[1]
        self.profile = tempfile.TemporaryDirectory()
        hosts = Path(self.profile.name) / "hosts"
        hosts.write_text("".join(f"127.0.0.1 {site}\n" for site in SECURE + INSECURE))
        env = {key: value for key, value in os.environ.items() if "proxy" not in key.lower()}
        self.process = subprocess.Popen(
            [binary, f"--webdriver={self.port}", "--headless", "--temporary-storage", *options,
             "about:blank"],
            cwd=Path(binary).resolve().parents[2], env={**env, "HOST_FILE": str(hosts)},
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        for _ in range(100):
            try:
                self.command("GET", "/status")
                break
            except OSError:
                time.sleep(0.2)
        self.session = "/session/" + self.command(
            "POST", "/session", {"capabilities": {"alwaysMatch": {}}})["sessionId"]

    def command(self, method, path, body=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        connection.request(method, path, None if body is None else json.dumps(body),
                           {"Content-Type": "application/json"})
        response = connection.getresponse()
        value = json.loads(response.read())["value"]
        if response.status != 200:
            raise RuntimeError(f"{value['error']}: {value['message'][:300]}")
        return value

    def run(self, path, **body):
        return self.command("POST", self.session + path, body)

    def script(self, script, *args):
        return self.run("/execute/sync", script=script, args=args)

    def close(self):
        os.killpg(self.process.pid, signal.SIGKILL)
        self.process.wait()
        self.profile.cleanup()


def check(binary, port, multiprocess, case):
    _, permission, click, sandbox, sites, preference, _ = case
    top, embedded = (f"http://{site}:{port}/" for site in sites)
    browser = Browser(binary, [*(["--multiprocess"] if multiprocess else []),
                               *([f"--pref={preference}"] if preference else [])])
    try:
        browser.run("/url", url=embedded)
        browser.script("document.cookie = 'id=first-party'")
        browser.run("/url", url=top)
        browser.script("return frame(...arguments)", embedded, sandbox)
        browser.run("/frame", id=0)
        if permission:
            browser.run("/permissions", descriptor={"name": "storage-access"}, state=permission)
        methods = browser.script("return ['hasStorageAccess', 'requestStorageAccess']"
                                 ".every(name => typeof document[name] === 'function')")
        if not methods:
            return "no API"
        if click:
            browser.run("/actions", actions=[{"type": "pointer", "id": "mouse", "actions": [
                {"type": "pointerMove", "x": 50, "y": 50, "duration": 0},
                {"type": "pointerDown", "button": 0}, {"type": "pointerUp", "button": 0}]}])
        else:
            browser.script("request()")
        for _ in range(100):
            result = browser.script("return window.result || null")
            if result:
                return result
            time.sleep(0.05)
        return "timed out"
    except (OSError, RuntimeError) as error:
        return repr(error)
    finally:
        browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__.partition("\n")[0])
    parser.add_argument("binary")
    binary = str(Path(parser.parse_args().binary).resolve())
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    runs = [(multiprocess, case) for multiprocess in (False, True) for case in CASES]
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(
            lambda run: check(binary, server.server_port, *run), runs))
    failed = 0
    for (multiprocess, case), result in zip(runs, results):
        passed = result == case[-1]
        failed += not passed
        print("pass" if passed else "FAIL", "multiprocess" if multiprocess else "single", case[0],
              "" if passed else f"{result} instead of {case[-1]}")
    raise SystemExit(bool(failed))


if __name__ == "__main__":
    main()
