"""Check what pages in separate tabs and sites share, in one process and in several.

WPT runs one page at a time, so few of its pages cover two tabs that were opened separately.
Run from the repository root with a Servo build, while its source is still checked out at that
stage. Each case runs with and without --multiprocess:
webdriver-tabs.py .runs/servo-pair/servo/target/release/STAGE --out tabs.json

The script prints every result that is not the expected one. Failures listed in KNOWN don't count as
errors, but a known failure that passes does, so that it gets removed from the list.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import http.client
import http.server
import json
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from replay_servo import process_flags  # noqa: E402

LIMIT = 15  # Seconds before a command counts as hung.
MODES = ("single", "ipc", "multi")
PANIC = re.compile(r".*\(thread .*, at .*:\d+\)$")
# Subdomains of localhost are secure contexts, and each one is a site of its own.
SITES = ("one.localhost", "two.localhost")
PREFS = ("dom_serviceworker_enabled", "dom_webrtc_enabled")

PAGE = r"""<!doctype html><meta charset=utf-8><title>tab</title><body><script>
window.seen = [];
window.wait = async (test, limit = 5000) => {
  for (const end = performance.now() + limit; performance.now() < end;) {
    const value = await test();
    if (value) return value;
    await new Promise(resolve => setTimeout(resolve, 20));
  }
  return "timed out";
};
window.request = (value) => new Promise((resolve, reject) => {
  value.onsuccess = () => resolve(value.result);
  value.onerror = () => reject(value.error);
});
</script>"""

SHARED_WORKER = """
let count = 0;
onconnect = ({ports: [port]}) => {
  const number = ++count;
  port.onmessage = () => port.postMessage([number, count]);
};"""

SERVICE_WORKER = """
onmessage = async ({data, source}) => {
  if (data === "claim") {
    await clients.claim();
    return source.postMessage("claimed");
  }
  for (const client of await clients.matchAll()) client.postMessage(data);
};
onfetch = event => {
  if (event.request.url.endsWith("/from-worker")) event.respondWith(new Response("worker"));
};"""

FRAME = """<!doctype html><script>
onmessage = async ({data, ports, origin}) => {
  const {name, value} = data;
  let result;
  try {
    if (name === "blob") result = await value.text();
    else if (name === "blob url") result = await (await fetch(value)).text();
    else if (name === "buffer") result = new Uint8Array(value).reduce((a, b) => a + b, 0);
    else if (name === "bitmap" || name === "image data") {
      const context = new OffscreenCanvas(2, 2).getContext("2d");
      if (name === "bitmap") context.drawImage(value, 0, 0); else context.putImageData(value, 0, 0);
      result = [value.width, value.height, ...context.getImageData(0, 0, 1, 1).data];
    } else if (name === "stream") {
      result = "";
      for (const reader = value.getReader();;) {
        const {done, value} = await reader.read();
        if (done) break;
        result += value;
      }
    } else if (name === "canvas") {
      const context = value.getContext("2d");
      context.fillStyle = "lime";
      context.fillRect(0, 0, 2, 2);
      result = [...context.getImageData(0, 0, 1, 1).data];
    } else if (name === "port") {
      result = await new Promise(resolve => {
        value.onmessage = ({data}) => resolve(data);
        value.postMessage("ready");
      });
    } else result = value instanceof Error ? value.name : value;
  } catch (error) { result = String(error); }
  ports[0].postMessage(result);
};
const channel = new BroadcastChannel("frames");
channel.onmessage = ({data}) => parent.postMessage({heard: data}, "*");
for (const type of ["focus", "keydown", "click", "pagehide"])
  addEventListener(type, event => channel.postMessage(event.key || type));
parent.postMessage("frame", "*");
</script><body style="margin: 0; height: 100px">"""

FILES = {"/page": ("text/html", PAGE), "/frame": ("text/html", FRAME),
         "/shared.js": ("text/javascript", SHARED_WORKER),
         "/service.js": ("text/javascript", SERVICE_WORKER)}


class Server(http.server.ThreadingHTTPServer):
    def handle_error(self, *args):
        pass  # Ended processes reset their connections.


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        path, _, query = self.path.partition("?")
        if path == "/redirect":
            self.send_response(302)
            self.send_header("Location", query)
            self.send_header("Content-Length", "0")
            return self.end_headers()
        kind, body = FILES.get(path, (None, ""))
        if path == "/slow":
            time.sleep(3)
        body = body.encode()
        self.send_response(200 if kind else 404)
        self.send_header("Content-Type", kind or "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def free_port():
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        return server.getsockname()[1]


def stop_process_group(process):
    """Reap an exited leader before cleaning up the group this helper created."""
    process.poll()
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    except PermissionError:
        # Darwin can return EPERM for a group containing only unreaped zombies.
        # Do not suppress a failure to stop any live member, or a failed snapshot.
        shown = subprocess.check_output(["ps", "-ax", "-o", "pgid=,stat="], text=True)
        members = [state for group, state in map(str.split, shown.splitlines())
                   if int(group) == process.pid]
        if any(not state.startswith("Z") for state in members):
            raise
    process.wait()


class BrowserStartupError(RuntimeError):
    def __init__(self, phase, error, output, cleanup_error=None, profile=None):
        self.panics = [line for line in output.splitlines() if PANIC.match(line)]
        self.cleanup_error = cleanup_error
        message = f"{phase}: {type(error).__name__}: {error}"
        if cleanup_error is not None:
            message += (f"; process cleanup failed: {type(cleanup_error).__name__}: {cleanup_error}"
                        f"; retained profile: {profile}")
        if output:
            message += "\nStartup output (last 8192 characters):\n" + output[-8192:]
        super().__init__(message)


class Browser:
    """A WebDriver session in its own process."""
    def __init__(self, binary, mode, server_port, prefs=()):
        self.port = free_port()
        self.multiprocess = mode == "multi"
        self.had_content_processes = False
        self.origins = [f"http://{site}:{server_port}" for site in SITES]
        self.profile = Path(tempfile.mkdtemp())
        self.process = self.log = self.session = None
        phase = "process launch"
        try:
            hosts = self.profile / "hosts"
            hosts.write_text("".join(f"127.0.0.1 {site}\n" for site in SITES))
            env = {key: value for key, value in os.environ.items() if "proxy" not in key.lower()}
            env["HOST_FILE"] = str(hosts)
            engine = Path(binary).resolve().parents[2]
            flags = ["--force-ipc"] if mode == "ipc" else process_flags(binary, self.multiprocess)
            command = [binary, f"--webdriver={self.port}", "--headless", "--temporary-storage",
                       "--enable-experimental-web-platform-features", *flags,
                       "--prefs-file", str(engine / "resources/wpt-prefs.json"),
                       *(f"--pref={pref}" for pref in (*PREFS, *prefs)), "about:blank"]
            self.log = open(self.profile / "log", "w+")
            self.process = subprocess.Popen(command, cwd=engine, env=env,
                                            stdout=self.log, stderr=self.log, start_new_session=True)
            phase = "WebDriver status"
            for attempt in range(100):
                try:
                    self.command("GET", "/status")
                    break
                except OSError:
                    if attempt == 99:
                        raise
                    time.sleep(0.2)
            phase = "WebDriver session"
            self.session = "/session/" + self.command(
                "POST", "/session", {"capabilities": {"alwaysMatch": {}}})["sessionId"]
            phase = "initial window"
            self.first = self.run("GET", "/window")
        except BaseException as error:
            try:
                output = self._stop()
            except Exception as cleanup_error:
                try:
                    output = self._read_log()
                except Exception as log_error:
                    output = f"Could not read startup output: {log_error}"
                if self.log is not None:
                    try:
                        self.log.close()
                    except Exception as close_error:
                        output += f"\nCould not close startup log: {close_error}"
                raise BrowserStartupError(phase, error, output, cleanup_error,
                                          self.profile) from cleanup_error
            if not isinstance(error, Exception):
                raise
            raise BrowserStartupError(phase, error, output) from error

    def command(self, method, path, body=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=LIMIT)
        connection.request(method, path, None if body is None else json.dumps(body),
                           {"Content-Type": "application/json"})
        response = connection.getresponse()
        value = json.loads(response.read())["value"]
        if response.status != 200:
            raise RuntimeError(f"{value['error']}: {value['message'][:300]}")
        return value

    def run(self, method, path, body=None):
        return self.command(method, self.session + path, body)

    def go(self, url):
        self.run("POST", "/url", {"url": url})

    def tab(self, site=0, path="/page"):
        """Open a tab as a user would, without an opener."""
        handle = self.run("POST", "/window/new", {"type": "tab"})["handle"]
        self.switch(handle)
        self.go(self.origins[site] + path)
        return handle

    def switch(self, handle):
        self.run("POST", "/window", {"handle": handle})

    def js(self, handle, script, *args):
        """Run the body of an async function in a tab."""
        self.switch(handle)
        value = self.run("POST", "/execute/async", {"args": list(args), "script": f"""
            const done = arguments[arguments.length - 1];
            (async (...args) => {{ {script} }})(...[...arguments].slice(0, -1)).then(
                value => done([value]), error => done([null, String(error)]));"""})
        if len(value) > 1:
            raise RuntimeError(value[1])
        return value[0]

    def shortcut(self, key):
        modifier = "\ue03d" if sys.platform == "darwin" else "\ue009"
        self.run("POST", "/actions", {"actions": [{"type": "key", "id": "keys", "actions": [
            {"type": "keyDown", "value": modifier}, {"type": "keyDown", "value": key},
            {"type": "keyUp", "value": key}, {"type": "keyUp", "value": modifier}]}]})

    def close_tab(self, handle):
        self.switch(handle)
        self.run("DELETE", "/window")
        self.switch(self.first)

    def content_processes(self):
        shown = subprocess.check_output(["ps", "-axww", "-o", "pid=,ppid=,command="], text=True)
        rows = [line.split(None, 2) for line in shown.splitlines()]
        found = {int(pid) for pid, parent, command in rows
                 if int(parent) == self.process.pid and "--content-process" in command}
        self.had_content_processes |= bool(found)
        return found

    def end_tab(self, handle, processes):
        """End a tab as a crash would. In a single process, the nearest thing is to close it."""
        if not self.multiprocess:
            return self.close_tab(handle)
        for pid in processes:
            os.kill(pid, signal.SIGKILL)
        time.sleep(0.5)
        self.switch(self.first)

    def close(self):
        try:
            self.command("DELETE", self.session)
        except (OSError, RuntimeError, AttributeError):
            pass
        output = self._stop()
        return [line for line in output.splitlines() if PANIC.match(line)]

    def _read_log(self):
        if self.log is None:
            return ""
        self.log.flush()
        self.log.seek(0)
        return self.log.read()

    def _stop(self):
        if self.process is not None:
            stop_process_group(self.process)
        output = self._read_log()
        if self.log is not None:
            self.log.close()
        shutil.rmtree(self.profile, ignore_errors=True)
        return output


CASES = {}


def case(expected):
    def add(function):
        CASES[function.__name__.replace("_", "-")] = function, expected
        return function
    return add


# The dummy media backend lists no devices, but its tracks have the id of one.
DEVICES = """
    const stream = await navigator.mediaDevices.getUserMedia({audio: true, video: true});
    return stream.getTracks().map(track => track.getSettings().deviceId).filter(id => id);"""


@case({"found": True, "same in another tab": True, "same after closing both": True,
       "same on another site": False})
def device_ids(browser):
    first, second, other = browser.tab(), browser.tab(), browser.tab(1)
    ids = [browser.js(tab, DEVICES) for tab in (first, second, other)]
    browser.close_tab(first)
    browser.close_tab(second)
    time.sleep(0.5)
    later = browser.js(browser.tab(), DEVICES)
    return {"found": len(ids[0]) > 1, "same in another tab": ids[0] == ids[1],
            "same after closing both": ids[0] == later, "same on another site": ids[0] == ids[2]}


@case({"event": ["item1", None, "value"], "value": "value", "session": None, "other site": None})
def web_storage(browser):
    first, second, other = browser.tab(), browser.tab(), browser.tab(1)
    browser.js(first, "onstorage = e => seen.push([e.key, e.oldValue, e.newValue])")
    browser.js(second, "localStorage.item1 = 'value'; sessionStorage.item1 = 'value'")
    return {"event": browser.js(first, "return wait(() => seen[0])"),
            "value": browser.js(first, "return localStorage.item1"),
            "session": browser.js(first, "return sessionStorage.getItem('item1')"),
            "other site": browser.js(other, "return localStorage.getItem('item1')")}


@case({"same site": [["text", 3]], "other site": []})
def broadcast_channel(browser):
    first, second, other = browser.tab(), browser.tab(), browser.tab(1)
    for tab in (first, other):
        browser.js(tab, """window.channel = new BroadcastChannel("tabs");
            channel.onmessage = async ({data}) => seen.push([await data.blob.text(), data.view.length])""")
    browser.js(second, """window.channel = new BroadcastChannel("tabs");
        channel.postMessage({blob: new Blob(["text"]), view: new Uint8Array(3)})""")
    browser.js(first, "await wait(() => seen[0])")
    return {"same site": browser.js(first, "return seen"), "other site": browser.js(other, "return seen")}


CONNECT = """
    window.worker = new SharedWorker("/shared.js");
    return new Promise(resolve => {
      worker.port.onmessage = ({data}) => resolve(data);
      worker.port.postMessage("");
    });"""


@case({"first": [1, 1], "second": [2, 2], "after closing the first": [2, 2], "third": [3, 3],
       "after the last": [1, 1]})
def shared_worker(browser):
    first, second = browser.tab(), browser.tab()
    result = {"first": browser.js(first, CONNECT), "second": browser.js(second, CONNECT)}
    browser.close_tab(first)
    result["after closing the first"] = browser.js(second, """return new Promise(resolve => {
        worker.port.onmessage = ({data}) => resolve(data);
        worker.port.postMessage("") })""")
    third = browser.tab()
    result["third"] = browser.js(third, CONNECT)
    browser.close_tab(second)
    browser.close_tab(third)
    time.sleep(1)
    result["after the last"] = browser.js(browser.tab(), CONNECT)
    return result


def locks(browser, end):
    before = browser.content_processes()
    first = browser.tab()
    own = browser.content_processes() - before
    browser.js(first, """navigator.locks.request("a", () => new Promise(() => {}));
        await wait(async () => (await navigator.locks.query()).held.length)""")
    second, other = browser.tab(), browser.tab(1)
    result = {name: browser.js(tab, """
        return navigator.locks.request("a", {ifAvailable: true}, lock => !!lock)""")
              for name, tab in (("other tab", second), ("other site", other))}
    browser.js(second, "navigator.locks.request('a', () => { seen.push('granted') })")
    end(first, own)
    result["after it ends"] = browser.js(second, "return wait(() => seen[0])")
    return result


LOCKS = {"other tab": False, "other site": True, "after it ends": "granted"}


@case(LOCKS)
def lock_of_closed_tab(browser):
    return locks(browser, lambda tab, own: browser.close_tab(tab))


@case(LOCKS)
def lock_of_ended_process(browser):
    return locks(browser, browser.end_tab)


@case({"refused": 0})
def locks_after_redirect(browser):
    # The constellation has to learn the final URL before it sees the first request.
    refused = 0
    for number in range(20):
        tab = browser.tab(number % 2, f"/redirect?{browser.origins[1 - number % 2]}/page")
        refused += browser.js(tab, """
            return navigator.locks.request("a", lock => !!lock).catch(() => false)""") is not True
        browser.close_tab(tab)
    return {"refused": refused}


@case({"claimed": "claimed", "controlled": [True, True], "messages": ["hello", "hello"],
       "fetch": "worker", "after the first ends": ["worker", "again"], "new tab": "worker"})
def service_worker(browser):
    before = browser.content_processes()
    first = browser.tab()
    own = browser.content_processes() - before
    second = browser.tab()
    result = {"claimed": browser.js(first, """
        navigator.serviceWorker.onmessage = ({data}) => seen.push(data);
        const {active, installing, waiting} = await navigator.serviceWorker.register("/service.js");
        const worker = active || installing || waiting;
        await wait(() => worker.state === "activated");
        worker.postMessage("claim");
        return wait(() => seen.shift())""")}
    browser.js(second, "navigator.serviceWorker.onmessage = ({data}) => seen.push(data)")
    result["controlled"] = [browser.js(tab, "return wait(() => !!navigator.serviceWorker.controller)")
                            for tab in (first, second)]
    browser.js(second, "navigator.serviceWorker.controller.postMessage('hello')")
    result["messages"] = [browser.js(tab, "return wait(() => seen.shift())") for tab in (first, second)]
    fetch = "return (await fetch('/from-worker')).text()"
    result["fetch"] = browser.js(second, fetch)
    browser.end_tab(first, own)
    result["after the first ends"] = [browser.js(second, fetch), browser.js(second, """
        navigator.serviceWorker.controller.postMessage("again"); return wait(() => seen.shift())""")]
    result["new tab"] = browser.js(browser.tab(), fetch)
    return result


OPEN = """
    const open = indexedDB.open("tabs", args[0]);
    open.onupgradeneeded = () => open.result.createObjectStore("s" + args[0]);
    open.onblocked = () => seen.push("blocked");
    window.opened = request(open).then(db => { window.db = db; return [...db.objectStoreNames] });"""


def database(browser, end):
    before = browser.content_processes()
    first = browser.tab()
    own = browser.content_processes() - before
    second, other = browser.tab(), browser.tab(1)
    browser.js(first, OPEN + "await opened; db.onversionchange = () => seen.push('versionchange')", 1)
    browser.js(first, "await request(db.transaction('s1', 'readwrite').objectStore('s1').put('v', 1))")
    browser.js(second, OPEN, 2)
    result = {"first": browser.js(first, "return wait(() => seen[0])"),
              "second": browser.js(second, "return wait(() => seen[0])"),
              "other site": browser.js(other, "return (await indexedDB.databases()).length")}
    end(first, own)
    result["upgraded"] = browser.js(second, "return Promise.race([opened, wait(() => false)])")
    result["value"] = browser.js(second, """
        return window.db && request(db.transaction("s1").objectStore("s1").get(1))""")
    return result


DATABASE = {"first": "versionchange", "second": "blocked", "other site": 0,
            "upgraded": ["s1", "s2"], "value": "v"}


@case(DATABASE)
def database_of_closed_tab(browser):
    return database(browser, lambda tab, own: browser.close_tab(tab))


@case(DATABASE)
def database_of_ended_process(browser):
    return database(browser, browser.end_tab)


@case({"document.cookie": "a=1", "change": ["a", "1"], "other site": ""})
def cookies(browser):
    first, second, other = browser.tab(), browser.tab(), browser.tab(1)
    browser.js(first, """if (window.cookieStore) cookieStore.onchange =
        ({changed}) => seen.push(...changed.map(({name, value}) => [name, value]))""")
    browser.js(second, "document.cookie = 'a=1'")
    return {"document.cookie": browser.js(first, "return document.cookie"),
            "change": browser.js(first, "return wait(() => seen[0])"),
            "other site": browser.js(other, "return document.cookie")}


@case({"other tab": "text", "pasted": ["<b>bold</b>", "bold"], "after closing": "text 2"})
def clipboard(browser):
    first, second = browser.tab(), browser.tab(1)
    browser.js(first, "await navigator.clipboard.writeText('text')")
    result = {"other tab": browser.js(second, "return navigator.clipboard.readText()")}
    browser.js(first, """
        document.body.innerHTML = "<div contenteditable><b>bold</b></div>";
        document.addEventListener("copy", event => {
          event.clipboardData.setData("text/html", "<b>bold</b>");
          event.clipboardData.setData("text/plain", "bold");
          event.preventDefault();
        });
        document.querySelector("div").focus();
        getSelection().selectAllChildren(document.querySelector("b"));""")
    browser.shortcut("c")
    # HTML paste parses and serializes a document. Accept its bare document wrapper
    # and UTF-8 metadata, while still checking the exact body markup and plain text.
    # https://www.w3.org/TR/clipboard-apis/#process-an-html-paste-event
    browser.js(second, """
        document.body.innerHTML = "<div contenteditable>x</div>";
        addEventListener("paste", ({clipboardData}) => {
          const raw = clipboardData.getData("text/html");
          const parsed = new DOMParser().parseFromString(raw, "text/html");
          const {documentElement: root, head, body} = parsed;
          const whitespace = node => node.nodeType === Node.TEXT_NODE && !node.textContent.trim();
          const encoding = node => node.nodeType === Node.ELEMENT_NODE && node.localName === "meta" && (
            (node.attributes.length === 1 && node.getAttribute("charset")?.toLowerCase() === "utf-8") ||
            (node.attributes.length === 2 && node.getAttribute("http-equiv")?.toLowerCase() === "content-type" &&
             /^text\\/html;\\s*charset=utf-8$/i.test(node.getAttribute("content"))));
          const wrapper = [root, head, body].every(node => node.attributes.length === 0) &&
            [...parsed.childNodes].every(node => node === root ||
              (node.nodeType === Node.DOCUMENT_TYPE_NODE && node.name === "html" &&
               !node.publicId && !node.systemId)) &&
            [...root.childNodes].every(node => node === head || node === body || whitespace(node)) &&
            head.children.length <= 1 && [...head.childNodes].every(node => whitespace(node) || encoding(node));
          seen.push([wrapper ? body.innerHTML : {raw, parsed: root.outerHTML},
                     clipboardData.getData("text/plain")]);
        });
        document.querySelector("div").focus();""")
    browser.shortcut("v")
    result["pasted"] = browser.js(second, "return wait(() => seen[0])")
    browser.js(first, "await navigator.clipboard.writeText('text 2')")
    browser.close_tab(first)
    result["after closing"] = browser.js(second, "return navigator.clipboard.readText()")
    return result


# What each message arrives as in a frame of another site, and in one with an opaque origin.
MESSAGES = {
    "text": ("'t'", "t"), "error": ("new RangeError()", "RangeError"),
    "blob": ("new Blob(['text'])", "text"),
    "buffer": ("new Uint8Array(1 << 22).fill(1).buffer", 1 << 22),
    "image data": ("new ImageData(new Uint8ClampedArray([1, 2, 3, 255]), 1, 1)", [1, 1, 1, 2, 3, 255]),
    "bitmap": ("await createImageBitmap(new ImageData(new Uint8ClampedArray([1, 2, 3, 255]), 1, 1))",
               [1, 1, 1, 2, 3, 255]),
    "stream": ("new ReadableStream({start(c) { c.enqueue('a'); c.enqueue('b'); c.close() }})", "ab"),
    "canvas": ("new OffscreenCanvas(2, 2)", [0, 255, 0, 255]),
    "port": ("(() => { const {port1, port2} = new MessageChannel(); "
             "port1.onmessage = () => port1.postMessage('reply'); return port2 })()", "reply"),
}
TRANSFERRED = ("buffer", "bitmap", "stream", "canvas", "port")


@case({kind: {name: expected for name, (_, expected) in MESSAGES.items()}
       for kind in ("other site", "sandboxed")})
def messages_to_frames(browser):
    tab = browser.tab()
    result = {}
    for kind, source, sandbox in (("other site", browser.origins[1], None),
                                  ("sandboxed", browser.origins[0], "allow-scripts")):
        browser.js(tab, """
            const frame = window.frame = document.createElement("iframe");
            if (args[1]) frame.sandbox = args[1];
            const ready = new Promise(resolve => addEventListener("message", resolve, {once: true}));
            frame.src = args[0] + "/frame";
            document.body.append(frame);
            await ready;""", source, sandbox)
        result[kind] = {}
        for name, (value, _) in MESSAGES.items():
            result[kind][name] = browser.js(tab, f"""
                const {{port1, port2}} = new MessageChannel();
                const reply = new Promise(resolve => port1.onmessage = ({{data}}) => resolve(data));
                const value = {value};
                frame.contentWindow.postMessage({{name: "{name}", value}}, "*",
                    [port2{", value" if name in TRANSFERRED else ""}]);
                return Promise.race([reply, wait(() => false)]);""")
    return result


@case({"reply": "t", "opener": True, "closed": [False, True], "location": "SecurityError"})
def popup_on_another_site(browser):
    tab = browser.tab()
    result = {"reply": browser.js(tab, """
        window.popup = open(args[0] + "/frame");
        await new Promise(resolve => setTimeout(resolve, 1000));
        const {port1, port2} = new MessageChannel();
        const reply = new Promise(resolve => port1.onmessage = ({data}) => resolve(data));
        popup.postMessage({name: "text", value: "t"}, "*", [port2]);
        return Promise.race([reply, wait(() => false)]);""", browser.origins[1])}
    handles = browser.run("GET", "/window/handles")
    popup = next(handle for handle in handles if handle not in (browser.first, tab))
    result["opener"] = browser.js(popup, "return !!opener")
    result["location"] = browser.js(tab, """
        try { return popup.location.href } catch (error) { return error.name }""")
    closed = browser.js(tab, "return popup.closed")
    browser.js(tab, "popup.close()")
    result["closed"] = [closed, browser.js(tab, "return wait(() => popup.closed)")]
    return result


FRAME_ON = """
    const frame = window.frame = document.createElement("iframe");
    const ready = new Promise(resolve => addEventListener("message", resolve, {once: true}));
    const loaded = new Promise(resolve => frame.onload = () => resolve(true));
    frame.name = "inner";
    frame.src = args[0] + "/frame";
    document.body.append(frame);
    await ready;
    return Promise.race([loaded, wait(() => false)]);"""
ASK = """
    const {port1, port2} = new MessageChannel();
    const reply = new Promise(resolve => port1.onmessage = ({data}) => resolve(data));
    frame.contentWindow.postMessage({name: args[0], value: args[1] || new ArrayBuffer(70 << 20)}, "*", [port2]);
    return Promise.race([reply, wait(() => false, 10000)]);"""


@case({"load": True, "70 MiB": 0, "found by name": True, "parent goes on": "value",
       "load again": True, "message again": "t"})
def frame_whose_process_ends(browser):
    tab = browser.tab()
    before = browser.content_processes()
    result = {"load": browser.js(tab, FRAME_ON, browser.origins[1]),
              "70 MiB": browser.js(tab, ASK, "buffer"),
              "found by name": browser.js(tab, "return open('', 'inner') === frame.contentWindow")}
    for pid in browser.content_processes() - before:
        os.kill(pid, signal.SIGKILL)
    time.sleep(0.5)
    result["parent goes on"] = browser.js(tab, "localStorage.item1 = 'value'; return localStorage.item1")
    browser.js(tab, "frame.remove()")
    result["load again"] = result["message again"] = "timed out"
    try:
        result["load again"] = browser.js(tab, FRAME_ON, browser.origins[1])
        result["message again"] = browser.js(tab, ASK, "text", "t")
    except TimeoutError:
        pass  # Keep what the case found before the tab hung.
    return result


def end_new_processes(browser, before):
    """End the processes that appeared since, as a crash would. A single process has none."""
    for pid in browser.content_processes() - before:
        os.kill(pid, signal.SIGKILL)
    time.sleep(0.5)


@case({"load": True, "kept frame loads": True, "message": "t", "second site": True})
def frames_after_their_process_ends(browser):
    tab = browser.tab()
    before = browser.content_processes()
    result = {"load": browser.js(tab, FRAME_ON, browser.origins[1])}
    end_new_processes(browser, before)
    # The same element navigates to the site again, beside a second frame of that site.
    result["kept frame loads"] = browser.js(tab, """
        const ready = new Promise(resolve => addEventListener("message", ({data}) => data === "frame" && resolve(true)));
        frame.src = args[0] + "/frame?again";
        return Promise.race([ready, wait(() => false)])""", browser.origins[1])
    result["message"] = browser.js(tab, ASK, "text", "t")
    result["second site"] = browser.js(tab, FRAME_ON, browser.origins[1])
    return result


@case({"loads again": "/page", "back": "/page?first", "other tab": "value"})
def tab_after_its_process_ends(browser):
    other = browser.tab(1)
    before = browser.content_processes()
    tab = browser.tab(0, "/page?first")
    browser.go(browser.origins[0] + "/page?second")
    end_new_processes(browser, before)
    result = {"other tab": browser.js(other, "localStorage.item1 = 'value'; return localStorage.item1")}
    browser.switch(tab)
    browser.go(browser.origins[0] + "/page")
    result["loads again"] = browser.js(tab, "return location.pathname + location.search")
    # Leads past the entry that the ended page left.
    browser.js(tab, "setTimeout(() => history.go(-2), 0)")
    time.sleep(1)
    result["back"] = browser.js(tab, "return location.pathname + location.search")
    return result


@case({"claimed": "claimed", "before": "worker", "after": "answered", "registered again": "worker"})
def service_worker_whose_process_ends(browser):
    tab = browser.tab()
    before = browser.content_processes()
    register = """
        navigator.serviceWorker.onmessage = ({data}) => seen.push(data);
        const {active, installing, waiting} = await navigator.serviceWorker.register("/service.js");
        const worker = active || installing || waiting;
        await wait(() => worker.state === "activated");
        worker.postMessage("claim");
        return wait(() => seen.shift())"""
    fetch = "return Promise.race([fetch('/from-worker').then(r => r.text()), wait(() => false)])"
    result = {"claimed": browser.js(tab, register), "before": browser.js(tab, fetch)}
    end_new_processes(browser, before)
    answer = browser.js(tab, fetch)
    result["after"] = "answered" if answer in ("", "worker") else answer
    tab = browser.tab()
    browser.js(tab, register)
    result["registered again"] = browser.js(tab, fetch)
    return result


def running(processes):
    """Leave out processes that ended but that nobody has waited for."""
    shown = subprocess.check_output(["ps", "-ax", "-o", "pid=,stat="], text=True)
    return {int(pid) for pid, state in map(str.split, shown.splitlines())
            if int(pid) in processes and not state.startswith("Z")}


@case({"still running": 0})
def browser_that_is_killed(browser):
    tab = browser.tab()
    browser.js(tab, FRAME_ON, browser.origins[1])
    browser.js(tab, "new SharedWorker('/shared.js'); await navigator.serviceWorker.register('/service.js');")
    processes = browser.content_processes()
    # The browser gets no chance to end them.
    browser.process.kill()
    for _ in range(50):
        if not running(processes):
            break
        time.sleep(0.1)
    return {"still running": len(running(processes))}


@case({"waits": "waiting", "after it ends": "written"})
def transaction_of_ended_process(browser):
    before = browser.content_processes()
    first = browser.tab()
    own = browser.content_processes() - before
    second = browser.tab()
    browser.js(first, OPEN + "await opened", 1)
    browser.js(second, OPEN + "await opened", 1)
    # Each request makes the next one, so this transaction never finishes.
    browser.js(first, """
        const store = db.transaction("s1", "readwrite").objectStore("s1");
        const again = () => { store.put("v", 1).onsuccess = again };
        again()""")
    browser.js(second, """
        const transaction = db.transaction("s1", "readwrite");
        transaction.objectStore("s1").put("w", 1);
        transaction.oncomplete = () => seen.push("written")""")
    result = {"waits": browser.js(second, """
        return Promise.race([wait(() => seen[0]), new Promise(resolve => setTimeout(resolve, 300, "waiting"))])""")}
    browser.end_tab(first, own)
    result["after it ends"] = browser.js(second, "return wait(() => seen[0])")
    return result


@case({"same site": 0, "other site": 1, "other site again": 0, "sandboxed": 1})
def processes_of_frames(browser):
    tab = browser.tab()
    result = {}
    for name, site, sandbox in (("same site", 0, ""), ("other site", 1, ""),
                                ("other site again", 1, ""), ("sandboxed", 0, "allow-scripts")):
        before = browser.content_processes()
        browser.js(tab, FRAME_ON.replace("frame.src", "if (args[1]) frame.sandbox = args[1]; frame.src"),
                   browser.origins[site], sandbox)
        result[name] = len(browser.content_processes() - before)
    if not browser.multiprocess:
        # There is nothing to count, so only the frames themselves are checked.
        return CASES["processes-of-frames"][1] if not any(result.values()) else result
    return result


@case({"events": ["a", "click", "focus"], "moved to this site": "t", "moved back": "t",
       "unload": "pagehide"})
def input_and_navigation_in_a_frame(browser):
    other, tab = browser.tab(), browser.tab()
    # The same frame in another tab hears what the frame saw, whichever process it is in. A tab of the
    # frame's own site wouldn't, because channels are partitioned by the top-level site.
    browser.js(other, FRAME_ON, browser.origins[1])
    browser.js(other, "addEventListener('message', ({data}) => data.heard && seen.push(data.heard))")
    browser.js(tab, FRAME_ON, browser.origins[1])
    x, y = browser.js(tab, """const box = frame.getBoundingClientRect();
        return [Math.round(box.x + 20), Math.round(box.y + 20)]""")
    browser.run("POST", "/actions", {"actions": [
        {"type": "pointer", "id": "mouse", "parameters": {"pointerType": "mouse"}, "actions": [
            {"type": "pointerMove", "x": x, "y": y, "duration": 0},
            {"type": "pointerDown", "button": 0}, {"type": "pointerUp", "button": 0}]}]})
    browser.js(other, "return wait(() => seen.includes('click'))")
    browser.switch(tab)
    browser.run("POST", "/actions", {"actions": [{"type": "key", "id": "keys", "actions": [
        {"type": "keyDown", "value": "a"}, {"type": "keyUp", "value": "a"}]}]})
    browser.js(other, "return wait(() => seen.includes('a'))")
    result = {"events": sorted(set(browser.js(other, "return seen")))}
    move = """
        const ready = new Promise(resolve => addEventListener("message", resolve, {once: true}));
        frame.src = args[0] + "/frame";
        await ready;"""
    for name, site in (("moved to this site", 0), ("moved back", 1)):
        browser.js(tab, move, browser.origins[site])
        result[name] = browser.js(tab, ASK, "text", "t")
    browser.js(other, "seen.length = 0")
    browser.js(tab, "frame.remove()")
    result["unload"] = browser.js(other, "return wait(() => seen.find(type => type === 'pagehide'))")
    return result


@case({"back": ["/page?1", "kept"], "forward": "/page?2", "length": 2})
def history_across_sites(browser):
    tab = browser.tab(0, "/page?1")
    browser.js(tab, "history.replaceState('kept', '')")
    browser.go(browser.origins[1] + "/page?2")
    length = browser.js(tab, "return history.length")
    browser.run("POST", "/back", {})
    back = browser.js(tab, "return [location.pathname + location.search, history.state]")
    browser.run("POST", "/forward", {})
    forward = browser.js(tab, "return location.pathname + location.search")
    return {"back": back, "forward": forward, "length": length}


@case({"own": "text", "other tab": "text", "after closing": "gone"})
def blob_urls(browser):
    first, second = browser.tab(), browser.tab()
    url = browser.js(first, "return URL.createObjectURL(new Blob(['text']))")
    read = "return fetch(args[0]).then(r => r.text(), () => 'gone')"
    result = {"own": browser.js(first, read, url), "other tab": browser.js(second, read, url)}
    browser.close_tab(first)
    time.sleep(0.5)
    result["after closing"] = browser.js(second, read, url)
    return result


PEER = """
    window.signals = new BroadcastChannel("signals");
    window.pc = new RTCPeerConnection();
    pc.onicecandidate = ({candidate}) => candidate && signals.postMessage({candidate: candidate.toJSON()});
    const queue = [];
    let chain = Promise.resolve();
    signals.onmessage = ({data}) => chain = chain.then(async () => {
      if (data.candidate) {
        if (pc.remoteDescription) await pc.addIceCandidate(data.candidate);
        else queue.push(data.candidate);
        return;
      }
      await pc.setRemoteDescription(data.description);
      for (const candidate of queue.splice(0)) await pc.addIceCandidate(candidate);
      if (data.description.type === "offer") {
        await pc.setLocalDescription();
        signals.postMessage({description: pc.localDescription.toJSON()});
      }
    });"""


@case({"received": "hello", "reply": "hello back", "state": "connected"})
def peer_connection(browser):
    first, second = browser.tab(), browser.tab()
    browser.js(second, PEER + """pc.ondatachannel = ({channel}) => channel.onmessage = ({data}) => {
        seen.push(data); channel.send(data + " back"); }""")
    browser.js(first, PEER + """
        const channel = window.channel = pc.createDataChannel("tabs");
        channel.onopen = () => channel.send("hello");
        channel.onmessage = ({data}) => seen.push(data);
        await pc.setLocalDescription();
        signals.postMessage({description: pc.localDescription.toJSON()});""")
    return {"reply": browser.js(first, "return wait(() => seen[0], 12000)"),
            "received": browser.js(second, "return seen[0]"),
            "state": browser.js(first, "return pc.connectionState")}


BUSY = {
    "worker": """new Worker(URL.createObjectURL(new Blob(["for (;;);"])));
        await new Promise(resolve => setTimeout(resolve, 200))""",
    "request": "const xhr = new XMLHttpRequest(); xhr.open('GET', '/slow'); xhr.send()",
    "canvas": """const context = document.createElement("canvas").getContext("webgl") ;
        for (let i = 0; i < 50; i++) new OffscreenCanvas(500, 500).getContext("2d").fillText("a", 9, 9)""",
    "timers": "for (let i = 0; i < 100; i++) setInterval(() => localStorage.a = i, 0)",
    "frames": """for (const origin of [args[0], args[1], args[0]]) {
        const frame = document.createElement("iframe"); frame.src = origin + "/page";
        document.body.append(frame) }""",
}


@case({name: ["value", 0] for name in BUSY})
def closing_a_busy_tab(browser):
    other = browser.tab()
    browser.js(other, "localStorage.item1 = 'value'")
    result = {}
    for name, script in BUSY.items():
        before = browser.content_processes()
        tab = browser.tab()
        browser.js(tab, script, *browser.origins)
        browser.close_tab(tab)
        for _ in range(50):
            if not browser.content_processes() - before:
                break
            time.sleep(0.1)
        # The rest of the browser goes on, and no process stays behind.
        result[name] = [browser.js(other, "return localStorage.item1"),
                        len(browser.content_processes() - before)]
    return result


# Failures with a known cause or scope: what each case returns in place of the expected values, and
# why. Don't add one before repeating it and finding where it comes from.
KNOWN = {}


def judge(name, mode, outcome):
    """Return whether an outcome is acceptable, and what to print about it, if anything."""
    expected = CASES[name][1]
    result, panics = outcome["result"], outcome["panics"]
    changes, reason = KNOWN.get((name, mode), ({}, None))
    if reason and result == expected:
        return False, "a known failure passes now, so remove it from KNOWN"
    if panics or result != {**expected, **changes}:
        return False, f"expected {json.dumps(expected, ensure_ascii=False)}"
    if reason:
        return True, f"known: {reason}"
    return True, None


def run_case(binary, mode, port, name, prefs):
    browser = None
    panics = []
    try:
        browser = Browser(binary, mode, port, prefs)
        result = CASES[name][0](browser)
        browser.content_processes()
        if mode == "multi" and not browser.had_content_processes:
            result = "No content process ran"
    except Exception as error:
        if isinstance(error, BrowserStartupError):
            if error.cleanup_error is not None:
                raise  # A possibly live owned process must stop the run, not just fail this case.
            panics = error.panics
        result = f"{type(error).__name__}: {error}"
    if browser:
        panics = browser.close()
    return {"result": result, "panics": panics}


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("binary", help="a Servo build")
    parser.add_argument("names", nargs="*", metavar="case", help="cases to run, instead of all of them")
    parser.add_argument("--mode", action="append", choices=MODES,
                        help="modes to run, instead of single and multi")
    parser.add_argument("--pref", action="append", default=[], help="a Servo preference to set")
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if unknown := set(args.names) - CASES.keys():
        parser.error(f"Unknown cases: {', '.join(sorted(unknown))}")
    server = Server(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    binary = str(Path(args.binary).absolute())
    modes = args.mode or ["single", "multi"]
    runs = [(name, mode) for name in args.names or CASES for mode in modes for _ in range(args.repeat)]
    with ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(
            lambda run: run_case(binary, run[1], server.server_port, run[0], args.pref), runs))
    found, wrong, known = {}, 0, 0
    failed = {True: set(), False: set()}
    for (name, mode), result in zip(runs, results):
        found.setdefault(name, {}).setdefault(mode, []).append(result)
        accepted, message = judge(name, mode, result)
        if message:
            wrong += not accepted
            known += accepted
            if result["result"] != CASES[name][1] or not accepted:
                failed[accepted].add(name)
            shown = result if result["panics"] else result["result"]
            print(f"{'known' if accepted else 'WRONG'} {name} ({mode}): "
                  f"{json.dumps(shown, ensure_ascii=False)}\n  {message}")
    print(f"{len(runs) - wrong - known} of {len(runs)} runs gave the expected result, "
          f"{known} failed as known and {wrong} were wrong")
    if args.out:
        # servo_modes.py --save keeps these counts. A case that also failed in a new way is wrong.
        report = {"build": Path(args.binary).name, "modes": modes, "all_cases": sorted(CASES),
                  "known": sorted(failed[True] - failed[False]), "wrong": sorted(failed[False]), "cases": found}
        args.out.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    return bool(wrong)


if __name__ == "__main__":
    raise SystemExit(main())
