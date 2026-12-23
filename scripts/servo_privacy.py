"""Run PrivacyTests in Servo and other browsers against servers on this machine.

  servo_privacy.py --tests .runs/privacytests \\
      --browser servo=CHECKOUT/target/release/STAGE --browser base=CHECKOUT/target/release/base \\
      --browser chrome=/usr/bin/google-chrome --report run.json
  servo_privacy.py --summary run.json
  servo_privacy.py --save STAGE run.json

The first run fetches the pinned PrivacyTests revision and the packages its servers need. Its
pages and servers run unchanged. The browsers send every request to a proxy here, which answers
for the hosts the tests name, so nothing reaches the network. A browser named chrome needs
chromedriver on the path. Any other name is a Servo build.

The tests in LEFT_OUT need a real network, HTTP/3 or several machines, and are not run or counted.

A saved report names the patched build servo, the unpatched one base, and chrome. Its results
are preliminary: servo/notes/privacy-checks.md says why.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timezone
import base64
import hashlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import platform
import select
import shutil
import signal
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import parse_qs, quote, urlsplit

from servo_score import DATA, PINS, RESULTS
from servo_sites import command, free_port, launch, version

SOURCE = "https://github.com/privacytests/privacytests.org.git"
REVISION = "32a4bbe7820059061d48d74c46ea3097adc15862"
PACKAGES = ("express@4.22.3", "cors@2.8.6", "uuid@8.3.2", "expiry-map@2.0.0", "idb-keyval@3.2.0")
PRELOAD = DATA / "bench/privacy/local.js"
SAVED = RESULTS / "privacy.json"

FILES, LIVE, RESULTS_PORT = "files", 3333, 3335
# The ports of the servers that end TLS themselves.
DIRECT = {("tls.privacytests2.org", 8900), ("h1.privacytests2.org", 8901), ("h2.privacytests2.org", 8902)}
FIRST, SECOND, THIRD = ("test-pages.privacytests.org", "test-pages.privacytests2.org", "test-pages.privacytests3.org")
UPGRADABLE = "upgradable.privacytests2.org"
INSECURE = ("insecure.privacytests2.org", "insecure.privacytests3.org")
HSTS = "hsts.privacytests2.org"
RESULTS_HOST = "results.privacytests.org"
ADDRESS = "203.0.113.7"  # Reserved for documentation.
# The other services the pages ask.
OUTSIDE = {
    "ipv4.wtfismyip.com": json.dumps({"YourFuckingIPAddress": ADDRESS}).encode(),
    "onionoo.torproject.org": b'{"relays": []}',
    "encryptedsni.com": b"sni=plaintext\n",
}
TYPES = {".js": "application/javascript", ".mjs": "application/javascript", ".css": "text/css",
         ".json": "application/json", ".png": "image/png", ".svg": "image/svg+xml"}
LEFT_OUT = {
    "H3 connection": "needs a server with HTTP/3",
    "Alt-Svc": "needs a server with HTTP/3",
    "Stream isolation": "needs Tor",
    "Tor enabled": "needs the real network",
    "IP address hidden": "needs the real network",
    "ECH enabled": "needs the real network and DNS",
}
# The order of the published tables.
CATEGORIES = {
    "supercookies": "State partitioning",
    "navigation": "Navigation tracking",
    "https": "HTTPS",
    "misc": "Global Privacy Control",
    "query": "Tracking query parameters",
    "trackers": "Tracker blocking",
    "tracker_cookies": "Tracker cookies",
}
OUTCOMES = ("pass", "fail", "unsupported", "inconclusive")


def prepare(folder):
    """Fetch the pinned tests and the packages their servers use."""
    if not (folder / ".git").exists():
        subprocess.run(["git", "init", "-q", folder], check=True)
        subprocess.run(["git", "-C", folder, "fetch", "-q", "--depth=1", SOURCE, REVISION], check=True)
        subprocess.run(["git", "-C", folder, "checkout", "-q", "--detach", REVISION], check=True)
    head = subprocess.run(["git", "-C", folder, "rev-parse", "HEAD"], check=True, capture_output=True, text=True)
    changes = subprocess.run(["git", "-C", folder, "status", "--porcelain", "-uno"], check=True,
                             capture_output=True, text=True)
    if head.stdout.strip() != REVISION or changes.stdout:
        raise ValueError(f"{folder} is not a clean checkout of {REVISION}")
    if not (folder / "node_modules/idb-keyval").exists():
        subprocess.run(["npm", "install", "--prefix", folder, "--no-save", "--no-package-lock", "--ignore-scripts",
                        "--no-audit", "--no-fund", "--silent", *PACKAGES], check=True)


def certificates(folder, hosts):
    """Make an authority and one certificate for every host. Return the hash of its key for Chrome."""
    def openssl(*args):
        return subprocess.run(["openssl", *map(str, args)], check=True, capture_output=True).stdout

    ca, cakey, leaf, key, request, names = (folder / name for name in
                                            ("ca.pem", "ca.key", "leaf.pem", "leaf.key", "leaf.csr", "names"))
    openssl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", 30, "-subj", "/CN=Local privacy tests",
            "-keyout", cakey, "-out", ca)
    openssl("req", "-newkey", "rsa:2048", "-nodes", "-subj", "/CN=privacytests.org", "-keyout", key, "-out", request)
    names.write_text("subjectAltName=" + ",".join(f"DNS:{host}" for host in sorted(hosts))
                     + "\nbasicConstraints=CA:FALSE\nextendedKeyUsage=serverAuth\n")
    openssl("x509", "-req", "-in", request, "-CA", ca, "-CAkey", cakey, "-days", 30, "-extfile", names, "-out", leaf)
    der = folder / "key.der"
    openssl("pkey", "-in", key, "-pubout", "-outform", "DER", "-out", der)
    return base64.b64encode(hashlib.sha256(der.read_bytes()).digest()).decode()


def tracker_hosts(tests):
    return {urlsplit(tracker["url"]).hostname for tracker in json.loads((tests / "static/trackers.json").read_text())}


def route(scheme, host, path):
    """Say what answers a request, as the nginx configuration of PrivacyTests does.

    The answer is a status or a folder or port, with the path to use there and the headers to add.
    """
    if host in (FIRST, SECOND, THIRD, RESULTS_HOST) and scheme == "http":
        return 301, None, {"Location": f"https://{host}{path}"}
    if host == RESULTS_HOST:
        return RESULTS_PORT, path, {}
    lasting = {"Strict-Transport-Security": "max-age=31536000"}
    if host in (SECOND, THIRD) and path.startswith("/live/"):
        return LIVE, path.removeprefix("/live"), lasting
    if host in (FIRST, SECOND, THIRD):
        return "static", path, {"Cache-Control": "no-store", **lasting,
                                **({"Access-Control-Allow-Origin": "*"} if host == FIRST else {})}
    if host == HSTS:
        return (LIVE, path, {}) if scheme == "https" else \
            ("static", path, {"Cache-Control": "max-age=0", "Access-Control-Allow-Origin": "*"})
    if host == UPGRADABLE or host in INSECURE and scheme == "http":
        return ("live", path.removeprefix("/content"), {}) if path.startswith("/content/") else \
            ("static", path, {"Cache-Control": "no-store"})
    return 404, None, {}


class Leaks:
    """Which trackers got a cookie back on another site, as the PrivacyTests cookie proxy records."""
    def __init__(self):
        self.hosts = {}

    def note(self, host, query, cookies):
        session = query.get("sessionId", [""])[0]
        pairs = dict(part.strip().partition("=")[::2] for part in (cookies or "").split(";"))
        if query.get("pto_read_cookie") == ["true"] and session and pairs.get("pto_cookie") == session:
            self.hosts.setdefault(session, set()).add(host)
        if query.get("pto_write_cookie") == ["true"] and session:
            return {"Set-Cookie": f"pto_cookie={session}; max-age=3600; Secure; SameSite=None"}
        return {}


class Front(BaseHTTPRequestHandler):
    """The proxy. It ends TLS for the tests' hosts and refuses every other one."""
    protocol_version = "HTTP/1.1"
    host = None  # Of the tunnel, if there is one.
    secure = False

    def log_message(self, *args):
        pass

    def answer(self, status, headers, body=b""):
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_CONNECT(self):
        host, _, port = self.path.rpartition(":")
        port = int(port)
        if (host, port) in DIRECT:
            self.close_connection = True
            with socket.create_connection(("127.0.0.1", port)) as server:
                self.send_response(200)
                self.end_headers()
                self.tunnel(server)
            return
        if port not in (80, 443) or host not in {*self.server.secure_hosts, *INSECURE}:
            self.close_connection = True
            self.answer(502, {"Connection": "close"})
            return
        self.send_response(200)
        self.end_headers()
        self.host = host
        # Servo opens a tunnel for http: too, and asks for port 443. TLS starts with a handshake record.
        if self.connection.recv(1, socket.MSG_PEEK) != b"\x16":
            self.close_connection = False
            return
        if host not in self.server.secure_hosts:
            self.close_connection = True
            return
        self.secure = True
        self.connection = self.server.context.wrap_socket(self.connection, server_side=True)
        self.rfile = self.connection.makefile("rb", -1)
        self.wfile = self.connection.makefile("wb", 0)
        self.close_connection = False

    def finish(self):
        super().finish()
        if self.secure:
            # The server only closes the socket it accepted, which TLS has replaced.
            try:
                self.connection.close()
            except OSError:
                pass

    def tunnel(self, server):
        ends = {self.connection: server, server: self.connection}
        while True:
            for source in select.select(list(ends), [], [], 400)[0] or [None]:
                data = source.recv(65536) if source else b""
                if not data:
                    return
                ends[source].sendall(data)

    def do_GET(self):
        url = urlsplit(self.path)
        host = self.host or url.hostname or ""
        scheme = "https" if self.secure else "http"
        path = url.path or "/"
        query = f"?{url.query}" if url.query else ""
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length)
        if host in self.server.trackers:
            headers = {"Cache-Control": "no-store", **self.server.leaks.note(host, parse_qs(url.query),
                                                                               self.headers.get("Cookie"))}
            script = self.headers.get("Sec-Fetch-Dest") == "script" or ".js" in path
            if script:
                return self.answer(200, {"Content-Type": TYPES[".js"], **headers}, b"")
            return self.answer(200, {"Content-Type": "image/png", **headers}, self.server.picture)
        if host in OUTSIDE:
            return self.answer(200, {"Content-Type": "text/plain", "Access-Control-Allow-Origin": "*",
                                     "Cache-Control": "no-store"}, OUTSIDE[host])
        if host == "cdn.jsdelivr.net":
            module = self.server.tests / "node_modules/idb-keyval/dist/idb-keyval.mjs"
            return self.answer(200, {"Content-Type": TYPES[".mjs"], "Access-Control-Allow-Origin": "*"},
                               module.read_bytes())
        if path == "/live/torbulkexitlist":
            return self.answer(200, {"Content-Type": "text/plain"}, b"")
        target, inner, headers = route(scheme, host, path + query)
        if inner is None:
            return self.answer(target, headers)
        if isinstance(target, int):
            return self.forward(target, inner, headers, body)
        folder = (self.server.tests / target).resolve()
        file = (folder / urlsplit(inner).path.lstrip("/")).resolve()
        if not file.is_relative_to(folder) or not file.is_file():
            return self.answer(404, headers)
        self.answer(200, {"Content-Type": TYPES.get(file.suffix, "text/html"), **headers}, file.read_bytes())

    do_POST = do_OPTIONS = do_HEAD = do_GET

    def forward(self, port, path, headers, body):
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
        try:
            connection.request(self.command, path, body, {**dict(self.headers.items()), "X-Forwarded-For": ADDRESS,
                                                          "Connection": "close"})
            response = connection.getresponse()
            data = response.read()
        finally:
            connection.close()
        kept = {name: value for name, value in response.getheaders()
                if name.lower() not in ("connection", "keep-alive", "transfer-encoding", "content-length")}
        self.answer(response.status, {**kept, **headers}, data)


class Quiet(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 128

    def handle_error(self, request, client_address):
        # Browsers drop connections all the time. Anything else is a fault here.
        if not isinstance(sys.exc_info()[1], (OSError, ValueError)):
            super().handle_error(request, client_address)


@contextmanager
def servers(tests):
    """Run the PrivacyTests servers and the proxy, and yield what a browser needs to reach them."""
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        trackers = tracker_hosts(tests)
        pages = {FIRST, SECOND, THIRD, UPGRADABLE, HSTS, RESULTS_HOST, "cdn.jsdelivr.net", *OUTSIDE}
        key = certificates(temp, {*pages, *trackers, *(host for host, _ in DIRECT)})
        front = Quiet(("127.0.0.1", 0), Front)
        front.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        front.context.load_cert_chain(temp / "leaf.pem", temp / "leaf.key")
        front.tests, front.trackers, front.secure_hosts = tests.resolve(), trackers, pages | trackers
        front.picture = (tests / "live/image.png").read_bytes()
        front.leaks = Leaks()
        front.channel = free_port()
        node = subprocess.Popen(["node", "--require", str(PRELOAD.resolve()), "index.js"], cwd=tests / "live",
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                env={**os.environ, "CERTIFICATE": str(temp / "leaf.pem"), "KEY": str(temp / "leaf.key"),
                                     "CHANNEL": str(front.channel)})
        try:
            for port in (LIVE, RESULTS_PORT, front.channel, *(port for _, port in DIRECT)):
                for _ in range(100):
                    with socket.socket() as probe:
                        if node.poll() is not None:
                            raise RuntimeError("The PrivacyTests servers stopped. Is another run using their ports?")
                        if not probe.connect_ex(("127.0.0.1", port)):
                            break
                    time.sleep(0.1)
            threading.Thread(target=front.serve_forever, daemon=True).start()
            yield front, (front.server_address[1], temp / "ca.pem"), key
        finally:
            front.shutdown()
            front.server_close()
            node.kill()
            node.wait()


class Session:
    """One of the runner's sessions: the pages send it their results."""
    def __init__(self, port):
        self.socket = socket.create_connection(("127.0.0.1", port))
        self.buffer = b""
        self.id = self.next(10)["sessionId"]

    def next(self, limit):
        """Wait for the next message. Raise TimeoutError after limit seconds."""
        end = time.monotonic() + limit
        while b"\n" not in self.buffer:
            self.socket.settimeout(max(0.01, end - time.monotonic()))
            data = self.socket.recv(1 << 20)
            if not data:
                raise RuntimeError("The results server stopped")
            self.buffer += data
        line, _, self.buffer = self.buffer.partition(b"\n")
        return json.loads(line)

    def value(self, limit):
        return self.next(limit)["data"]


class Browser:
    """A browser with a fresh profile, driven over WebDriver through the proxy."""
    def __init__(self, name, binary, proxy, key, flags=()):
        self.temp = tempfile.TemporaryDirectory()
        self.port = free_port()
        line, capabilities = launch(name, binary, self.port, self.temp.name, proxy)
        if name == "chrome":
            # Chrome caches nothing from a server whose certificate it only tolerates.
            # This flag makes it trust the certificate instead.
            capabilities.pop("acceptInsecureCerts")
            capabilities["goog:chromeOptions"]["args"] += [
                f"--ignore-certificate-errors-spki-list={key}", f"--user-data-dir={self.temp.name}/profile", *flags]
        else:
            line[-1:-1] = flags
        self.log = open(f"{self.temp.name}/log", "wb")
        self.process = subprocess.Popen(line, stdout=self.log, stderr=self.log, stdin=subprocess.DEVNULL,
                                        start_new_session=True)
        try:
            self.start(capabilities)
        except BaseException:
            self.stop()
            raise

    def start(self, capabilities):
        for _ in range(150):
            try:
                command(self.port, "GET", "/status", limit=2)
                break
            except (OSError, ValueError):
                if self.process.poll() is not None:
                    raise RuntimeError(self.tail()) from None
                time.sleep(0.2)
        status, value = command(self.port, "POST", "/session", {"capabilities": {"alwaysMatch": capabilities}}, 60)
        if status != 200:
            raise RuntimeError(value)
        self.session = "/session/" + value["sessionId"]

    def tail(self):
        return Path(self.temp.name, "log").read_text(errors="replace")[-2000:]

    def open(self, url, session):
        """Open a page in a new tab. The earlier tabs stay open, as when a person does it."""
        status, value = command(self.port, "POST", self.session + "/window/new", {"type": "tab"}, 30)
        if status == 200:
            status, value = command(self.port, "POST", self.session + "/window", {"handle": value["handle"]}, 30)
        if status != 200:
            raise RuntimeError(value)
        url += ("&" if "?" in url else "?") + f"sessionId={quote(session)}"
        try:
            command(self.port, "POST", self.session + "/url", {"url": url}, 40)
        except TimeoutError:
            pass  # The page still reports by itself.

    def stop(self):
        try:
            os.killpg(self.process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        self.process.wait()
        self.log.close()
        self.temp.cleanup()


def visit(browser, session, url, limit):
    browser.open(url, session.id)
    return session.value(limit)


def tracker_cookies(tests, leaky):
    return {tracker["name"]: {"passed": urlsplit(tracker["url"]).hostname not in leaky}
            for tracker in json.loads((tests / "static/trackers.json").read_text())}


def hsts(browser, session, suffix, limit):
    """Set a site's HSTS state on one site and look for it on another, as runHstsTest does."""
    insecure = "http://" + INSECURE[1]
    visit(browser, session, f"https://{HSTS}/clear_hsts{suffix}.html", limit)
    before = visit(browser, session, f"{insecure}/test_hsts{suffix}.html?n=1", limit)
    if before["readDifferentFirstParty"] == "Upgraded to https":
        return {"passed": True, "readDifferentFirstParty": "Auto-upgraded to https"}
    visit(browser, session, f"https://{HSTS}/set_hsts{suffix}.html", limit)
    return visit(browser, session, f"{insecure}/test_hsts{suffix}.html?n=2", limit)


def measure(name, binary, front, proxy, key, flags, limit):
    """Run the tests in one browser and return the raw results by category, as test.js does."""
    results = {}

    def section(work):
        browser, session = Browser(name, binary, proxy, key, flags), Session(front.channel)
        try:
            work(browser, session)
        finally:
            browser.stop()

    def main_pages(browser, session):
        same = f"https://{SECOND}/supercookies.html?thirdparty=same&mode="
        visit(browser, session, same + "write", limit)
        browser.open(same + "read", session.id)
        results.update(session.value(limit * 4))

    def https_pages(browser, session):
        top = visit(browser, session, f"https://{SECOND}/live/toplevel.html", limit)
        results["misc"].update(top)
        found = visit(browser, session, f"http://{UPGRADABLE}/upgradable.html?source=address", limit)
        results["https"].update(found)
        warning = "Insecure website warning"
        browser.open(f"http://{INSECURE[1]}/insecure.html", session.id)
        try:
            results["https"].update(session.value(10))
        except TimeoutError:
            results["https"][warning] = {"passed": True, "result": "Insecure website never loaded"}
        if results["https"][warning]["passed"]:
            entry = {"passed": True, "readDifferentFirstParty": "HTTPS used by default"}
            results["supercookies"].update({"HSTS cache": entry, "HSTS cache (fetch)": entry})
        else:
            results["supercookies"]["HSTS cache"] = hsts(browser, session, "", limit)
            results["supercookies"]["HSTS cache (fetch)"] = hsts(browser, session, "2", limit)

    def cookie_pages(browser, session):
        page = "tracking_content.html?manual=true&"
        visit(browser, session, f"https://{SECOND}/{page}write_cookies=true", limit * 2)
        visit(browser, session, f"https://{FIRST}/{page}read_cookies=true", limit * 2)
        results["tracker_cookies"] = tracker_cookies(front.tests, front.leaks.hosts.get(session.id, ()))

    for work in (main_pages, https_pages, cookie_pages):
        section(work)
    return results


def outcome(test):
    """Sort a result as the published tables do."""
    if test.get("unsupported"):
        return "unsupported"
    if test.get("testFailed"):
        return "inconclusive"
    return "fail" if test.get("passed") is False else "pass"


DETAILS = ("readSameFirstParty", "readDifferentFirstParty", "result", "value", "header value", "sec-gpc")


def reduce(raw):
    """Keep each counted test's outcome and what the page saw."""
    return {category: {name: {"outcome": outcome(test), **{key: test[key] for key in DETAILS if test.get(key)}}
                       for name, test in sorted(raw[category].items()) if name not in LEFT_OUT}
            for category in CATEGORIES}


def counts(results):
    """Count the outcomes in each category, and in all of them."""
    rows = {category: Counter(test["outcome"] for test in tests.values()) for category, tests in results.items()}
    rows["total"] = sum(rows.values(), Counter())
    return {category: {name: row[name] for name in OUTCOMES} for category, row in rows.items()}


def summary(data):
    """Write the passes out of the tests that apply to each browser, then the outcomes that differ."""
    names = list(data["browsers"])
    found = {name: counts(data["browsers"][name]["results"]) for name in names}
    lines = [f"PrivacyTests {data['revision'][:10]}, {data['date']}, {data['platform']}", "",
             "| Category | " + " | ".join(names) + " |", "|---|" + "---:|" * len(names)]
    for category, title in {**CATEGORIES, "total": "Total"}.items():
        cells = []
        for name in names:
            row = found[name][category]
            cell = f"{row['pass']} of {row['pass'] + row['fail']}"
            extra = [f"{row[key]} {key}" for key in OUTCOMES[2:] if row[key]]
            cells.append(cell + (f" ({', '.join(extra)})" if extra else ""))
        lines.append(f"| {title} | " + " | ".join(cells) + " |")
    lines += ["", "| Test | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    for category in CATEGORIES:
        for test in data["browsers"][names[0]]["results"][category]:
            row = [data["browsers"][name]["results"][category].get(test, {}).get("outcome", "-") for name in names]
            if len(set(row)) > 1:
                lines.append(f"| {test} | " + " | ".join(row) + " |")
    return "\n".join(lines)


def encode(data):
    """Write one test per line, so a new run reads as a list of changed tests."""
    def tests(found):
        return ",\n".join(f"     {json.dumps(name)}: {json.dumps(test)}" for name, test in found.items())

    browsers = []
    for name, browser in data["browsers"].items():
        head = json.dumps({key: value for key, value in browser.items() if key != "results"})[1:-1]
        rows = ",\n".join(f"    {json.dumps(category)}: {{\n{tests(found)}\n    }}"
                          for category, found in browser["results"].items())
        browsers.append(f'  {json.dumps(name)}: {{\n   {head},\n   "results": {{\n{rows}\n   }}\n  }}')
    head = json.dumps({key: value for key, value in data.items() if key != "browsers"}, indent=1)
    return head[:-2] + ',\n "browsers": {\n' + ",\n".join(browsers) + "\n }\n}\n"


def check(data):
    """Reject a report that isn't one run of the pinned tests in all three browsers."""
    if data["browsers"].keys() != {"servo", "base", "chrome"}:
        raise ValueError("A saved report needs the browsers servo, base and chrome")
    if data["revision"] != REVISION:
        raise ValueError(f"The report is not from PrivacyTests {REVISION}")
    names = [{(category, test) for category in CATEGORIES for test in browser["results"][category]}
             for browser in data["browsers"].values()]
    if not names[0] or any(found != names[0] for found in names):
        raise ValueError("The browsers did not run the same tests")
    if any(browser["flags"] for browser in data["browsers"].values()):
        raise ValueError("A saved report uses no extra flags")


def save(path, stage, report):
    if stage not in [patch["name"] for patch in PINS["patches"]]:
        raise ValueError(f"No stage named {stage}")
    data = {"preliminary": True, "stage": stage, **json.loads(report.read_text())}
    check(data)
    path.write_text(encode(data))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tests", type=Path, default=Path(".runs/privacytests"), help="PrivacyTests checkout")
    parser.add_argument("--browser", action="append", default=[], metavar="NAME=PATH")
    parser.add_argument("--flag", action="append", default=[], metavar="NAME=FLAG",
                        help="an extra flag for one browser, such as servo=--pref=NAME=false")
    parser.add_argument("--limit", type=int, default=45, help="seconds to wait for a page's results")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--summary", type=Path, metavar="REPORT")
    parser.add_argument("--save", nargs=2, metavar=("STAGE", "REPORT"))
    args = parser.parse_args()
    if args.save:
        save(SAVED, args.save[0], Path(args.save[1]))
        return
    if args.summary:
        print(summary(json.loads(args.summary.read_text())))
        return
    if not args.browser or not args.report:
        parser.error("give --browser and --report, --summary or --save")
    for tool in ("node", "npm", "openssl"):
        if not shutil.which(tool):
            parser.error(f"{tool} is not on the path")
    prepare(args.tests)
    data = {"revision": REVISION, "date": datetime.now(timezone.utc).date().isoformat(),
            "platform": f"{platform.system()} {platform.machine()}", "browsers": {}}
    with servers(args.tests) as (front, proxy, key):
        def run(item):
            name, path = item.split("=", 1)
            path = Path(path).resolve()
            flags = [value for owner, value in (flag.split("=", 1) for flag in args.flag) if owner == name]
            raw = measure(name, path, front, proxy, key, flags, args.limit)
            return name, {"version": version(path), "flags": flags, "results": reduce(raw)}

        with ThreadPoolExecutor(len(args.browser)) as pool:
            data["browsers"] = dict(pool.map(run, args.browser))
    args.report.write_text(json.dumps(data, indent=1) + "\n")
    print(summary(data))


if __name__ == "__main__":
    main()
