"""Bounded local CSP probe; source/build provenance is supplied separately.

Usage: python3 policy_probe.py --engine servo|firefox --binary PATH --output PATH
Starts a loopback-only server and temporary isolated browser profile. The browser
page itself posts results; no privileged script creates or activates the handlers.
"""
import argparse
import hashlib
import http.server
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
POLICIES = {
    "enforce": ("Content-Security-Policy", "script-src 'nonce-audit'; script-src-attr 'none' 'report-sample'"),
    "report-only": ("Content-Security-Policy-Report-Only", "script-src 'nonce-audit'; script-src-attr 'none' 'report-sample'; report-uri /report"),
    "allow": ("Content-Security-Policy", "script-src 'nonce-audit'; script-src-attr 'unsafe-inline'"),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", choices=["servo", "firefox"], required=True)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = {}
    done = threading.Event()
    page = (HERE / "csp-inert-regression.html").read_bytes()

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            mode = parse_qs(urlparse(self.path).query).get("mode", ["enforce"])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header(*POLICIES[mode])
            self.send_header("Content-Length", str(len(page)))
            self.end_headers()
            self.wfile.write(page)

        def do_POST(self):
            body = self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 100000))
            if urlparse(self.path).path == "/done":
                mode = parse_qs(urlparse(self.path).query)["mode"][0]
                rows[mode] = json.loads(body)
                done.set()
            self.send_response(204)
            self.end_headers()

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    try:
        for mode in POLICIES:
            done.clear()
            url = f"http://127.0.0.1:{server.server_port}/?mode={mode}"
            log = args.output.with_suffix(f".{mode}.log")
            if args.engine == "servo":
                sys.path.insert(0, str(ROOT / "scripts"))
                from servo_browser import Browser
                original = tempfile.TemporaryDirectory
                def compatible(*pos, **kwargs):
                    kwargs.pop("ignore_cleanup_errors", None)
                    return original(*pos, **kwargs)
                tempfile.TemporaryDirectory = compatible
                try:
                    with Browser(str(args.binary), log=str(log)) as browser:
                        browser.call("POST", "/url", {"url": url})
                        if not done.wait(15):
                            rows[mode] = {"error": "page did not finish within 15 seconds"}
                finally:
                    tempfile.TemporaryDirectory = original
            else:
                with tempfile.TemporaryDirectory(prefix="csp-review-firefox-") as profile:
                    with log.open("w") as stream:
                        process = subprocess.Popen([str(args.binary), "--headless", "--no-remote",
                            "--profile", profile, url], stdout=stream, stderr=stream,
                            start_new_session=True)
                        try:
                            if not done.wait(20):
                                rows[mode] = {"error": "page did not finish within 20 seconds"}
                        finally:
                            if process.poll() is None:
                                os.killpg(process.pid, signal.SIGTERM)
                            try:
                                process.wait(timeout=5)
                            except subprocess.TimeoutExpired:
                                os.killpg(process.pid, signal.SIGKILL)
                                process.wait()
            print(json.dumps({"mode": mode, "result": rows[mode]}), flush=True)
    finally:
        server.shutdown()
        args.output.write_text(json.dumps({"engine": args.engine, "binary": str(args.binary),
            "fixture_sha256": hashlib.sha256(page).hexdigest(), "results": rows,
            "provenance": "Path identifies binary only; no same-pin build is asserted."}, indent=2) + "\n")


if __name__ == "__main__":
    main()
