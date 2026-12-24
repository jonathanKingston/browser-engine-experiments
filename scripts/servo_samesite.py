"""Record which SameSite cookies a browser sends and stores for each kind of request.

One local server answers for three sites, a.test, b.test and c.test, over HTTP and HTTPS. A page
on a.test makes every request below, and the server notes the cookies that arrive with each. No
test harness takes part, so the same run works in Servo and in Chromium:

    python3 scripts/servo_samesite.py servo=target/release/STAGE chrome=/path/to/chrome

A result lists the cookies by their first letter: Strict, Lax, None and Unset (no attribute).
Browsers in one command must agree unless --allow-differences is given.

--webdriver runs other cases instead: reloads by the user, and WebDriver's own cookie commands,
which have to see every cookie. For Chromium it needs chromedriver.
"""
import argparse
import base64
import contextlib
import hashlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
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

HOSTS = ["a.test", "sub.a.test", "b.test", "c.test"]
KINDS = {"s": "Strict", "l": "Lax", "n": "None", "u": None}

# Runs in every page. A case is JavaScript that ends up requesting /hit?id=NAME.
PRELUDE = """
const HTTPS = %(https)d, HTTP = %(http)d;
const A = `https://a.test:${HTTPS}`, SUB = `https://sub.a.test:${HTTPS}`;
const B = `https://b.test:${HTTPS}`, C = `https://c.test:${HTTPS}`;
const PLAIN = `http://a.test:${HTTP}`;
const enc = encodeURIComponent;
const hit = (site, id, more = '') => `${site}/hit?id=${id}${more}`;
const go = (site, to, status = 302) => `${site}/go?status=${status}&to=${enc(to)}`;
const page = (site, js, more = '') => `${site}/page?js=${enc(js)}${more}`;
const frame = (src, attributes = {}) => {
  const f = document.createElement('iframe');
  for (const [name, value] of Object.entries(attributes)) f.setAttribute(name, value);
  if (src) f.src = src;
  (document.body || document.documentElement).append(f);
  return f;
};
const popup = url => window.open(url, '_blank');
const cred = {credentials: 'include', mode: 'no-cors', cache: 'no-store'};
const get = url => fetch(url, cred);
const img = url => { new Image().src = url; };
const submit = (action, method, target = '_blank') => {
  const f = document.createElement('form');
  f.action = action.split('?')[0]; f.method = method; f.target = target;
  if (method == 'post') f.action = action;
  else for (const [name, value] of new URL(action).searchParams) {
    const i = document.createElement('input'); i.name = name; i.value = value; f.append(i);
  }
  document.body.append(f); f.submit();
};
function tell(id, text) { return fetch(`${A}/told?id=${id}`, {method: 'POST', mode: 'no-cors', body: text}); }
const readDocument = id => tell(id, document.cookie);
const readStore = async id => tell(id, (await cookieStore.getAll()).map(c => `${c.name}=${c.value}`).join('; '));
const setAll = (id, how) => {
  for (const [k, v] of [['s', 'Strict'], ['l', 'Lax'], ['n', 'None'], ['u', '']])
    how(`${id}-${k}=1; Path=/; Secure${v ? '; SameSite=' + v : ''}`);
  tell(id, '');
};
const store = async id => {
  for (const [k, sameSite] of [['s', 'strict'], ['l', 'lax'], ['n', 'none']])
    try { await cookieStore.set({name: `${id}-${k}`, value: '1', sameSite}); } catch (e) {}
  tell(id, '');
};
"""

# What to do on https://a.test, by the name of the case. NAME stands for the case's own name.
SENT = {
    # Subresources of a top-level page.
    "fetch-same": "get(hit(A, NAME))",
    "fetch-subdomain": "get(hit(SUB, NAME))",
    "fetch-cross": "get(hit(B, NAME))",
    "fetch-same-same": "get(go(A, hit(A, NAME)))",
    "fetch-cross-same": "get(go(B, hit(A, NAME)))",
    "fetch-same-cross": "get(go(A, hit(B, NAME)))",
    "fetch-post-cross": "fetch(hit(B, NAME), {...cred, method: 'POST', body: 'x'})",
    "image-same": "img(hit(A, NAME))",
    "image-cross": "img(hit(B, NAME))",
    "image-cross-same": "img(go(B, hit(A, NAME)))",
    "script-cross": "{const s = document.createElement('script'); s.src = hit(B, NAME); document.head.append(s);}",
    "prefetch-same": "{const l = document.createElement('link'); l.rel = 'prefetch'; l.href = hit(A, NAME); document.head.append(l);}",
    "prefetch-cross": "{const l = document.createElement('link'); l.rel = 'prefetch'; l.href = hit(B, NAME); document.head.append(l);}",
    "beacon-cross": "navigator.sendBeacon(hit(B, NAME), 'x')",
    "websocket-same": "new WebSocket(hit(A, NAME).replace('https', 'wss'))",
    "websocket-cross": "new WebSocket(hit(B, NAME).replace('https', 'wss'))",
    # Frames.
    "frame-same": "frame(hit(A, NAME))",
    "frame-subdomain": "frame(hit(SUB, NAME))",
    "frame-cross": "frame(hit(B, NAME))",
    "frame-cross-redirects-same": "frame(go(B, hit(A, NAME)))",
    "frame-cross-navigates-same": "frame(page(B, `location = hit(A, '${NAME}')`))",
    "frame-same-reloads": "frame(hit(A, 'x', '&reload=' + NAME))",
    "frame-cross-reloads": "frame(hit(B, 'x', '&reload=' + NAME))",
    "frame-same-posts-same": "frame(page(A, `submit(hit(A, '${NAME}'), 'post', '_self')`))",
    "frame-cross-fetches-itself": "frame(page(B, `get(hit(B, '${NAME}'))`))",
    "frame-cross-fetches-top": "frame(page(B, `get(hit(A, '${NAME}'))`))",
    "aba-frame": "frame(page(B, `frame(hit(A, '${NAME}'))`))",
    "aba-fetch": "frame(page(B, `frame(page(A, \"get(hit(A, '${NAME}'))\"))`))",
    "aba-popup": "frame(page(B, `frame(page(A, \"popup(hit(A, '${NAME}'))\"))`))",
    "parent-navigates-frame": "{const f = frame(page(B, '')); f.onload = () => { f.onload = null; open(hit(A, NAME), f.name = 'target'); };}",
    "blank-fetch": "{const f = frame(); f.contentWindow.eval(`fetch(${JSON.stringify(hit(A, NAME))}, {credentials: 'include', mode: 'no-cors'})`);}",
    "blank-in-cross-fetch": "frame(page(B, `{const f = frame(); f.contentWindow.eval(\"fetch('\" + hit(B, '${NAME}') + \"', {credentials: 'include', mode: 'no-cors'})\");}`))",
    "srcdoc-image": "frame('', {srcdoc: `<img src='${hit(A, NAME)}'>`})",
    "srcdoc-in-cross-image": "frame(page(B, `frame('', {srcdoc: \"<img src='\" + hit(B, '${NAME}') + \"'>\"})`))",
    "srcdoc-frame": "frame('', {srcdoc: `<iframe src='${hit(A, NAME)}'></iframe>`})",
    "sandbox-frame": "frame(hit(A, NAME), {sandbox: 'allow-scripts'})",
    "sandbox-image": "frame(page(A, `img(hit(A, '${NAME}'))`), {sandbox: 'allow-scripts'})",
    "sandbox-same-origin-image": "frame(page(A, `img(hit(A, '${NAME}'))`), {sandbox: 'allow-scripts allow-same-origin'})",
    "sandbox-self-navigates": "frame(page(A, `location = hit(A, '${NAME}')`), {sandbox: 'allow-scripts'})",
    "sandbox-nested-frame": "frame(page(A, `frame(hit(A, '${NAME}'))`), {sandbox: 'allow-scripts'})",
    "sandboxed-top-image": "popup(page(A, `img(hit(A, '${NAME}'))`, '&csp=sandbox+allow-scripts'))",
    "sandboxed-top-navigates": "popup(page(A, `location = hit(A, '${NAME}')`, '&csp=sandbox+allow-scripts'))",
    # Top-level navigations.
    "popup-same": "popup(hit(A, NAME))",
    "popup-cross": "popup(hit(B, NAME))",
    "popup-same-same": "popup(go(A, hit(A, NAME)))",
    "popup-cross-same": "popup(go(B, hit(A, NAME)))",
    "popup-same-cross": "popup(go(A, hit(B, NAME)))",
    "popup-cross-307-same": "submit(go(B, hit(A, NAME), 307), 'post')",
    "popup-cross-302-same-from-post": "submit(go(B, hit(A, NAME), 302), 'post')",
    "popup-noopener-cross": "window.open(hit(B, NAME), '_blank', 'noopener')",
    "popup-noreferrer-cross": "window.open(hit(B, NAME), '_blank', 'noreferrer')",
    "popup-blank-then-same": "{const w = popup(''); w.location = hit(A, NAME);}",
    "popup-blank-fetch": "{const w = popup(''); w.eval(`fetch(${JSON.stringify(hit(A, NAME))}, {credentials: 'include', mode: 'no-cors'})`);}",
    "cross-page-links-same": "popup(page(B, `location = hit(A, '${NAME}')`))",
    "cross-page-links-itself": "popup(page(B, `location = hit(B, '${NAME}')`))",
    "cross-page-refreshes-same": "popup(page(B, '', '&refresh=' + enc(hit(A, NAME))))",
    "cross-frame-navigates-top": "popup(page(A, `frame(page(B, \"open(hit(A, '${NAME}'), '_top')\"))`))",
    "form-get-same": "submit(hit(A, NAME), 'get')",
    "form-get-cross": "submit(hit(B, NAME), 'get')",
    "form-post-same": "submit(hit(A, NAME), 'post')",
    "form-post-cross": "submit(hit(B, NAME), 'post')",
    "script-reload-after-get": "popup(hit(B, 'x', '&reload=' + NAME))",
    "script-reload-after-post": "submit(hit(B, 'x', '&reload=' + NAME), 'post')",
    "history-back-after-cross": "popup(hit(B, NAME, '&back=1'))",
    "history-back-after-same": "popup(hit(A, NAME, '&back=1'))",
    "after-cross-navigation-image": "popup(page(B, `img(hit(B, '${NAME}'))`))",
    # Schemes.
    "plain-popup": "popup(hit(PLAIN, NAME))",
    "plain-page-popup-secure": "popup(page(PLAIN, `popup(hit(A, '${NAME}'))`))",
    "plain-page-image-secure": "popup(page(PLAIN, `img(hit(A, '${NAME}'))`))",
    "plain-page-image-plain": "popup(page(PLAIN, `img(hit(PLAIN, '${NAME}'))`))",
    "plain-page-frame-secure": "popup(page(PLAIN, `frame(hit(A, '${NAME}'))`))",
    # Workers.
    "worker-same": "new Worker('/worker?js=' + enc(`get(hit(A, '${NAME}'))`))",
    "worker-cross": "new Worker('/worker?js=' + enc(`get(hit(B, '${NAME}'))`))",
    "worker-script": "new Worker(hit(A, NAME, '&type=js'))",
    "worker-in-cross-frame": "frame(page(B, `new Worker('/worker?js=' + enc(\"get(hit(B, '${NAME}'))\"))`))",
    "worker-blob": "fetch('/worker?js=' + enc(`get(hit(A, '${NAME}'))`)).then(r => r.blob()).then(b => new Worker(URL.createObjectURL(b)))",
    "shared-worker-same": "new SharedWorker('/worker?js=' + enc(`get(hit(A, '${NAME}'))`))",
    "shared-worker-in-cross-frame": "frame(page(B, `new SharedWorker('/worker?js=' + enc(\"get(hit(B, '${NAME}'))\"))`))",
    "service-worker-fetches-same": "navigator.serviceWorker.register('/worker?js=' + enc(`oninstall = e => e.waitUntil(get(hit(A, '${NAME}')))`), {scope: '/none-' + NAME})",
    "service-worker-fetches-cross": "navigator.serviceWorker.register('/worker?js=' + enc(`oninstall = e => e.waitUntil(get(hit(B, '${NAME}')))`), {scope: '/none-' + NAME})",
    # Reads by script. "told" is what the page saw.
    "document-top": "readDocument(NAME)",
    "document-frame-same": "frame(page(A, `readDocument('${NAME}')`))",
    "document-frame-cross": "frame(page(B, `readDocument('${NAME}')`))",
    "document-aba": "frame(page(B, `frame(page(A, \"readDocument('${NAME}')\"))`))",
    "document-srcdoc": "frame('', {srcdoc: `<script>parent.tell('${NAME}', document.cookie)<\\/script>`})",
    "document-popup-cross": "popup(page(B, `readDocument('${NAME}')`))",
    "store-top": "readStore(NAME)",
    "store-frame-cross": "frame(page(B, `readStore('${NAME}')`))",
    "store-aba": "frame(page(B, `frame(page(A, \"readStore('${NAME}')\"))`))",
}

# These try to set one cookie of each kind. The jars are read at the end.
STORED = {
    "set-fetch-same": "get(`${A}/set?id=${NAME}`)",
    "set-fetch-cross": "get(`${B}/set?id=${NAME}`)",
    "set-fetch-cross-same": "get(go(B, `${A}/set?id=${NAME}`))",
    "set-on-redirect-cross": "get(`${B}/set?id=${NAME}&to=${enc(hit(A, 'x'))}`)",
    "set-frame-same": "frame(`${A}/set?id=${NAME}`)",
    "set-frame-cross": "frame(`${B}/set?id=${NAME}`)",
    "set-aba-frame": "frame(page(B, `frame(A + '/set?id=${NAME}')`))",
    "set-popup-cross": "popup(`${B}/set?id=${NAME}`)",
    "set-post-popup-cross": "submit(`${B}/set?id=${NAME}`, 'post')",
    "set-popup-cross-redirect": "popup(`${B}/set?id=${NAME}&to=${enc(hit(A, 'x'))}`)",
    "set-websocket-same": "new WebSocket(`${A}/set?id=${NAME}`.replace('https', 'wss'))",
    "set-websocket-cross": "new WebSocket(`${B}/set?id=${NAME}`.replace('https', 'wss'))",
    "set-document-top": "setAll(NAME, c => document.cookie = c)",
    "set-document-frame-cross": "frame(page(B, `setAll('${NAME}', c => document.cookie = c)`))",
    "set-document-aba": "frame(page(B, `frame(page(A, \"setAll('${NAME}', c => document.cookie = c)\"))`))",
    "set-store-top": "store(NAME)",
    "set-store-frame-cross": "frame(page(B, `store('${NAME}')`))",
    "set-store-aba": "frame(page(B, `frame(page(A, \"store('${NAME}')\"))`))",
}

# Odd attributes, all set by a top-level navigation to a.test. The result is whether each is sent
# with a same-site request and with a cross-site GET navigation and a cross-site frame.
ATTRIBUTES = {
    "none-insecure": "Path=/; SameSite=None",
    "none-secure": "Path=/; SameSite=None; Secure",
    "none-then-lax": "Path=/; Secure; SameSite=None; SameSite=Lax",
    "lax-then-none": "Path=/; Secure; SameSite=Lax; SameSite=None",
    "lax-then-none-insecure": "Path=/; SameSite=Lax; SameSite=None",
    "strict-then-lax": "Path=/; Secure; SameSite=Strict; SameSite=Lax",
    "strict-then-unknown": "Path=/; Secure; SameSite=Strict; SameSite=Other",
    "unknown-then-strict": "Path=/; Secure; SameSite=Other; SameSite=Strict",
    "none-then-unknown": "Path=/; Secure; SameSite=None; SameSite=Other",
    "upper-case": "Path=/; Secure; SAMESITE=STRICT",
    "spaces": "Path=/; Secure;  SameSite  =  Strict  ",
    "quoted": "Path=/; Secure; SameSite=\"Strict\"",
    "empty-value": "Path=/; Secure; SameSite=",
    "no-value": "Path=/; Secure; SameSite",
    "strict-then-empty": "Path=/; Secure; SameSite=Strict; SameSite=",
    "strict-then-no-value": "Path=/; Secure; SameSite=Strict; SameSite",
    "huge-value": "Path=/; Secure; SameSite=" + "x" * 1000,
    "strict-then-huge": "Path=/; Secure; SameSite=Strict; SameSite=" + "x" * 1000,
    "strict-repeated": "Path=/; Secure" + "; SameSite=Strict" * 100,
}

DRIVER = """
const cases = %(cases)s;
(async () => {
  // The server answers /seen once the case has made its request. Timers would be slow here, as
  // browsers throttle them in a page that a popup covers.
  for (const [NAME, js] of Object.entries(cases)) {
    try { await eval(js); } catch (e) { await tell(NAME + '-error', String(e)); }
    await fetch(`/seen?id=${NAME}`, {cache: 'no-store'});
  }
  location = '/jar?id=jar-a&to=' + enc(`${B}/jar?id=x&to=` + enc(`${B}/jar?id=jar-b&to=` + enc(`${A}/finish`)));
})();
"""


class Server:
    def __init__(self, directory):
        self.hits = {}
        self.done = threading.Event()
        self.lock = threading.Condition()
        key, cert = directory / "key.pem", directory / "cert.pem"
        names = ",".join(f"DNS:{host}" for host in HOSTS)
        # Service workers need a certificate that a trusted authority signed.
        authority = directory / "ca.pem", directory / "ca-key.pem"
        new = ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2"]
        for command in (
            [*new, "-subj", "/CN=Test authority", "-out", authority[0], "-keyout", authority[1]],
            [*new, "-subj", "/CN=a.test", "-addext", f"subjectAltName={names}",
             "-addext", "basicConstraints=critical,CA:FALSE", "-addext", "extendedKeyUsage=serverAuth",
             "-CA", authority[0], "-CAkey", authority[1], "-out", cert, "-keyout", key],
        ):
            subprocess.run(command, check=True, stderr=subprocess.DEVNULL)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert, key)

        class Handler(RequestHandler):
            owner = self

        class TLSServer(ThreadingHTTPServer):
            daemon_threads = True
            request_queue_size = 128

            def finish_request(self, request, address):
                # Shake hands here and not in accept(), so that an idle connection blocks no other.
                try:
                    request = context.wrap_socket(request, server_side=True)
                except OSError:
                    return
                self.RequestHandlerClass(request, address, self)

            def handle_error(self, request, address):
                pass  # A browser drops connections when it closes a page.

        class PlainServer(ThreadingHTTPServer):
            daemon_threads = True

        self.servers = [TLSServer(("127.0.0.1", 0), Handler), PlainServer(("127.0.0.1", 0), Handler)]
        self.https, self.http = (server.server_port for server in self.servers)
        for server in self.servers:
            threading.Thread(target=server.serve_forever, daemon=True).start()

    def close(self):
        for server in self.servers:
            server.shutdown()
            server.server_close()

    def record(self, name, cookies):
        with self.lock:
            if name in self.hits:
                self.hits.setdefault(name + "-again", cookies)
            self.hits.setdefault(name, cookies)
            self.lock.notify_all()

    def wait(self, name):
        with self.lock:
            self.lock.wait_for(lambda: name in self.hits, timeout=5)
            return letters(names(self.hits[name])) if name in self.hits else "no request"


class RequestHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def answer(self, body="", kind="text/html", status=200, headers=()):
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        # Keep pages out of every cache, so that each step makes a request.
        self.send_header("Cache-Control", "no-store")
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def script(self, js):
        return PRELUDE % {"https": self.owner.https, "http": self.owner.http} + js

    def upgrade(self, headers):
        key = self.headers["Sec-WebSocket-Key"] + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
        self.send_response(101)
        self.send_header("Upgrade", "websocket")
        self.send_header("Connection", "Upgrade")
        self.send_header("Sec-WebSocket-Accept",
                         base64.b64encode(hashlib.sha1(key.encode()).digest()).decode())
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        self.close_connection = True

    def do_POST(self):
        self.body = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
        self.do_GET()

    def do_GET(self):
        url = urlsplit(self.path)
        query = {name: values[0] for name, values in parse_qs(url.query).items()}
        name = query.get("id", "x")
        cookies = self.headers.get("Cookie", "")
        path = url.path.strip("/")
        socket = self.headers.get("Upgrade", "").lower() == "websocket"
        secure = isinstance(self.connection, ssl.SSLSocket)
        if path == "hit":
            self.hit(query, name, cookies, socket)
        elif path == "seen":
            with self.owner.lock:
                self.owner.lock.wait_for(lambda: name in self.owner.hits, timeout=4)
            self.answer()
        elif path == "told":
            self.owner.record(name, self.body)
            self.answer()
        elif path == "go":
            self.answer(status=int(query["status"]), headers=[("Location", query["to"])])
        elif path == "page":
            headers = [("Content-Security-Policy", query["csp"])] if "csp" in query else []
            refresh = f'<meta http-equiv="refresh" content="0;url={query["refresh"]}">' if "refresh" in query else ""
            script = self.script(query.get("js", "")).replace("</script", "<\\/script")
            self.answer(f"<!doctype html>{refresh}<body><script>{script}</script>", headers=headers)
        elif path == "worker":
            self.answer(self.script(query["js"]), "text/javascript",
                        headers=[("Service-Worker-Allowed", "/"), ("Access-Control-Allow-Origin", "*")])
        elif path == "set":
            headers = [("Set-Cookie", f"{name}-{letter}=1; Path=/; Secure"
                        + (f"; SameSite={value}" if value else "")) for letter, value in KINDS.items()]
            self.owner.record(name, "")
            if socket:
                self.upgrade(headers)
            elif "to" in query:
                self.answer(status=302, headers=[*headers, ("Location", query["to"])])
            else:
                self.answer(headers=headers)
        elif path == "seed":
            # Secure only for None, so that plain HTTP pages can receive the others.
            headers = [("Set-Cookie", f"{letter}=1; Path=/"
                        + (f"; SameSite={value}" if value else "")
                        + ("; Secure" if value == "None" else "")) for letter, value in KINDS.items()]
            if self.headers["Host"].startswith("a."):
                headers += [("Set-Cookie", f"x-{case}=1; {text}") for case, text in ATTRIBUTES.items()]
            self.answer(status=302, headers=[*headers, ("Location", query["to"])])
        elif path == "jar":
            # The page sends itself on, so that the next request comes from this site.
            self.owner.record(name, cookies)
            self.answer(f"<!doctype html><script>location = {json.dumps(query['to'])}</script>")
        elif path == "run" and secure:
            cases = {case: js for case, js in {**SENT, **STORED}.items()
                     if self.owner.only is None or case in self.owner.only}
            script = self.script(DRIVER % {"cases": json.dumps(cases)}).replace("</script", "<\\/script")
            self.answer(f"<!doctype html><body><script>{script}</script>")
        elif path == "finish":
            self.answer("done")
            self.owner.done.set()
        else:
            self.answer(status=404)

    def hit(self, query, name, cookies, socket):
        script = ""
        # A page that reloads itself, or leaves and comes back, counts from the second request.
        if "reload" in query:
            first = "loaded-" + query["reload"]
            with self.owner.lock:
                again = first in self.owner.hits
            self.owner.record(first, cookies)
            if again:
                self.owner.record(query["reload"], cookies)
            else:
                script = "onload = () => setTimeout(() => location.reload(), 50)"
        elif "back" in query:
            first = "loaded-" + name
            with self.owner.lock:
                again = first in self.owner.hits
            self.owner.record(first, cookies)
            if again:
                self.owner.record(name, cookies)
            else:
                away = "/page?js=" + quote("onload = () => setTimeout(() => history.back(), 50)")
                script = f"onload = () => setTimeout(() => location = {json.dumps(away)}, 50)"
        else:
            self.owner.record(name, cookies)
        if socket:
            self.upgrade([])
        elif query.get("type") == "js":
            self.answer("", "text/javascript")
        else:
            self.answer(f"<!doctype html><script>{script}</script>")


def names(cookies):
    return {part.split("=")[0].strip() for part in cookies.split(";") if part.strip()}


def letters(found, prefix=""):
    return "".join(letter if prefix + letter in found else "-" for letter in KINDS)


CHROME_ARGUMENTS = [
    "--headless=new", "--no-sandbox", "--no-first-run", "--disable-popup-blocking",
    "--ignore-certificate-errors", "--no-proxy-server", "--disable-background-networking",
    "--disable-features=HttpsUpgrades,HttpsFirstBalancedModeAutoEnable",
    "--host-resolver-rules=MAP *.test 127.0.0.1"]


def command(kind, binary, server, profile, prefs, multiprocess, webdriver_port=None):
    seeds = f"https://a.test:{server.https}/run"
    for host in ("c.test", "b.test", "sub.a.test", "a.test"):
        seeds = f"https://{host}:{server.https}/seed?to={quote(seeds, safe='')}"
    if kind == "servo":
        return [binary, "--headless", "--certificate-path", str(profile.parent / "ca.pem"),
                "--config-dir", str(profile),
                "--pref=network_http_proxy_uri=", "--pref=network_https_proxy_uri=",
                "--pref=dom_serviceworker_enabled=true", "--pref=dom_sharedworker_enabled=true",
                # Registering a service worker needs storage, which this one enables.
                "--pref=dom_indexeddb_enabled=true",
                # Going back has to load the page again.
                "--pref=session_history_max_length=0",
                *(f"--pref={pref}" for pref in prefs),
                *(["--multiprocess"] if multiprocess else []),
                *([f"--webdriver={webdriver_port}", "about:blank"] if webdriver_port else [seeds])]
    if webdriver_port:
        return ["chromedriver", f"--port={webdriver_port}"]
    return [binary, *CHROME_ARGUMENTS, f"--user-data-dir={profile}", seeds]


@contextlib.contextmanager
def launched(kind, binary, prefs, multiprocess, log, only=None, webdriver_port=None):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as directory:
        directory = Path(directory)
        server = Server(directory)
        server.only = only
        hosts = directory / "hosts"
        hosts.write_text("".join(f"127.0.0.1 {host}\n" for host in HOSTS))
        profile = directory / "profile"
        profile.mkdir()
        output = open(log, "w") if log else subprocess.DEVNULL
        process = subprocess.Popen(
            command(kind, binary, server, profile, prefs, multiprocess, webdriver_port),
            env=dict(os.environ, HOST_FILE=str(hosts)), stdout=output, stderr=output,
            start_new_session=True)
        try:
            yield server, process
        finally:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGKILL)
            process.wait()
            server.close()


def run(kind, binary, only=None, prefs=(), multiprocess=False, timeout=60, log=None):
    with launched(kind, binary, prefs, multiprocess, log, only) as (server, process):
        deadline = time.monotonic() + timeout
        while not (finished := server.done.wait(0.2)):
            # Chromium's first process can hand over to another one, but Servo's cannot.
            if time.monotonic() > deadline or kind == "servo" and process.poll() is not None:
                break
    hits = server.hits

    result = {}
    for case in SENT:
        if only is None or case in only:
            result[case] = letters(names(hits[case])) if case in hits else "no request"
    if finished:
        jar = names(hits["jar-a"]) | names(hits["jar-b"])
        for case in STORED:
            if only is None or case in only:
                result[case] = letters(jar, case + "-") if case in hits else "no request"
        if only is None:
            for case in ATTRIBUTES:
                result["attribute-" + case] = "".join(
                    letter if f"x-{case}" in names(hits.get(where, "")) else "-"
                    for letter, where in [("s", "fetch-same"), ("l", "cross-page-links-same"),
                                          ("n", "frame-cross-navigates-same")])
    result["finished"] = "yes" if finished else "no"
    return result


def run_webdriver(kind, binary, prefs=(), multiprocess=False, log=None):
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    with launched(kind, binary, prefs, multiprocess, log, webdriver_port=port) as (server, process):
        session = ""

        def send(method, path, body=None):
            connection = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
            connection.request(method, session + path, None if body is None else json.dumps(body),
                               {"Content-Type": "application/json"})
            response = connection.getresponse()
            value = json.loads(response.read())["value"]
            if response.status != 200:
                raise RuntimeError(f"{method} {path}: {value}")
            return value

        for _ in range(100):
            try:
                send("GET", "/status")
                break
            except OSError:
                time.sleep(0.1)
        options = {"binary": shutil.which(binary), "args": CHROME_ARGUMENTS}
        capabilities = {"goog:chromeOptions": options} if kind == "chrome" else {}
        session = "/session/" + send(
            "POST", "/session", {"capabilities": {"alwaysMatch": capabilities}})["sessionId"]

        def site(host):
            return f"https://{host}:{server.https}"

        def page(host, script):
            return f"{site(host)}/page?js={quote(script)}"

        def go(url):
            send("POST", "/url", {"url": url})

        for host in ("a.test", "sub.a.test", "b.test"):
            go(f"{site(host)}/seed?to={quote(site(host) + '/page', safe='')}")

        def hit(name):
            return f"{site('a.test')}/hit?id={name}"

        away = f"{site('b.test')}/go?status=302&to={quote(hit('redirected'), safe='')}"
        starts = {
            "typed": hit("typed"),
            "linked": page("b.test", f"location = '{hit('linked')}'"),
            "linked-same-site": page("sub.a.test", f"location = '{hit('linked-same-site')}'"),
            "redirected": page("a.test", f"location = '{away}'"),
            "posted": page("b.test", f"submit('{hit('posted')}', 'post')"),
        }
        result = {}
        for name, url in starts.items():
            go(url)
            result[name] = server.wait(name)
            # The command waits for the page, but the page only then goes on to the next one.
            for _ in range(50):
                if send("GET", "/url").startswith(hit(name)):
                    break
                time.sleep(0.1)
            send("POST", "/refresh", {})
            result[name + "-user-reloads"] = server.wait(name + "-again")

        def found(wanted=KINDS):
            cookies = {cookie["name"] for cookie in send("GET", "/cookie")}
            return "".join(name if name in cookies else "-" for name in wanted)

        go(page("b.test", f"location = '{hit('commands')}'"))
        server.wait("commands")
        result["command-reads-linked-page"] = found()
        go(page("a.test", f"frame('{page('b.test', '')}')"))
        for _ in range(50):
            frames = send("POST", "/elements", {"using": "css selector", "value": "iframe"})
            if frames:
                break
            time.sleep(0.1)
        time.sleep(1)
        send("POST", "/frame", {"id": frames[0]})
        result["command-reads-cross-site-frame"] = found()
        for name, value in KINDS.items():
            cookie = {"name": f"{name}2", "value": "1", "path": "/", "secure": True}
            send("POST", "/cookie", {"cookie": cookie | ({"sameSite": value} if value else {})})
        result["command-writes-cross-site-frame"] = found([name + "2" for name in KINDS])
        result["finished"] = "yes"
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("browsers", nargs="+", metavar="NAME=PATH",
                        help="a name that starts with servo or chrome, and its binary")
    parser.add_argument("--only", nargs="+", choices=[*SENT, *STORED], metavar="CASE")
    parser.add_argument("--pref", action="append", default=[], help="a Servo preference")
    parser.add_argument("--multiprocess", action="store_true", help="run Servo with --multiprocess")
    parser.add_argument("--webdriver", action="store_true", help="run the cases that need WebDriver")
    parser.add_argument("--allow-differences", action="store_true")
    parser.add_argument("--all", action="store_true", help="print the cases that agree too")
    parser.add_argument("--save", type=Path, help="write every result as JSON")
    parser.add_argument("--log", type=Path, help="keep each browser's output in this directory")
    args = parser.parse_args()

    results = {}
    for browser in args.browsers:
        name, _, binary = browser.partition("=")
        kind = next((kind for kind in ("servo", "chrome") if name.startswith(kind)), None)
        if kind is None or not shutil.which(binary):
            parser.error(f"Not a browser: {browser}")
        multiprocess = args.multiprocess and kind == "servo"
        log = args.log / f"{name}.log" if args.log else None
        if args.webdriver:
            results[name] = run_webdriver(kind, binary, args.pref, multiprocess, log)
        else:
            results[name] = run(kind, binary, args.only, args.pref, multiprocess, log=log)
    if args.save:
        args.save.write_text(json.dumps(results, indent=1) + "\n")
    cases = list(dict.fromkeys(case for result in results.values() for case in result))
    different = [case for case in cases if len({result.get(case) for result in results.values()}) > 1]
    width = max(map(len, cases))
    print("case".ljust(width), *(name.ljust(12) for name in results))
    for case in cases:
        if args.all or case in different or len(results) == 1:
            print(case.ljust(width), *(str(result.get(case)).ljust(12) for result in results.values()))
    print(f"{len(different)} of {len(cases)} cases differ")
    unfinished = any(result["finished"] != "yes" for result in results.values())
    return int(unfinished or bool(different) and not args.allow_differences)


if __name__ == "__main__":
    sys.exit(main())
