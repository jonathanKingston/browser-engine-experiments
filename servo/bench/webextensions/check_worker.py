"""Exercise one pinned background script as a normal loopback service worker."""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import runpy
import threading
import uuid


HERE = Path(__file__).resolve().parent
PACKAGE = HERE / "worker"
MANIFEST = "24f50de0b774257a497575abd216b4e594a0f6d7377c9681988955ce654788ee"
SCRIPT = "651c87c5b24e8f198e72f560ef75b5048146564fdf0e3f3b0a3c9cb8bc926922"


def require(value, label):
    if not value:
        raise RuntimeError(label)


def pinned_script():
    manifest = (PACKAGE / "manifest.json").read_bytes()
    require(hashlib.sha256(manifest).hexdigest() == MANIFEST, "unexpected manifest")
    package = json.loads(manifest)
    require(package["manifest_version"] == 3 and package["background"] == {"service_worker": "echo.js"},
            "unexpected background declaration")
    script = (PACKAGE / "echo.js").read_bytes()
    require(hashlib.sha256(script).hexdigest() == SCRIPT, "unexpected worker")
    return script


class Fixture(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Host") != f"one.localhost:{self.server.server_port}":
            return self.send_error(400)
        if self.path == "/client":
            kind, body = "text/html", b"<!doctype html><title>Outside worker scope</title>"
        elif self.path == "/background/echo.js":
            if not self.server.enabled.is_set():
                self.server.refused.set()
                return self.send_error(403)
            kind, body = "text/javascript", self.server.script
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


START = """
const reg = await navigator.serviceWorker.register("/background/echo.js");
const worker = reg.active || reg.waiting || reg.installing;
if (!worker) throw Error("missing worker");
if (worker.state !== "activated") {
  await new Promise(resolve => worker.addEventListener("statechange", () => {
    if (worker.state === "activated" || worker.state === "redundant") resolve();
  }));
}
return worker.state;
"""

ECHO = """
const reg = await navigator.serviceWorker.getRegistration("/background/");
const channel = new MessageChannel();
const reply = new Promise(resolve => channel.port1.onmessage = event => resolve(event.data));
reg.active.postMessage({type: "echo", nonce: args[0]}, [channel.port2]);
return await reply;
"""

STOP = """
const container = navigator.serviceWorker;
const reg = await container.getRegistration("/background/");
const old = reg.active;
window.retired = old;
const stopped = new Promise(resolve => old.addEventListener("statechange", () => {
  if (old.state === "redundant") resolve();
}));
if (!await reg.unregister()) throw Error("unregister failed");
await stopped;
return old.state === "redundant" && !await container.getRegistration("/background/");
"""

DENIED = """
const container = navigator.serviceWorker;
try {
  await container.register("/background/echo.js");
  return false;
} catch {
  return !await container.getRegistration("/background/");
}
"""


def exercise(browser, server):
    tab = browser.tab(path="/client")
    scope = browser.origins[0] + "/background/"

    def refused():
        server.refused.clear()
        require(browser.js(tab, DENIED) and server.refused.is_set(), "expected denied registration")

    def reject_retired():
        require(browser.js(tab, """
            const channel = new MessageChannel();
            if (retired.state !== "redundant") return false;
            const received = new Promise(resolve => channel.port1.onmessage = () => resolve(true));
            try {
              retired.postMessage({type: "echo", nonce: args[0]}, [channel.port2]);
              const timeout = new Promise(resolve => setTimeout(() => resolve(false), 500));
              return !await Promise.race([received, timeout]);
            } catch (error) {
              return error.name === "InvalidStateError";
            } finally {
              channel.port1.close();
              delete window.retired;
            }
        """, str(uuid.uuid4())), "retired worker answered")

    def echo(sequence):
        nonce = str(uuid.uuid4())
        reply = browser.js(tab, ECHO, nonce)
        boot = reply["boot"]
        require(uuid.UUID(boot).version == 4 and boot != nonce, "invalid boot token")
        require(reply == dict(nonce=nonce, boot=boot, sequence=sequence, serviceWorker=True,
                              extendable=True, scope=scope, runtime="undefined"), f"echo {reply}")
        return boot

    refused()
    server.enabled.set()
    require(browser.js(tab, START) == "activated", "activation failed")
    first = echo(1)
    browser.close_tab(tab)
    tab = browser.tab(path="/client")
    require(echo(2) == first, "unexpected restart across clients")
    require(browser.js(tab, STOP), "first registration survived removal")
    require(browser.js(tab, START) == "activated", "second activation failed")
    reject_retired()
    second = echo(1)
    require(second != first, "worker global reused after removal")
    server.enabled.clear()
    require(browser.js(tab, STOP), "registration survived disable")
    reject_retired()
    refused()
    require(browser.js(tab, """
        return !navigator.serviceWorker.controller && typeof window.browser?.runtime === "undefined"
            && (await navigator.serviceWorker.getRegistrations()).length === 0;
    """), "client state after disable")
    require(browser.content_processes(), "no content process")
    return dict(boots=[first, second], echoes=3, denied=2, retired_checks=2, registrations_after_disable=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--allow-echo-fixture", action="store_true", required=True)
    args = parser.parse_args()
    browser_class = runpy.run_path(str(HERE.parent / "webdriver-tabs.py"))["Browser"]
    with ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server:
        server.enabled = threading.Event()
        server.refused = threading.Event()
        server.script = pinned_script()
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            browser = browser_class(str(args.binary.absolute()), "multi", server.server_port)
            try:
                result = exercise(browser, server)
            finally:
                server.enabled.clear()
                panics = browser.close()
            require(not panics, f"browser panics: {panics}")
        finally:
            server.shutdown()
    print(json.dumps(result))


if __name__ == "__main__":
    main()
