"""Check from outside whether a browser keeps sites in separate, restricted processes.

Loads local pages over WebDriver, and reads which content processes hold them and what the kernel
reports about each from /proc. It never acts from inside a content process, so a passing check means
that a protection is in place and not that it withstands an attack. Linux only, about 30 seconds:

servo_isolation.py path/to/servoshell --name STAGE --out isolation.json

--browser chromium drives Chromium through chromedriver, as a control for the checks.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import http.client
import http.server
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import ssl
import subprocess
import tempfile
import threading
import time

LIMIT = 8  # Seconds before a page counts as not loaded.
# Each subdomain of localhost is a site of its own.
SITES = tuple(f"site{number}.localhost" for number in range(30))
SERVO_MODES = {"default": [], "multiprocess": ["--multiprocess"], "sandbox": ["--multiprocess", "--sandbox"]}
NAMESPACES = ("net", "pid")

# Each asks for a new process, or none, when the second page joins the first.
SEPARATION = {
    "tabs on two sites": 1,
    "cross-site frame": 1,
    "frames on two other sites": 2,
    "sandboxed frame": 1,
    "http page with an https frame": 1,
    "same tab, next site": 1,
    "redirect to another site": 1,
    "frame redirected to another site": 1,
}
PROTECTION = ("system call filter", "no new privileges", "own network", "own process list", "own file system root")


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        path, _, target = self.path.partition("?to=")
        if path == "/redirect":
            self.send_response(302)
            self.send_header("Location", target)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        body = b"<!doctype html><title>page</title><p>page</p>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def serve(certificate=None):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.handle_error = lambda *args: None  # Ended processes reset their connections.
    if certificate:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(certificate)
        server.socket = context.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server.server_port


def free_port():
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        return server.getsockname()[1]


def process_table():
    """Map each process to its parent, state and command line."""
    table = {}
    for entry in Path("/proc").iterdir():
        if entry.name.isdigit():
            try:
                stat = (entry / "stat").read_text().rpartition(")")[2].split()
                command = (entry / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")
            except OSError:
                continue  # It ended meanwhile.
            table[int(entry.name)] = int(stat[1]), stat[0], command, int(stat[-1])
    return table


def descendants(table, root):
    found, last = {root}, 0
    while len(found) != last:
        last = len(found)
        found |= {pid for pid, row in table.items() if row[0] in found}
    return found


def describe(pid):
    """Return what the kernel reports about a process, beside this script's own values."""
    status = dict(line.split(":\t", 1) for line in Path(f"/proc/{pid}/status").read_text().splitlines()
                  if ":\t" in line)
    own = {name: os.readlink(f"/proc/{pid}/ns/{name}") != os.readlink(f"/proc/self/ns/{name}")
           for name in NAMESPACES}
    return {"seccomp": int(status["Seccomp"]), "no_new_privs": int(status["NoNewPrivs"]), **own,
            "root": os.readlink(f"/proc/{pid}/root") != os.readlink("/proc/self/root")}


def judge_separation(added):
    """A check holds if at least as many processes appeared as the pages call for.

    One whose page didn't load has no result, so that a broken run can't look like a weak browser."""
    return {name: added[name] >= need if name in added else None for name, need in SEPARATION.items()}


def judge_protection(loaded, processes):
    """A protection holds if every content process has it. Without a page there is no result."""
    def every(test):
        return all(test(row) for row in processes) if loaded and processes else None
    return dict(zip(PROTECTION, (
        every(lambda row: row["seccomp"] == 2), every(lambda row: row["no_new_privs"] == 1),
        every(lambda row: row["net"]), every(lambda row: row["pid"]), every(lambda row: row["root"]))))


class Browser:
    def __init__(self, binary, kind, flags):
        self.kind, self.port, self.session = kind, free_port(), None
        self.profile = Path(tempfile.mkdtemp())
        hosts = self.profile / "hosts"
        hosts.write_text("".join(f"127.0.0.1 {site}\n" for site in SITES))
        env = {key: value for key, value in os.environ.items() if "proxy" not in key.lower()}
        env["HOST_FILE"] = str(hosts)
        capabilities = {}
        if kind == "servo":
            command = [binary, f"--webdriver={self.port}", "--headless", "--temporary-storage",
                       "--ignore-certificate-errors", *flags, "about:blank"]
        else:
            command = ["chromedriver", f"--port={self.port}"]
            # The spare renderer appears at any time, which would hide what a page needed.
            capabilities = {"acceptInsecureCerts": True, "goog:chromeOptions": {
                "binary": binary, "args": ["--headless=new", f"--user-data-dir={self.profile}/data",
                                           "--disable-features=SpareRendererForSitePerProcess", *flags]}}
        self.log = open(self.profile / "log", "w+")
        self.process = subprocess.Popen(command, env=env, stdout=self.log, stderr=self.log,
                                        start_new_session=True)
        self.capabilities = {"capabilities": {"alwaysMatch": capabilities}}

    def start(self):
        for _ in range(100):
            try:
                self.command("GET", "/status")
                break
            except OSError:
                time.sleep(0.1)
        self.session = "/session/" + self.command("POST", "/session", self.capabilities)["sessionId"]

    def command(self, method, path, body=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=LIMIT)
        connection.request(method, path, None if body is None else json.dumps(body),
                           {"Content-Type": "application/json"})
        response = connection.getresponse()
        value = json.loads(response.read())["value"]
        if response.status != 200:
            raise RuntimeError(f"{value['error']}: {value['message'][:200]}")
        return value

    def run(self, method, path, body=None):
        return self.command(method, self.session + path, body)

    def go(self, url):
        self.run("POST", "/url", {"url": url})
        text = self.js("return document.body.textContent")
        if text != "page":
            raise RuntimeError(f"{url} did not load: {text[:80]!r}")

    def tab(self, url):
        handle = self.run("POST", "/window/new", {"type": "tab"})["handle"]
        self.run("POST", "/window", {"handle": handle})
        self.go(url)

    def js(self, script, *args):
        return self.run("POST", "/execute/sync", {"script": script, "args": list(args)})

    def frame(self, url, sandbox=False):
        self.run("POST", "/execute/async", {"args": [url, sandbox], "script": """
            const [url, sandbox, done] = arguments;
            const frame = document.createElement("iframe");
            if (sandbox) frame.sandbox = "";
            frame.onload = () => done();
            frame.src = url;
            document.body.append(frame);"""})

    def content(self):
        """Return the live content processes, and the signals that ended the others."""
        mark = "--content-process" if self.kind == "servo" else "--type=renderer"
        table = process_table()
        family = descendants(table, self.process.pid)
        live = {pid for pid in family if mark in table[pid][2] and table[pid][1] != "Z"}
        # Servo doesn't collect a sandboxed process, so root can still read the signal that ended it.
        ended = sorted(table[pid][3] & 127 for pid in family
                       if self.kind == "servo" and table[pid][1] == "Z")
        return live, [signal.Signals(number).name if number else "unknown" for number in ended]

    def close(self):
        try:
            if self.session:
                self.command("DELETE", self.session)
        except (OSError, RuntimeError, http.client.HTTPException):
            pass
        family = descendants(process_table(), self.process.pid)
        for pid in family:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        self.process.wait()
        self.log.close()
        shutil.rmtree(self.profile, ignore_errors=True)


def separation(browser, plain, secure):
    """Count the content processes that each kind of page adds."""
    # A process may outlive its page and be used again for its site, so every step gets new sites.
    sites = iter(SITES[1:])
    new = lambda: f"http://{next(sites)}:{plain}/"
    steps = {
        "same-site frame": lambda host: browser.frame(f"http://{host}:{plain}/frame"),
        "tabs on two sites": lambda host: browser.tab(new()),
        "cross-site frame": lambda host: browser.frame(new()),
        "frames on two other sites": lambda host: (browser.frame(new()), browser.frame(new())),
        # A frame with the URL of its parent wouldn't load.
        "sandboxed frame": lambda host: browser.frame(f"http://{host}:{plain}/frame", True),
        "http page with an https frame": lambda host: browser.frame(f"https://{host}:{secure}/"),
        "same tab, next site": lambda host: browser.go(new()),
        "redirect to another site": lambda host: browser.go(f"http://{host}:{plain}/redirect?to={new()}"),
        "frame redirected to another site": lambda host: browser.frame(
            f"http://{host}:{plain}/redirect?to={new()}"),
    }
    added, errors = {}, {}
    for name, step in steps.items():
        try:
            host = next(sites)
            browser.tab(f"http://{host}:{plain}/")
            time.sleep(0.5)  # Let the processes of the last step end.
            before = browser.content()[0]
            step(host)
            time.sleep(0.5)
            added[name] = len(browser.content()[0] - before)
        except (OSError, RuntimeError) as error:
            errors[name] = str(error)[:200]
    return added, errors


def measure(binary, kind, mode, flags, plain, secure):
    result = {"flags": flags, "error": None}
    browser = Browser(binary, kind, flags)
    try:
        browser.start()
        browser.tab(f"http://{SITES[0]}:{plain}/")
        loaded = True
    except (OSError, RuntimeError) as error:
        loaded, result["error"] = False, f"{type(error).__name__}: {error}"[:200]
    try:
        live, result["ended"] = browser.content()
        result["processes"] = [describe(pid) for pid in sorted(live)]
        result["protection"] = judge_protection(loaded, result["processes"])
        if loaded:
            result["added"], result["errors"] = separation(browser, plain, secure)
        result["separation"] = judge_separation(result.get("added", {}))
    finally:
        browser.close()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("binary")
    parser.add_argument("--browser", choices=("servo", "chromium"), default="servo")
    parser.add_argument("--name", required=True, help="the stage or version to record")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    binary = str(Path(args.binary).absolute())
    modes = SERVO_MODES if args.browser == "servo" else {"default": []}
    with tempfile.TemporaryDirectory() as directory:
        certificate = Path(directory) / "certificate.pem"
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2",
                        "-subj", f"/CN={SITES[0]}", "-addext", f"subjectAltName=DNS:{SITES[0]}",
                        "-keyout", certificate, "-out", f"{certificate}.crt"], check=True, capture_output=True)
        certificate.write_text(certificate.read_text() + Path(f"{certificate}.crt").read_text())
        plain, secure = serve(), serve(certificate)
        with ThreadPoolExecutor() as pool:
            runs = {mode: pool.submit(measure, binary, args.browser, mode, flags, plain, secure)
                    for mode, flags in modes.items()}
            found = {mode: run.result() for mode, run in runs.items()}
    for mode, result in found.items():
        for group in ("separation", "protection"):
            held = result[group]
            print(f"{mode} {group}: {sum(map(bool, held.values()))} of {len(held)}" + "".join(
                f"\n  {'no' if value is False else 'not measured'}: {name}"
                for name, value in held.items() if not value))
        if result["error"]:
            print(f"  {result['error']}; content processes ended by {result['ended']}")
    if args.out:
        report = {"browser": args.browser, "build": args.name, "modes": found}
        args.out.write_text(json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    main()
