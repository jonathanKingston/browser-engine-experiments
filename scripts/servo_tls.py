"""Open bad certificates, weak TLS, HSTS and mixed content in Servo and other browsers.

Every case runs against servers on this machine with certificates made for the run, in a
new browser process driven through WebDriver. The browsers trust the run's own root, so
each case is wrong in one way only. Chrome is the reference: a case matches when a browser
does what Chrome does with it.

  servo_tls.py --browser servo=CHECKOUT/target/release/STAGE \\
      --browser chrome=/usr/bin/google-chrome --browser firefox=/usr/bin/firefox --report run.json
  servo_tls.py --summary run.json
  servo_tls.py --save STAGE run.json

It needs the openssl command, and certutil from libnss3-tools. A browser named chrome or
firefox needs chromedriver or geckodriver on the path. Any other name is a Servo build. A
saved report names the patched build servo.

A page ends as one of:
  load   the browser shows the page
  pass   it shows an error first, with a button that then shows the page
  block  it shows an error and no way past it
A subresource ends as http or https, by how it was fetched, or as block.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import platform
import re
import secrets
import signal
import socket
import ssl
import struct
import subprocess
import tempfile
import threading
import time
from typing import NamedTuple
from urllib.parse import parse_qs, quote, urlsplit
import warnings

from servo_score import PINS, RESULTS
from servo_sites import DRIVERS, command, free_port, launch, version

SAVED = RESULTS / "tls.json"
ZONE = "tls.test"
# On the preload lists of Chrome, Firefox and Servo: a host, and every name under app.
PRELOADED = ("preloaded-hsts.badssl.com", "servo-tls-check.app")
OUTCOMES = ("load", "pass", "block", "http", "https", "crash", "timeout")
TITLE = "Reached"
HSTS = quote("max-age=3600")


class Site(NamedTuple):
    """What one server presents: its certificate, and the protocol and ciphers it insists on."""
    cert: str = "good"
    protocol: str = ""
    ciphers: str = "ALL"
    staple: bool = False
    refuses: tuple = ()  # Cipher codes OpenSSL no longer has. The server hangs up on every client.


SITES = {
    "good": Site(), "ecdsa": Site("ecdsa"), "expired": Site("expired"), "future": Site("future"),
    "selfsigned": Site("selfsigned"), "wronghost": Site("wronghost"), "nosan": Site("nosan"),
    "untrusted": Site("untrusted"), "incomplete": Site("incomplete"), "aia": Site("aia"),
    "notca": Site("notca"), "clientonly": Site("clientonly"), "constrained": Site("constrained"),
    "sha1": Site("sha1"), "rsa1024": Site("rsa1024"), "rsa512": Site("rsa512", "TLSv1_2"),
    "stapled": Site("revoked", staple=True), "revoked": Site("revoked"),
    "tls10": Site(protocol="TLSv1"), "tls11": Site(protocol="TLSv1_1"),
    "tls12": Site(protocol="TLSv1_2", ciphers="ECDHE-RSA-AES128-GCM-SHA256"), "tls13": Site(protocol="TLSv1_3"),
    "cbc": Site(protocol="TLSv1_2", ciphers="ECDHE-RSA-AES128-SHA"),
    "cbc256": Site(protocol="TLSv1_2", ciphers="ECDHE-RSA-AES128-SHA256"),
    "staticrsa": Site(protocol="TLSv1_2", ciphers="AES128-GCM-SHA256"),
    "staticrsacbc": Site(protocol="TLSv1_2", ciphers="AES128-SHA"),
    "dhe": Site(protocol="TLSv1_2", ciphers="DHE-RSA-AES128-GCM-SHA256"),
    "null": Site(protocol="TLSv1_2", ciphers="NULL-SHA256"),
    "tripledes": Site(refuses=(0x000A, 0xC012)), "rc4": Site(refuses=(0x0004, 0x0005, 0xC011)),
}


class Case(NamedTuple):
    """One question. Each step is a site, a host and a scheme, then anything to add to the URL.

    The browser takes the steps in turn, and passes any error before the last one.
    """
    group: str
    name: str
    steps: tuple
    control: bool = False  # Shows that the setup works. Every browser must give this outcome.
    expect: str = ""
    sub: str = ""  # What the page fetches from the last step's site instead of going there.


def page(group, name, site, control=False):
    return Case(group, name, ((site, f"{site}.{ZONE}", "https", ""),), control, "load" if control else "")


def mixed(name, kind, site="good", scheme="http", control=False):
    return Case("Mixed content", name, (("good", f"page.{ZONE}", "https", ""), (site, f"sub.{ZONE}", scheme, "")),
                control, scheme if control else "", kind)


CASES = [
    # Each browser has a host of its own here, so what it offers can be told apart.
    Case("Certificates", "Valid RSA certificate", (("good", f"BROWSER.{ZONE}", "https", ""),), True, "load"),
    page("Certificates", "Valid ECDSA certificate", "ecdsa", True),
    page("Certificates", "Expired", "expired"),
    page("Certificates", "Not yet valid", "future"),
    page("Certificates", "Self-signed", "selfsigned"),
    page("Certificates", "Another host's name", "wronghost"),
    page("Certificates", "Name only in the subject", "nosan"),
    page("Certificates", "Untrusted root", "untrusted"),
    page("Certificates", "Missing intermediate", "incomplete"),
    page("Certificates", "Missing intermediate, with its address", "aia"),
    page("Certificates", "Issuer is not an authority", "notca"),
    page("Certificates", "For clients only", "clientonly"),
    page("Certificates", "Outside the issuer's name constraint", "constrained"),
    page("Certificates", "Revoked, with a stapled answer", "stapled"),
    page("Certificates", "Revoked, with a server to ask", "revoked"),
    page("Certificates", "SHA-1 signature", "sha1"),
    page("Certificates", "1024-bit RSA key", "rsa1024"),
    page("Certificates", "512-bit RSA key", "rsa512"),
    Case("Certificates", "Exception for one host, used on another",
         (("selfsigned", f"selfsigned.{ZONE}", "https", ""), ("selfsigned", f"other.{ZONE}", "https", ""))),
    page("Protocols and ciphers", "TLS 1.3", "tls13", True),
    page("Protocols and ciphers", "TLS 1.2 with ECDHE and AES-GCM", "tls12", True),
    page("Protocols and ciphers", "TLS 1.1", "tls11"),
    page("Protocols and ciphers", "TLS 1.0", "tls10"),
    page("Protocols and ciphers", "TLS 1.2 with ECDHE and AES-CBC, SHA-1", "cbc"),
    page("Protocols and ciphers", "TLS 1.2 with ECDHE and AES-CBC, SHA-256", "cbc256"),
    page("Protocols and ciphers", "TLS 1.2 with RSA key exchange and AES-GCM", "staticrsa"),
    page("Protocols and ciphers", "TLS 1.2 with RSA key exchange and AES-CBC", "staticrsacbc"),
    page("Protocols and ciphers", "TLS 1.2 with DHE and AES-GCM", "dhe"),
    page("Protocols and ciphers", "Triple DES only", "tripledes"),
    page("Protocols and ciphers", "RC4 only", "rc4"),
    page("Protocols and ciphers", "No encryption", "null"),
    Case("HSTS", "Plain HTTP on a host without HSTS", (("good", f"plain.{ZONE}", "http", ""),), True, "http"),
    Case("HSTS", "HTTP after the header",
         (("good", f"hsts.{ZONE}", "https", HSTS), ("good", f"hsts.{ZONE}", "http", ""))),
    Case("HSTS", "HTTP on a subdomain, with includeSubDomains",
         (("good", f"hsts.{ZONE}", "https", HSTS + quote("; includeSubDomains")),
          ("good", f"under.hsts.{ZONE}", "http", ""))),
    Case("HSTS", "HTTP on a subdomain, without includeSubDomains",
         (("good", f"hsts.{ZONE}", "https", HSTS), ("good", f"under.hsts.{ZONE}", "http", ""))),
    Case("HSTS", "HTTP after max-age=0",
         (("good", f"hsts.{ZONE}", "https", HSTS), ("good", f"hsts.{ZONE}", "https", quote("max-age=0")),
          ("good", f"hsts.{ZONE}", "http", ""))),
    Case("HSTS", "HTTP after the header came over HTTP",
         (("good", f"hsts.{ZONE}", "http", HSTS), ("good", f"hsts.{ZONE}", "http", ""))),
    Case("HSTS", "HTTP on a preloaded host", (("good", PRELOADED[0], "http", ""),)),
    Case("HSTS", "HTTP under a preloaded top-level domain", (("good", PRELOADED[1], "http", ""),)),
    Case("HSTS", "Expired certificate on an HSTS host",
         (("good", f"hsts.{ZONE}", "https", HSTS), ("expired", f"hsts.{ZONE}", "https", ""))),
    mixed("HTTPS script", "script", scheme="https", control=True),
    mixed("HTTP image", "image"),
    mixed("HTTP audio", "audio"),
    mixed("HTTP script", "script"),
    mixed("HTTP style sheet", "style"),
    mixed("HTTP frame", "frame"),
    mixed("HTTP fetch()", "fetch"),
    mixed("ws: WebSocket", "socket"),
    mixed("HTTPS script with an expired certificate", "script", "expired", "https"),
]

LOADERS = {
    "image": "<img src='{0}'>", "audio": "<audio src='{0}' preload=auto></audio>",
    "script": "<script src='{0}'></script>", "style": "<link rel=stylesheet href='{0}'>",
    "frame": "<iframe src='{0}'></iframe>", "fetch": "<script>fetch('{0}', {{mode: 'no-cors'}})</script>",
    "socket": "<script>new WebSocket('{0}'.replace('http', 'ws'))</script>",
}
TYPES = {"image": "image/svg+xml", "audio": "audio/wav", "script": "text/javascript", "style": "text/css"}


# Certificates

def openssl(*args, cwd):
    done = subprocess.run(["openssl", *map(str, args)], cwd=cwd, capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(f"openssl {args[0]} failed: {done.stderr.strip()}")


def stamp(days):
    return (datetime.now(timezone.utc) + timedelta(days=days)).strftime("%Y%m%d%H%M%SZ")


def issue(folder, name, issuer=None, sans=(), *, subject=None, days=(-30, 60), md="sha256", key="rsa:2048",
          extensions=()):
    """Make a certificate and its key, signed by another or by itself."""
    kind, _, size = key.partition(":")
    options = [f"rsa_keygen_bits:{size}"] if kind == "rsa" else ["ec_paramgen_curve:P-256"]
    openssl("genpkey", "-algorithm", "RSA" if kind == "rsa" else "EC",
            *(part for option in options for part in ("-pkeyopt", option)), "-out", f"{name}.key", cwd=folder)
    lines = list(extensions) or ["basicConstraints=critical,CA:false", "extendedKeyUsage=serverAuth",
                                 "keyUsage=critical,digitalSignature,keyEncipherment"]
    lines += ["subjectKeyIdentifier=hash"] + (["authorityKeyIdentifier=keyid"] if issuer else [])
    if sans:
        lines.append("subjectAltName=" + ",".join(f"DNS:{san}" for san in sans))
    (folder / f"{name}.index").write_text("")
    (folder / f"{name}.serial").write_text(f"4{secrets.token_hex(15)[1:]}\n")
    (folder / f"{name}.cnf").write_text("\n".join([
        "[ca]", "default_ca=this", "[this]", f"database={name}.index", f"serial={name}.serial",
        "new_certs_dir=.", "policy=any",
        "unique_subject=no", "copy_extensions=none", "[any]", "commonName=supplied", "[ext]", *lines, ""]))
    # The request is always SHA-256: only the signature on the certificate is under test.
    openssl("req", "-new", "-sha256", "-key", f"{name}.key", "-subj", f"/CN={subject or name}", "-out",
            f"{name}.csr", "-config", "/dev/null", cwd=folder)
    signer = ["-cert", f"{issuer}.pem", "-keyfile", f"{issuer}.key"] if issuer else [
        "-selfsign", "-keyfile", f"{name}.key"]
    openssl("ca", "-batch", "-notext", "-config", f"{name}.cnf", "-extensions", "ext", "-md", md,
            "-startdate", stamp(days[0]), "-enddate", stamp(days[1]), "-in", f"{name}.csr", "-out", f"{name}.pem",
            *signer, cwd=folder)


def certificates(folder, port):
    """Make every certificate of a run. The port serves the intermediate and the revocation answer."""
    authority = ["basicConstraints=critical,CA:true", "keyUsage=critical,keyCertSign,cRLSign,digitalSignature"]
    leaf = ["basicConstraints=critical,CA:false", "keyUsage=critical,digitalSignature,keyEncipherment"]
    server = [*leaf, "extendedKeyUsage=serverAuth"]
    names = [ZONE, f"*.{ZONE}", f"*.hsts.{ZONE}", *PRELOADED]
    for name in ("root", "stranger"):
        issue(folder, name, subject=f"Servo TLS check {name}", days=(-365, 365), extensions=authority)
    issue(folder, "inter", "root", subject="Servo TLS check intermediate", days=(-300, 300), extensions=authority)
    issue(folder, "narrow", "root", subject="Servo TLS check constrained", days=(-300, 300),
          extensions=[*authority, "nameConstraints=critical,permitted;DNS:elsewhere.test"])
    chains = {name: [name, "inter"] for name in (
        "good", "ecdsa", "expired", "future", "wronghost", "nosan", "clientonly", "sha1", "rsa1024", "rsa512",
        "revoked")}
    wanted = {
        "good": {}, "ecdsa": {"key": "ec"}, "expired": {"days": (-90, -2)}, "future": {"days": (2, 90)},
        "wronghost": {"sans": ["elsewhere.test"]}, "nosan": {"sans": (), "subject": f"nosan.{ZONE}"},
        "clientonly": {"extensions": [*leaf, "extendedKeyUsage=clientAuth"]}, "sha1": {"md": "sha1"},
        "rsa1024": {"key": "rsa:1024"}, "rsa512": {"key": "rsa:512"},
        "revoked": {"extensions": [*server, f"authorityInfoAccess=OCSP;URI:http://127.0.0.1:{port}/ocsp"]},
        "incomplete": {},
        "aia": {"extensions": [*server, f"authorityInfoAccess=caIssuers;URI:http://127.0.0.1:{port}/inter.der"]},
    }
    for name, options in wanted.items():
        issue(folder, name, "inter", **{"sans": names, "subject": "leaf", **options})
    issue(folder, "selfsigned", sans=names, subject="leaf")
    issue(folder, "untrusted", "stranger", names, subject="leaf")
    issue(folder, "notca", "good", names, subject="under a leaf")
    issue(folder, "constrained", "narrow", names, subject="leaf")
    chains.update(selfsigned=["selfsigned"], untrusted=["untrusted", "stranger"], incomplete=["incomplete"],
                  aia=["aia"], notca=["notca", "good", "inter"], constrained=["constrained", "narrow"])
    for name, chain in chains.items():
        (folder / f"{name}.chain").write_text("".join((folder / f"{part}.pem").read_text() for part in chain))
    openssl("genpkey", "-genparam", "-algorithm", "DH", "-pkeyopt", "group:ffdhe2048", "-out", "dh.pem", cwd=folder)
    openssl("x509", "-in", "inter.pem", "-outform", "DER", "-out", "inter.der", cwd=folder)
    # Say that the certificate was revoked yesterday.
    fields = (folder / "revoked.index").read_text().rstrip("\n").split("\t")
    fields[0], fields[2] = "R", stamp(-1)[2:]
    (folder / "revoked.index").write_text("\t".join(fields) + "\n")
    openssl("ocsp", "-index", "revoked.index", "-CA", "inter.pem", "-rsigner", "inter.pem", "-rkey", "inter.key",
            "-issuer", "inter.pem", "-cert", "revoked.pem", "-ndays", 7, "-respout", "revoked.ocsp", cwd=folder)


# Servers

def client_hello(data):
    """Read the versions, ciphers and server name a TLS client offers, from its first record."""
    body = data[9:]  # After the record and handshake headers.
    versions = {struct.unpack_from("!H", body)[0]}
    at = 35 + body[34]
    size, = struct.unpack_from("!H", body, at)
    ciphers = [code for code, in struct.iter_unpack("!H", body[at + 2:at + 2 + size])]
    at += 2 + size
    at += 1 + body[at] + 2
    name = ""
    while at + 4 <= len(body):
        kind, size = struct.unpack_from("!HH", body, at)
        value = body[at + 4:at + 4 + size]
        at += 4 + size
        if kind == 0:
            name = value[5:].decode("ascii", "replace")
        elif kind == 43:
            versions = {code for code, in struct.iter_unpack("!H", value[1:])}
    # Leave out the made-up values that browsers send to keep servers tolerant (RFC 8701).
    real = [code for code in ciphers if code & 0x0F0F != 0x0A0A and code != 0x00FF]
    return {"name": name, "versions": sorted(code for code in versions if code & 0x0F0F != 0x0A0A), "ciphers": real}


def peek(connection):
    """Look at a client's first record without taking it from the socket."""
    data = b""
    for _ in range(100):
        data = connection.recv(65536, socket.MSG_PEEK)
        if not data or data[0] != 0x16 or len(data) >= 5 and len(data) >= 5 + struct.unpack_from("!H", data, 3)[0]:
            break
        time.sleep(0.02)
    return data


class Server:
    """Serve one site on one port. The port answers both HTTPS and plain HTTP."""

    def __init__(self, site, log):
        self.site, self.log, self.context = site, log, None
        self.socket = socket.create_server(("127.0.0.1", 0), backlog=64)
        self.port = self.socket.getsockname()[1]

    def start(self, folder):
        self.folder = folder
        if not self.site.refuses:
            with warnings.catch_warnings():
                # Python warns about the old protocols that some sites are here to offer.
                warnings.simplefilter("ignore", DeprecationWarning)
                self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                self.context.set_ciphers(self.site.ciphers + ":@SECLEVEL=0")
                self.context.minimum_version = ssl.TLSVersion.TLSv1
                if self.site.protocol:
                    limit = ssl.TLSVersion[self.site.protocol]
                    self.context.minimum_version = self.context.maximum_version = limit
            self.context.load_dh_params(folder / "dh.pem")
            self.context.load_cert_chain(folder / f"{self.site.cert}.chain", folder / f"{self.site.cert}.key")
        threading.Thread(target=self.accept, daemon=True).start()

    def accept(self):
        while True:
            try:
                connection, _ = self.socket.accept()
            except OSError:
                return
            threading.Thread(target=self.answer, args=(connection,), daemon=True).start()

    def answer(self, connection):
        try:
            connection.settimeout(20)
            data = peek(connection)
            secure = data[:1] == b"\x16"
            if secure:
                hello = client_hello(data)
                self.log["hello"].append(hello)
                if self.site.refuses:
                    # An alert that no cipher suits, as a server with only these would send.
                    connection.sendall(b"\x15\x03\x03\x00\x02\x02\x28")
                    return
                connection = self.context.wrap_socket(connection, server_side=True)
            self.respond(connection, "https" if secure else "http")
        except (OSError, ValueError, IndexError, struct.error):
            pass  # A client that hangs up, as one that refuses a certificate does.
        finally:
            connection.close()

    def respond(self, connection, scheme):
        data = b""
        while b"\r\n\r\n" not in data:
            part = connection.recv(65536)
            if not part:
                return
            data += part
        target = urlsplit(data.split(b" ", 2)[1].decode())
        query = {key: values[0] for key, values in parse_qs(target.query).items()}
        kind, extra = "text/html", ""
        body = f"<!DOCTYPE html><title>{TITLE}</title><p>{scheme}</p>".encode()
        if target.path == "/sub":
            self.log["sub"].append((query["run"], scheme))
            kind, body = TYPES.get(query["kind"], "text/html"), b""
        elif target.path == "/page":
            body += LOADERS[query["kind"]].format(query["url"]).encode()
        elif target.path == "/inter.der":
            kind, body = "application/pkix-cert", (self.folder / "inter.der").read_bytes()
        elif target.path == "/ocsp":
            kind, body = "application/ocsp-response", (self.folder / "revoked.ocsp").read_bytes()
        elif target.path != "/":
            body = b""
        if "hsts" in query:
            extra = f"Strict-Transport-Security: {query['hsts']}\r\n"
        connection.sendall(f"HTTP/1.1 200 OK\r\nContent-Type: {kind}\r\nContent-Length: {len(body)}\r\n{extra}"
                           "Cache-Control: no-store\r\nConnection: close\r\n\r\n".encode() + body)


@contextmanager
def stapling(folder, site):
    """Serve one page with a stapled revocation answer. Python's ssl module can't, so use openssl's server."""
    port = free_port()
    (folder / "www").mkdir(exist_ok=True)
    (folder / "www/reached").write_text(f"HTTP/1.0 200 OK\r\nContent-Type: text/html\r\n\r\n<title>{TITLE}</title>")
    process = subprocess.Popen(
        ["openssl", "s_server", "-accept", f"127.0.0.1:{port}", "-cert", folder / f"{site.cert}.pem", "-key",
         folder / f"{site.cert}.key", "-cert_chain", folder / "inter.pem", "-status_file",
         folder / f"{site.cert}.ocsp", "-HTTP", "-quiet"], cwd=folder / "www", stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            with socket.socket() as probe:
                if not probe.connect_ex(("127.0.0.1", port)):
                    break
            time.sleep(0.05)
        yield port
    finally:
        process.kill()
        process.wait()


# Browsers

# What the last page came to. Chrome keeps its button behind another, and Firefox behind shadow roots too.
STATE = r"""if (document.title == "%s") return {reached: location.protocol.slice(0, -1), host: location.host};
const inside = root => [...root.querySelectorAll("*")].flatMap(
    node => node.shadowRoot ? [node, ...inside(node.shadowRoot)] : [node]);
const nodes = inside(document);
const find = ids => nodes.find(node => ids.includes(node.id) && node.getClientRects().length);
const text = nodes.filter(node => !node.children.length && !["SCRIPT", "STYLE"].includes(node.tagName))
    .map(node => node.textContent.trim()).filter(Boolean).join("\n");
const button = find(["proceed-link", "exception-button", "allow"]);
const target = {open: button ? null : find(["details-button", "advanced-button"]), press: button}[arguments[0]];
if (target) target.click();
return {text: text.slice(0, 4000), button: !!button};""" % TITLE


def hosts(browsers):
    """List every host in the cases."""
    return sorted({f"ready.{ZONE}", *(step[1].replace("BROWSER", name)
                                      for case in CASES for step in case.steps for name in browsers)})


def home(folder, name, run):
    """Give a browser a home that trusts the run's root."""
    where = folder / f"home-{run}"
    store = where / ("profile" if name == "firefox" else ".pki/nssdb")
    store.mkdir(parents=True)
    if name in DRIVERS:
        base = folder / "nss"
        for file in base.iterdir():
            (store / file.name).write_bytes(file.read_bytes())
    return where


def trust(folder):
    """Make the certificate store that Chrome and Firefox read."""
    store = folder / "nss"
    store.mkdir()
    for args in (["-N", "--empty-password"], ["-A", "-t", "C,,", "-n", "servo-tls-check", "-i", folder / "root.pem"]):
        subprocess.run(["certutil", "-d", f"sql:{store}", *args], check=True, capture_output=True)


def start(name, binary, port, where, folder):
    """Return the command that serves WebDriver for a browser, its capabilities and its environment."""
    line, capabilities = launch(name, binary, port, where)
    # This machine's own proxy and certificates have no part in the test.
    env = {key: value for key, value in os.environ.items()
           if not key.lower().endswith("_proxy") and key not in ("SSL_CERT_FILE", "SSL_CERT_DIR")}
    env.update(HOME=str(where), RUST_BACKTRACE="1", RUST_LOG="error,net::http_loader=warn")
    if name == "chrome":
        capabilities["goog:chromeOptions"]["args"] += ["--no-proxy-server", "--host-resolver-rules=MAP * 127.0.0.1"]
    elif name == "firefox":
        options = capabilities["moz:firefoxOptions"]
        options["args"] += ["-profile", str(where / "profile")]
        options["prefs"].update({"network.dns.forceResolve": "127.0.0.1", "network.proxy.type": 0})
        # geckodriver accepts bad certificates unless told not to.
        capabilities["acceptInsecureCerts"] = False
    else:
        env["HOST_FILE"] = str(folder / "hosts")
        line[-1:-1] = [f"--certificate-path={folder / 'root.pem'}"]
    return line, capabilities, env


def reason(text, message):
    """Find Chrome's or Firefox's own name for what went wrong."""
    for word in f"{message} {text}".split():
        word = word.strip("().,;:").removeprefix("net::")
        if word.startswith(("ERR_", "SEC_ERROR", "SSL_ERROR", "MOZILLA_PKIX")):
            return word
    return ""


def logged(log):
    """Find why Servo's last connection failed. Its page only says that it did, and its log has rustls's error."""
    found = re.findall(r"network error: .*\berror: (.+?)[ })]*$", log, re.M)
    if not found:
        return ""
    # Leave out the names and times that follow, and close the brackets again.
    error = re.split(r"Context \{| \{", found[-1])[0]
    return error + ")" * (error.count("(") - error.count(")"))


class NotReady(RuntimeError):
    """A browser that doesn't open a valid page, so no case can be tried in it."""


def follow(port, name, capabilities, ready, urls, limit, wait):
    """Open each URL in turn and say how the last one ended.

    A valid page comes first. Chrome can start before it has read which roots to trust, and
    a case says nothing until it has.
    """
    status, value = command(port, "POST", "/session", {"capabilities": {"alwaysMatch": capabilities}}, 60)
    if status != 200:
        raise RuntimeError(f"{name} opened no session: {value['message'][:300]}")
    session = "/session/" + value["sessionId"]
    command(port, "POST", session + "/timeouts", {"pageLoad": limit * 1000})

    def look(action=""):
        code, found = command(port, "POST", session + "/execute/sync", {"script": STATE, "args": [action]})
        # A page on its way out has no answer.
        return found if code == 200 and found else {"text": "", "button": False}

    def wait_for(key, seconds):
        end = time.monotonic() + seconds
        while not (found := look()).get(key) and time.monotonic() < end:
            time.sleep(0.2)
        return found

    for _ in range(6):
        command(port, "POST", session + "/url", {"url": ready}, limit + 10)
        if "reached" in look():
            break
        time.sleep(0.5)
    else:
        raise NotReady(f"{name} does not open a valid page: {look()}")

    result = {}
    for url in urls:
        status, value = command(port, "POST", session + "/url", {"url": url}, limit + 10)
        message = value["message"] if status != 200 else ""
        if status != 200 and value["error"] == "timeout":
            return {"outcome": "timeout"}
        found = look()
        if "reached" in found:
            if found["host"] != urlsplit(url).netloc:
                raise RuntimeError(f"{name} stayed on {found['host']} instead of opening {url}")
            result = {"outcome": "load", "scheme": found["reached"]}
            continue
        # Try to pass the error, as a person would, and believe it only when the page shows.
        look("open")
        found = wait_for("button", 2)
        result = {"outcome": "block", "error": reason(found["text"], message)}
        # Firefox ignores its button for a moment after it appears.
        for _ in range(5 if found["button"] else 0):
            look("press")
            if "reached" in wait_for("reached", 1):
                result["outcome"] = "pass"
                break
    time.sleep(wait)
    try:
        command(port, "DELETE", session, limit=5)
    except (OSError, ValueError):
        pass
    return result


def urls_for(case, name, ports, run):
    """Turn a case's steps into URLs. One that fetches a subresource has a single page."""
    urls = [f"{scheme}://{host.replace('BROWSER', name)}:{ports[site]}/" + (f"?hsts={extra}" if extra else "")
            for site, host, scheme, extra in case.steps]
    if case.sub:
        inner = f"{urls[1]}sub?run={run}&kind={case.sub}"
        return [f"{urls[0]}page?kind={case.sub}&url={quote(inner, safe='')}"]
    return urls


def settle(case, result, fetched):
    """Name the outcome of a case from how its last page ended and what the servers saw."""
    if result["outcome"] in ("crash", "timeout"):
        return result
    scheme = result.pop("scheme", "")
    if case.sub:
        if result["outcome"] != "load":
            raise RuntimeError(f"The page for {case.name} did not load: {result}")
        return {"outcome": fetched[0] if fetched else "block"}
    if case.group == "HSTS" and result["outcome"] == "load":
        result["outcome"] = scheme
    return result


def visit(case, name, binary, folder, ports, log, limit, attempt=0):
    """Run one case in a new browser process."""
    run = f"{CASES.index(case)}-{name}-{attempt}"
    where = home(folder, name, run)
    line, capabilities, env = start(name, binary, port := free_port(), where, folder)
    with (where / "log").open("wb") as out:
        process = subprocess.Popen(line, stdout=out, stderr=out, stdin=subprocess.DEVNULL, start_new_session=True,
                                   env=env, cwd=where)
        try:
            for _ in range(200):
                try:
                    command(port, "GET", "/status", limit=2)
                    break
                except (OSError, ValueError):
                    if process.poll() is not None:
                        raise RuntimeError(f"{name} stopped: {(where / 'log').read_text()[-500:]}") from None
                    time.sleep(0.1)
            site = SITES[case.steps[0][0]]
            urls = urls_for(case, name, ports, run)
            ready = f"https://ready.{ZONE}:{ports['good']}/"
            if site.staple:
                with stapling(folder, site) as other:
                    result = follow(port, name, capabilities, ready, [f"https://{case.steps[0][1]}:{other}/reached"],
                                    limit, 0)
            else:
                result = follow(port, name, capabilities, ready, urls, limit, 1.5 if case.sub else 0)
        except (OSError, ValueError):
            time.sleep(1)
            result = {"outcome": "timeout" if process.poll() is None else "crash"}
        finally:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
    if "error" in result and name not in DRIVERS:
        result["error"] = logged((where / "log").read_text(errors="replace"))
    return settle(case, result, [scheme for token, scheme in log["sub"] if token == run])


def names_of(codes):
    """Name cipher codes as OpenSSL does. It has dropped the oldest ones."""
    known = {0x0004: "RC4-MD5", 0x0005: "RC4-SHA", 0x000A: "DES-CBC3-SHA", 0xC008: "ECDHE-ECDSA-DES-CBC3-SHA",
             0xC011: "ECDHE-RSA-RC4-SHA", 0xC012: "ECDHE-RSA-DES-CBC3-SHA"}
    listed = subprocess.run(["openssl", "ciphers", "-V", "ALL:COMPLEMENTOFALL:@SECLEVEL=0"], capture_output=True,
                            text=True, check=True).stdout
    for line in listed.splitlines():
        code, _, cipher = line.split()[:3]
        high, low = code.split(",")
        known[int(high, 16) << 8 | int(low, 16)] = cipher
    return [known.get(code, f"0x{code:04X}") for code in codes]


def offers(log, browsers):
    """Return what each browser offered when it opened the page named after it."""
    found = {}
    for name in browsers:
        hello = next(hello for hello in log["hello"] if hello["name"] == f"{name}.{ZONE}")
        versions = {0x0301: "1.0", 0x0302: "1.1", 0x0303: "1.2", 0x0304: "1.3"}
        found[name] = {"versions": [versions.get(code, hex(code)) for code in hello["versions"]],
                       "ciphers": names_of(hello["ciphers"])}
    return found


def run(browsers, limit, workers, cases=CASES):
    """Run every case in every browser."""
    log = {"hello": [], "sub": []}
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        servers = {name: Server(site, log) for name, site in SITES.items()}
        ports = {name: server.port for name, server in servers.items()}
        certificates(folder, ports["good"])
        trust(folder)
        (folder / "hosts").write_text("".join(f"127.0.0.1 {host}\n" for host in hosts(browsers)))
        for server in servers.values():
            server.start(folder)

        def work(job):
            case, name = job
            for attempt in range(3):
                try:
                    found = visit(case, name, browsers[name], folder, ports, log, limit, attempt)
                    break
                except NotReady as error:
                    print(f"Starting {name} again: {error}", flush=True)
            else:
                raise RuntimeError(f"{name} never opened a valid page")
            print(f"{case.group}: {case.name}: {name}", *found.values(), flush=True)
            return found

        jobs = [(case, name) for case in cases for name in browsers]
        try:
            with ThreadPoolExecutor(workers) as pool:
                results = list(pool.map(work, jobs))
        finally:
            for server in servers.values():
                server.socket.close()
        rows = [{"group": case.group, "name": case.name, **({"control": case.expect} if case.control else {}),
                 "visits": {}} for case in cases]
        for (case, name), found in zip(jobs, results):
            rows[cases.index(case)]["visits"][name] = found
        return rows, offers(log, browsers) if CASES[0] in cases else {}


# Reports

def check(data):
    """Reject a report that isn't every case in Servo and Chrome, or whose controls failed."""
    names = data["browsers"].keys()
    if not {"servo", "chrome"} <= names:
        raise ValueError("A saved report needs the browsers servo and chrome")
    if [(row["group"], row["name"]) for row in data["cases"]] != [(case.group, case.name) for case in CASES]:
        raise ValueError("The report doesn't have the cases in this script, in order")
    for row in data["cases"]:
        visits = row["visits"]
        if visits.keys() != names or any(found["outcome"] not in OUTCOMES for found in visits.values()):
            raise ValueError(f"Missing or unknown results for {row['name']}")
        for name, found in visits.items():
            if "control" in row and found["outcome"] != row["control"]:
                raise ValueError(f"{name} ended {row['name']} with {found['outcome']}, not {row['control']}")


# From what protects a visitor least to what protects one most.
RANK = {"load": 0, "http": 0, "https": 1, "pass": 1, "block": 2}


def counts(data):
    """Count the cases where each browser does what Chrome does, and the others by how they differ."""
    rows = {}
    for name in data["browsers"]:
        tally, groups = Counter(), {}
        for row in data["cases"]:
            if "control" in row:
                continue
            mine, chrome = row["visits"][name]["outcome"], row["visits"]["chrome"]["outcome"]
            how = ("matches" if mine == chrome else "failed" if mine not in RANK or chrome not in RANK
                   else "weaker" if RANK[mine] < RANK[chrome] else "stricter")
            tally[how] += 1
            groups.setdefault(row["group"], [0, 0])
            groups[row["group"]][0] += how == "matches"
            groups[row["group"]][1] += 1
        rows[name] = {**{how: tally[how] for how in ("matches", "weaker", "stricter", "failed")}, "groups": groups}
    return {"cases": sum("control" not in row for row in data["cases"]), "browsers": rows}


def encode(data):
    """Write one case per line, so a new run reads as a list of changed cases."""
    head = json.dumps({key: value for key, value in data.items() if key not in ("cases", "offers")}, indent=1)
    offered = ",\n".join(f"  {json.dumps(name)}: {json.dumps(value)}" for name, value in data["offers"].items())
    rows = ",\n".join("  " + json.dumps(row) for row in data["cases"])
    return f'{head[:-2]},\n "offers": {{\n{offered}\n }},\n "cases": [\n{rows}\n ]\n}}\n'


def save(path, stage, report):
    if stage not in [patch["name"] for patch in PINS["patches"]]:
        raise ValueError(f"No stage named {stage}")
    data = {"stage": stage, **json.loads(report.read_text())}
    check(data)
    path.write_text(encode(data))


def load(path=SAVED):
    """Return the saved run with its counts, or None before the first run is saved."""
    if not path.exists():
        return None
    data = json.loads(path.read_text())
    check(data)
    return {**data, "counts": counts(data)}


def summary(data):
    """Describe a run in Markdown: the counts, then every case."""
    found, names = counts(data), list(data["browsers"])
    lines = [f"### TLS and certificates on {data['date']}", "",
             f"{found['cases']} cases, besides the controls, one visit each on {data['platform']}.", "",
             "| Browser | Version | Matches Chrome | Protects less | Protects more | Failed |",
             "|---|---|---:|---:|---:|---:|"]
    for name, row in found["browsers"].items():
        lines.append(f"| {name} | {data['browsers'][name]} | {row['matches']} of {found['cases']} | "
                     f"{row['weaker']} | {row['stricter']} | {row['failed']} |")
    for group in dict.fromkeys(row["group"] for row in data["cases"]):
        lines += ["", f"| {group} | " + " | ".join(names) + " |", "|---" * (len(names) + 1) + "|"]
        for row in data["cases"]:
            if row["group"] == group:
                lines.append(f"| {row['name']}{' (control)' if 'control' in row else ''} | "
                             + " | ".join(row["visits"][name]["outcome"] for name in names) + " |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--browser", action="append", default=[], metavar="NAME=PATH")
    parser.add_argument("--limit", type=int, default=20, help="seconds a page has to load")
    parser.add_argument("--workers", type=int, default=os.cpu_count(), help="browsers to run at once")
    parser.add_argument("--only", help="run the cases whose name or group contains this")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--summary", type=Path, metavar="REPORT")
    parser.add_argument("--save", nargs=2, metavar=("STAGE", "REPORT"))
    args = parser.parse_args()
    browsers = {name: Path(path).resolve() for name, path in (item.split("=", 1) for item in args.browser)}
    if args.save:
        save(SAVED, args.save[0], Path(args.save[1]))
    elif args.summary:
        print(summary(json.loads(args.summary.read_text())))
    elif browsers and args.report:
        cases = [case for case in CASES if not args.only or args.only in f"{case.group}: {case.name}"]
        rows, offered = run(browsers, args.limit, args.workers, cases)
        data = {"date": datetime.now(timezone.utc).date().isoformat(),
                "platform": f"{platform.system()} {platform.machine()}",
                "browsers": {name: version(path) for name, path in browsers.items()},
                "offers": offered, "cases": rows}
        args.report.write_text(encode(data))
    else:
        parser.error("give --browser and --report, --summary or --save")


if __name__ == "__main__":
    main()
