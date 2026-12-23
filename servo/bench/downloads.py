"""Check the files that servoshell saves for downloads. WPT cannot see them.

Run from the repository root: downloads.py SERVO_CHECKOUT/target/release/STAGE [-- SERVOSHELL_ARGS]

Every case starts from an empty folder, runs a script in a page, and then compares all names and
bytes in the folder. The large, slow and broken cases also check what is on disk in between.
"""
import argparse
import functools
import hashlib
import http.client
import http.server
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse

LIMIT = 20  # Seconds to wait for the files of a case.
BLOCK = bytes(range(256)) * 256
SERVICE_WORKER = """addEventListener("fetch", event => {
  if (event.request.url.includes("/from-worker"))
    event.respondWith(new Response("from the worker", {headers: {
      "Content-Disposition": "attachment; filename=worker.txt"}}));
});"""


class Site(http.server.ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 100

    def __init__(self):
        super().__init__(("127.0.0.1", 0), Handler)
        self.origin = f"http://127.0.0.1:{self.server_port}"
        self.gate = threading.Event()
        self.sent = 0
        self.requests = []
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def handle_error(self, request, client_address):
        pass  # Browsers close connections.


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.reply(b"posted " + body, {"Content-Disposition": "attachment; filename=posted.txt"})

    def reply(self, body, headers=(), status=200):
        self.send_response(status)
        self.send_header("Content-Length", len(body))
        for name, value in dict(headers).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path, _, query = self.path.partition("?")
        query = dict(urllib.parse.parse_qsl(query, keep_blank_values=True))
        self.server.requests.append(path)
        headers = {}
        if "type" in query:
            headers["Content-Type"] = query["type"]
        if "disposition" in query:
            # http.server encodes headers as ISO-8859-1, so send the UTF-8 bytes of the text.
            headers["Content-Disposition"] = query["disposition"].encode().decode("latin-1")
        if "csp" in query:
            headers["Content-Security-Policy"] = query["csp"]
        if path in ("/page", "/frame"):
            return self.reply(b"<!doctype html><title>page</title>page", {"Content-Type": "text/html"})
        if path == "/worker.js":
            return self.reply(SERVICE_WORKER.encode(), {"Content-Type": "text/javascript"})
        if path == "/redirect":
            return self.reply(b"", {"Location": query["to"]}, 302)
        if path == "/gzip":
            import gzip
            return self.reply(gzip.compress(BLOCK * 20), {**headers, "Content-Encoding": "gzip"})
        if path == "/large":
            return self.stream(headers, int(query["blocks"]))
        if path == "/slow":
            return self.stream(headers, 40, stop_at=20)
        if path == "/broken":
            self.stream(headers, 40, stop_at=20, broken=True)
            self.close_connection = True
            return self.connection.shutdown(socket.SHUT_RDWR)
        body = query.get("body", "content of " + path).encode()
        self.reply(body, headers, int(query.get("status", 200)))

    def stream(self, headers, blocks, stop_at=None, broken=False):
        self.server.sent = 0
        self.send_response(200)
        self.send_header("Content-Length", blocks * len(BLOCK))
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        for index in range(blocks):
            if index == stop_at:
                self.wfile.flush()
                if not self.server.gate.wait(LIMIT) or broken:
                    return
            self.wfile.write(BLOCK)
            self.server.sent += len(BLOCK)


class Browser:
    def __init__(self, binary, directory, arguments, log):
        with socket.socket() as server:
            server.bind(("127.0.0.1", 0))
            self.port = server.getsockname()[1]
        env = {key: value for key, value in os.environ.items() if "proxy" not in key.lower()}
        env["RUST_LOG"] = "servoshell=info,servo=info"
        self.log = open(log, "wb")
        self.process = subprocess.Popen(
            [binary, f"--webdriver={self.port}", "--headless", f"--download-dir={directory}",
             "--enable-experimental-web-platform-features", "--pref=network_http_proxy_uri=",
             *arguments, "about:blank"],
            cwd=binary.parents[2], env=env, stdout=self.log, stderr=self.log)
        for _ in range(100):
            try:
                self.command("GET", "/status")
                break
            except OSError:
                time.sleep(0.1)
        self.session = "/session/" + self.command("POST", "/session", {"capabilities": {}})["sessionId"]

    def command(self, method, path, body=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=LIMIT)
        connection.request(method, path, None if body is None else json.dumps(body),
                           {"Content-Type": "application/json"})
        response = connection.getresponse()
        value = json.loads(response.read())["value"]
        if response.status != 200:
            raise RuntimeError(f"{method} {path}: {value}")
        return value

    def load(self, url):
        self.command("POST", self.session + "/url", {"url": url})

    def run(self, script, *args):
        return self.command("POST", self.session + "/execute/async",
                            {"script": "const done = arguments[arguments.length - 1];" + LIBRARY
                             + f"(async () => {{ {script} }})().then(done, e => done(String(e)))",
                             "args": args})

    def memory(self):
        """The resident memory of the browser and its content processes, in bytes."""
        total = 0
        parents = {}
        for status in Path("/proc").glob("[0-9]*/status"):
            try:
                fields = dict(line.split(":\t", 1) for line in status.read_text().splitlines()
                              if ":\t" in line)
            except OSError:
                continue
            parents[int(fields["Pid"])] = (int(fields["PPid"]), fields.get("VmRSS", "0 kB"))
        for pid, (parent, rss) in parents.items():
            while pid not in (0, self.process.pid):
                pid, parent = parent, parents.get(parent, (0, ""))[0]
            if pid == self.process.pid:
                total += int(rss.split()[0]) * 1024
        return total

    def kill(self):
        self.process.kill()
        self.process.wait()
        self.log.close()


LIBRARY = """
const [A, B] = [arguments[0], arguments[1]];
const link = (href, download, root = document) => {
  const a = root.createElement("a");
  a.href = href;
  if (download !== undefined) a.setAttribute("download", download);
  root.body.append(a);
  return a;
};
const at = (path, parameters = {}) => path + "?" + new URLSearchParams(parameters);
const attachment = (path, name, parameters = {}) => at(path, {
  disposition: "attachment" + (name === undefined ? "" : `; filename="${name}"`), ...parameters});
const frame = attributes => new Promise(resolve => {
  const iframe = document.createElement("iframe");
  for (const name in attributes) iframe.setAttribute(name, attributes[name]);
  iframe.onload = () => resolve(iframe);
  document.body.append(iframe);
});
const sleep = time => new Promise(resolve => setTimeout(resolve, time));
"""

# Each case is a script, and the names and contents that it saves.
CASES = {
    "link": ('link(at("/a.txt"), "b.txt").click();', {"b.txt": b"content of /a.txt"}),
    "link-url-name": ('link(at("/dir/a%20b.txt"), "").click();',
                      {"a b.txt": b"content of /dir/a%20b.txt"}),
    "link-changed-by-script": (
        'const a = link(at("/page")); a.href = at("/a.txt"); a.download = "wrong"; '
        'a.download = "right.txt"; a.click();', {"right.txt": b"content of /a.txt"}),
    "area": ('const area = document.createElement("area"); area.href = "/a.txt"; '
             'area.download = "b.txt"; document.body.append(area); area.click();',
             {"b.txt": b"content of /a.txt"}),
    "link-to-page-type": ('link("/page", "").click();',
                          {"page.html": b"<!doctype html><title>page</title>page"}),
    "link-cross-origin": ('link(B + at("/a.exe"), "b.exe").click();', {"download": b"content of /a.exe"}),
    "link-cross-origin-attachment": ('link(B + attachment("/a.txt"), "b.txt").click();',
                                     {"b.txt": b"content of /a.txt"}),
    "link-cross-origin-attachment-name": ('link(B + attachment("/a.txt", "c.txt"), "b.txt").click();',
                                          {"c.txt": b"content of /a.txt"}),
    "link-same-origin-header-name": (
        'link(at("/a.txt", {disposition: "inline; filename=c.txt"}), "b.txt").click();',
        {"c.txt": b"content of /a.txt"}),
    "link-redirect": ('link(at("/redirect", {to: "/a.txt"}), "").click();',
                      {"a.txt": b"content of /a.txt"}),
    "link-redirect-cross-origin": ('link(at("/redirect", {to: B + "/a.txt"}), "b.txt").click();',
                                   {"download": b"content of /a.txt"}),
    "blob": ('const url = URL.createObjectURL(new Blob(["blob ", new Uint8Array([0, 255])])); '
             'link(url, "b.bin").click(); URL.revokeObjectURL(url);', {"b.bin": b"blob \0\xff"}),
    "blob-no-name": ('link(URL.createObjectURL(new Blob(["{}"], {type: "application/json"})), "").click();',
                     {"download.json": b"{}"}),
    "data": ('link("data:text/csv,a%2Cb", "b.csv").click(); link("data:text/csv,c", "").click();',
             {"b.csv": b"a,b", "download.csv": b"c"}),
    "navigation": ('location.href = attachment("/a", "b.html", {type: "text/html"});',
                   {"b.html": b"content of /a"}),
    "navigation-no-name": ('location.href = B + attachment("/a.txt");', {"a.txt": b"content of /a.txt"}),
    "navigation-link": ('link(B + attachment("/a", "b.txt")).click();', {"b.txt": b"content of /a"}),
    "navigation-redirect": ('location.href = at("/redirect", {to: B + attachment("/a", "b.txt")});',
                            {"b.txt": b"content of /a"}),
    "navigation-post": ('const form = document.createElement("form"); form.method = "POST"; '
                        'form.action = "/post"; form.innerHTML = "<input name=a value=b>"; '
                        'document.body.append(form); form.submit();', {"posted.txt": b"posted a=b"}),
    "navigation-iframe": ('(await frame({src: "/frame"})).contentWindow.location = attachment("/a", "b.txt");',
                          {"b.txt": b"content of /a"}),
    "iframe-src": ('const f = document.createElement("iframe"); f.src = attachment("/a", "b.txt"); '
                   'document.body.append(f);', {"b.txt": b"content of /a"}),
    "window-open": ('const w = open(attachment("/a", "b.txt")); await sleep(1500); w && w.close();',
                    {"b.txt": b"content of /a"}),
    "target-blank": ('const w = open("/page", "named"); await sleep(500); '
                     'const a = link(attachment("/a", "b.txt")); a.target = "named"; a.click(); '
                     'await sleep(1000); w.close();', {"b.txt": b"content of /a"}),
    "gzip": ('location.href = attachment("/gzip", "b.bin");', {"b.bin": BLOCK * 20}),
    "empty": ('link(at("/a", {body: ""}), "empty.txt").click();', {"empty.txt": b""}),
    "same-name": ('for (const body of "123") { link(at("/a", {body}), "a.txt").click(); await sleep(300); }',
                  {"a.txt": b"1", "a (1).txt": b"2", "a (2).txt": b"3"}),
    "many": ('for (let i = 0; i < 40; i++) link(at("/a", {body: i}), `${i}.txt`).click();',
             {f"{i}.txt": str(i).encode() for i in range(40)}),
    "service-worker-navigation": (
        'await navigator.serviceWorker.register("/worker.js"); await navigator.serviceWorker.ready; '
        'location.href = "/from-worker";', {"worker.txt": b"from the worker"}),
    "sandbox-allowed": ('const f = await frame({src: "/frame", sandbox: "allow-downloads allow-same-origin"}); '
                        'link("/a.txt", "b.txt", f.contentDocument).click(); '
                        'await sleep(300); link(attachment("/a", "c.txt"), undefined, f.contentDocument).click();',
                        {"b.txt": b"content of /a.txt", "c.txt": b"content of /a"}),
    "csp-sandbox-allowed": ('location.href = attachment("/a", "b.txt", {csp: "sandbox allow-downloads"});',
                            {"b.txt": b"content of /a"}),
    # Names. "\x7f" and other control characters, separators, reserved names and long names.
    "hostile-attribute": (
        'const names = ["../../up.txt", "/etc/passwd", "..\\\\..\\\\up.txt", ".hidden", "CON", "a\\n\\0b.txt", '
        '"..", "x\\u202etxt.exe", "C:\\\\a.txt", "~/.ssh/key", "é€🦀.txt", " a . ", "a.lnk", "%2e%2e%2fa"]; '
        'for (const name of names) { link(at("/a", {body: name.length}), name).click(); await sleep(50); }',
        {"_.._up.txt": b"12", "_etc_passwd": b"11", "_.._up (1).txt": b"12", "hidden": b"7", "_CON": b"3",
         "ab.txt": b"8", "download": b"2", "xtxt.exe": b"9", "C__a.txt": b"8", "~_.ssh_key": b"10",
         "é€🦀.txt": b"8", "a": b"5", "a.lnk.download": b"5", "%2e%2e%2fa": b"10"}),
    "hostile-header": (
        'for (const name of ["../../up.txt", "/etc/passwd", "nul.txt"]) '
        '{ location.href = B + attachment("/a", name); await sleep(300); }'
        'location.href = at("/a", {disposition: "attachment; filename*=UTF-8\'\'..%2F%00%E2%82%AC.txt"});',
        {"_.._up.txt": b"content of /a", "_etc_passwd": b"content of /a", "_nul.txt": b"content of /a",
         "_€.txt": b"content of /a"}),
    "long-name": ('link("/a", "n".repeat(100000) + ".txt").click(); await sleep(300); '
                  'link("/a", "€".repeat(3000)).click();',
                  {"n" * 196 + ".txt": b"content of /a", "€" * 66: b"content of /a"}),
    # Nothing is saved.
    "canceled-click": ('const a = link("/a", "b"); a.onclick = e => e.preventDefault(); a.click();', {}),
    "canceled-navigate-event": ('navigation.onnavigate = e => e.preventDefault(); link("/a", "b").click();', {}),
    "status-404": ('link(at("/a", {status: 404}), "b").click(); '
                   'location.href = attachment("/a", "b", {status: 404});', {}),
    "no-connection": ('link("http://127.0.0.1:1/a", "b").click(); link("http://127.0.0.1:9/a", "b").click();', {}),
    "sandbox-blocked": ('const f = await frame({src: "/frame", sandbox: "allow-same-origin"}); '
                        'link("/a.txt", "b.txt", f.contentDocument).click(); '
                        'await sleep(300); link(attachment("/a", "c.txt"), undefined, f.contentDocument).click(); '
                        'await sleep(300); f.contentWindow.location = attachment("/a", "d.txt");', {}),
    "sandbox-popup-blocked": (
        'const f = await frame({src: "/frame", sandbox: "allow-same-origin allow-scripts allow-popups '
        'allow-popups-to-escape-sandbox"}); const url = attachment("/a", "b.txt"); '
        'f.contentWindow.setTimeout(`opened = open("${url}")`, 0); '
        'await sleep(1000); f.contentWindow.opened.close();', {}),
    "csp-sandbox-blocked": ('location.href = attachment("/a", "b.txt", {csp: "sandbox allow-scripts"});', {}),
    "object-and-embed": ('for (const [tag, name] of [["object", "data"], ["embed", "src"]]) {'
                         'const e = document.createElement(tag); e[name] = attachment("/a", "b.txt"); '
                         'document.body.append(e); }', {}),
    "fetch-is-not-a-download": ('return await (await fetch(attachment("/a", "b.txt"))).text();', {}),
}


def contents(directory):
    result = {}
    for path in directory.rglob("*"):
        if path.is_file():
            try:
                result[str(path.relative_to(directory))] = path.read_bytes()
            except FileNotFoundError:
                pass  # Renamed.
    return result


def wait_until(condition, limit=LIMIT):
    end = time.monotonic() + limit
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.05)
    return bool(condition())


def describe(files):
    return {name: data if len(data) < 40 else f"{len(data)} bytes" for name, data in sorted(files.items())}


class Checks:
    def __init__(self, browser, a, b, directory):
        self.browser, self.a, self.b, self.directory = browser, a, b, directory

    def reset(self):
        for path in self.directory.iterdir():
            path.unlink()
        self.a.gate.clear()
        self.browser.load(self.a.origin + "/page")

    def run(self, script):
        return self.browser.run(script, self.a.origin, self.b.origin)

    def simple(self, script, expected):
        value = self.run("window.marker = 1;" + script)
        if value is not None and not str(value).startswith("content of"):
            return f"script: {value}"
        if expected:
            wait_until(lambda: contents(self.directory) == expected)
        time.sleep(0.2 if expected else 1.5)
        files = contents(self.directory)
        if files != expected:
            return f"saved {describe(files)}, expected {describe(expected)}"
        if self.run("return window.marker + location.pathname;") != "1/page":
            return "the page was replaced"

    def existing_files(self):
        outside = self.directory.parent / "outside"
        (self.directory / "a.txt").write_bytes(b"mine")
        (self.directory / "b.txt").symlink_to(outside)
        (self.directory / "c.txt.part").symlink_to(outside)
        self.run('for (const n of "abc") link("/" + n, n + ".txt").click();')
        wait_until(lambda: len(contents(self.directory)) == 4)
        time.sleep(0.3)
        files = contents(self.directory)
        expected = {"a.txt": b"mine", "a (1).txt": b"content of /a", "b (1).txt": b"content of /b",
                    "c.txt": b"content of /c"}
        if files != expected or outside.exists():
            return f"saved {describe(files)}, wrote through a link: {outside.exists()}"

    def start_slow(self, script):
        """Start a download that stops in the middle, and wait for the data so far."""
        self.run(script)
        part = self.directory / "slow.bin.part"
        if not wait_until(lambda: part.exists() and part.stat().st_size == 20 * len(BLOCK)):
            return f"no incomplete file: {describe(contents(self.directory))}"
        if (self.directory / "slow.bin").exists():
            return "the incomplete file has the final name"

    def finish_slow(self):
        self.a.gate.set()
        wait_until(lambda: contents(self.directory) == {"slow.bin": BLOCK * 40})
        files = contents(self.directory)
        if files != {"slow.bin": BLOCK * 40}:
            return f"saved {describe(files)}"

    SLOW_LINK = 'link("/slow", "slow.bin").click();'
    SLOW_NAVIGATION = 'location.href = attachment("/slow", "slow.bin");'

    def slow_then_navigate(self, script):
        return self.start_slow(script) or self.browser.load(self.b.origin + "/page") or self.finish_slow()

    def slow_then_stop(self, script):
        return self.start_slow(script) or self.run("window.stop();") or self.finish_slow()

    def slow_then_close(self, script):
        browser = self.browser
        window = browser.command("GET", browser.session + "/window")
        other = browser.command("POST", browser.session + "/window/new", {"type": "tab"})["handle"]
        browser.command("POST", browser.session + "/window", {"handle": other})
        browser.load(self.a.origin + "/page")
        error = self.start_slow(script)
        browser.command("DELETE", browser.session + "/window")
        browser.command("POST", browser.session + "/window", {"handle": window})
        time.sleep(0.5)
        return error or self.finish_slow()

    def close_before_response(self):
        """The page closes before the headers arrive. A new page could cancel an old request."""
        self.run('link("/slow", "slow.bin").click();')
        self.browser.load("about:blank")
        return self.finish_slow()

    def broken(self, script):
        error = self.start_slow(script)
        self.a.gate.set()
        wait_until(lambda: not contents(self.directory))
        files = contents(self.directory)
        return error or (f"left {describe(files)}" if files else None)

    def large(self, script, blocks):
        size = blocks * len(BLOCK)
        self.run(script % {"blocks": blocks})
        before = most = self.browser.memory()
        target = self.directory / "large.bin"
        while not target.exists() and wait_until(lambda: any(self.directory.iterdir())):
            most = max(most, self.browser.memory())
            time.sleep(0.02)
            if self.a.sent == size and not wait_until(lambda: target.exists() and target.stat().st_size):
                return f"not saved: {[path.name for path in self.directory.iterdir()]}"
        if not wait_until(lambda: target.exists() and target.stat().st_size == size, 5):
            return "wrong size"
        expected = hashlib.sha256()
        for _ in range(blocks):
            expected.update(BLOCK)
        with target.open("rb") as file:
            if hashlib.file_digest(file, "sha256").digest() != expected.digest():
                return "wrong content"
        print(f"     {size / 1e6:.0f} MB, memory grew by {(most - before) / 1e6:.0f} MB")
        if most - before > 100e6:
            return f"memory grew by {(most - before) / 1e6:.0f} MB"

    def exit_during_download(self):
        """This ends the browser, so it is the last check."""
        error = self.start_slow(self.SLOW_LINK)
        self.browser.command("DELETE", self.browser.session + "/servo/shutdown")
        try:
            self.browser.process.wait(LIMIT)
        except subprocess.TimeoutExpired:
            return "did not exit"
        files = contents(self.directory)
        return error or (f"left {describe(files)}" if files else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--case", action="append", help="run only cases whose name contains this")
    parser.add_argument("--blocks", type=int, default=16384, help="size of the large file in 64 KiB")
    parser.add_argument("arguments", nargs="*", default=["--temporary-storage"],
                        help="arguments for servoshell instead of --temporary-storage")
    args = parser.parse_args()

    root = Path(tempfile.mkdtemp(prefix="servo-downloads-"))
    directory = root / "new" / "folder"
    a, b = Site(), Site()
    log = root / "log"
    browser = Browser(args.binary.resolve(), directory, args.arguments, log)
    checks = Checks(browser, a, b, directory)
    cases = {name: functools.partial(checks.simple, *case) for name, case in CASES.items()}
    cases["existing-files"] = checks.existing_files
    for kind, script in ("link", checks.SLOW_LINK), ("navigation", checks.SLOW_NAVIGATION):
        cases[f"{kind}-then-navigate"] = functools.partial(checks.slow_then_navigate, script)
        cases[f"{kind}-then-stop"] = functools.partial(checks.slow_then_stop, script)
        cases[f"{kind}-then-close"] = functools.partial(checks.slow_then_close, script)
        cases[f"{kind}-broken"] = functools.partial(
            checks.broken, script.replace("/slow", "/broken"))
    cases["link-then-close-at-once"] = checks.close_before_response
    cases["large-link"] = functools.partial(
        checks.large, 'link("/large?blocks=%(blocks)d", "large.bin").click();', args.blocks)
    cases["large-navigation"] = functools.partial(
        checks.large, 'location.href = attachment("/large", "large.bin", {blocks: %(blocks)d});', args.blocks)
    cases["exit"] = checks.exit_during_download

    failures = 0
    directory.mkdir(parents=True)
    try:
        for name, check in cases.items():
            if args.case and not any(part in name for part in args.case):
                continue
            try:
                checks.reset()
                error = check()
            except (OSError, RuntimeError) as exception:
                error = repr(exception)
            failures += bool(error)
            print(f"{'FAIL' if error else 'PASS'} {name}{f': {error}' if error else ''}", flush=True)
            if browser.process.poll() is not None and name != "exit":
                print("CRASH")
                return 1
        extra = [path for path in root.rglob("*") if path.is_file() and path != log]
        if set(extra) - set(directory.iterdir()):
            print("FAIL files outside the folder:", extra)
            failures += 1
        panics = re.findall(rb"^.*panicked at.*$", log.read_bytes(), re.M)
        if panics:
            print("FAIL", *panics)
            failures += 1
        print(f"{failures} failures")
        return bool(failures)
    finally:
        browser.kill()
        if failures:
            print("Log:", log)
        else:
            shutil.rmtree(root)


if __name__ == "__main__":
    sys.exit(main())
