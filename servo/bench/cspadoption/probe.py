"""Run a bounded, page-driven CSP adoption regression against a local browser.

Uses the repository's existing Servo WebDriver process wrapper. Firefox needs
only its executable: completion arrives from the page over a loopback server.
All browser profiles and servers are isolated, and output retains each assertion.
"""
import argparse
import base64
import hashlib
import http.server
import json
import os
from pathlib import Path
import platform
import signal
import subprocess
import sys
import tempfile
import threading
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = "this.dataset.ran = String(+(this.dataset.ran || 0) + 1)"
BODY_SOURCE = "this.auditBodyRuns = (this.auditBodyRuns || 0) + 1"
LARGE_SOURCE = SOURCE + ";/*" + "x" * 131072 + "*/"
REPLACEMENT = SOURCE + "; this.dataset.replaced = 'yes'"
HASHED_SOURCES = [SOURCE, BODY_SOURCE, "", ";", LARGE_SOURCE]
HASHES = " ".join("'sha256-" + base64.b64encode(hashlib.sha256(source.encode()).digest()).decode() + "'"
                  for source in HASHED_SOURCES)
POLICIES = {
    "enforce": ("Content-Security-Policy", "script-src 'nonce-audit'; script-src-attr 'none' 'report-sample'"),
    "report-only": ("Content-Security-Policy-Report-Only", "script-src 'nonce-audit'; script-src-attr 'none' 'report-sample'; report-uri /report"),
    "allow": ("Content-Security-Policy", "script-src 'nonce-audit'; script-src-attr 'unsafe-inline'"),
    "nonce": ("Content-Security-Policy", "script-src 'nonce-audit'; script-src-attr 'nonce-audit' 'report-sample'"),
    "hash-only": ("Content-Security-Policy", "script-src 'nonce-audit'; script-src-attr " + HASHES + " 'report-sample'"),
    "hash-unsafe": ("Content-Security-Policy", "script-src 'nonce-audit'; script-src-attr " + HASHES + " 'unsafe-hashes' 'report-sample'"),
}


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", choices=["servo", "firefox"], required=True)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source-tree", help="Caller-supplied source tree; provenance is recorded, not inferred")
    parser.add_argument("--pref", action="append", default=[], help="Servo preference NAME=VALUE (repeatable)")
    parser.add_argument("--expect-deferred-check", choices=["enabled", "disabled"], default="enabled",
                        help="Expected policy behavior, independent of the preferences supplied to the browser")
    parser.add_argument("--modes", nargs="+", choices=list(POLICIES), default=list(POLICIES))
    parser.add_argument("--timeout", type=float, default=45)
    args = parser.parse_args()
    if args.pref and args.engine != "servo":
        parser.error("--pref is supported only for Servo")
    args.binary = args.binary.resolve(strict=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    page = (HERE / "regression.html").read_bytes()
    rows = {}
    done = threading.Event()

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            request = urlparse(self.path)
            mode = parse_qs(request.query).get("mode", ["enforce"])[0]
            if mode not in POLICIES:
                self.send_error(400)
                return
            config = {"mode": mode, "source": SOURCE, "bodySource": BODY_SOURCE,
                      "largeSource": LARGE_SOURCE, "replacement": REPLACEMENT,
                      "hashedSources": HASHED_SOURCES,
                      "expectDeferredCheck": args.expect_deferred_check == "enabled"}
            body = (b"<!doctype html><meta charset=utf-8><title>isolated CSP context</title><body>"
                    if request.path == "/context" else
                    page.replace(b"/*CONFIG*/", b"const config = " + json.dumps(config).encode() + b";"))
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header(*POLICIES[mode])
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            request = urlparse(self.path)
            length = int(self.headers.get("Content-Length", 0))
            if length > 1024 * 1024:
                self.send_error(413)
                return
            body = self.rfile.read(length)
            if request.path == "/done":
                mode = parse_qs(request.query)["mode"][0]
                rows[mode] = json.loads(body)
                done.set()
            self.send_response(204)
            self.end_headers()

        def log_message(self, *unused):
            pass

    record = {"engine": args.engine, "binary": str(args.binary),
              "binary_sha256": sha256_file(args.binary), "source_tree": args.source_tree,
              "platform": platform.platform(), "fixture_sha256": hashlib.sha256(page).hexdigest(),
              "runner_sha256": sha256_file(Path(__file__)), "policies": POLICIES,
              "preferences": args.pref, "expected_deferred_check": args.expect_deferred_check,
              "large_source_bytes": len(LARGE_SOURCE.encode()), "timeout_seconds": args.timeout,
              "results": rows}
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        for mode in args.modes:
            done.clear()
            url = f"http://127.0.0.1:{server.server_port}/?mode={mode}"
            log = args.output.with_suffix(f".{mode}.log")
            try:
                if args.engine == "servo":
                    sys.path.insert(0, str(ROOT / "scripts"))
                    from servo_browser import Browser
                    original = tempfile.TemporaryDirectory

                    def compatible(*pos, **kwargs):
                        kwargs.pop("ignore_cleanup_errors", None)
                        return original(*pos, **kwargs)

                    tempfile.TemporaryDirectory = compatible
                    try:
                        with Browser(str(args.binary), args=[f"--pref={pref}" for pref in args.pref],
                                     log=str(log)) as browser:
                            browser.call("POST", "/url", {"url": url})
                            if not done.wait(args.timeout):
                                rows[mode] = {"error": "page did not finish before deadline"}
                    finally:
                        tempfile.TemporaryDirectory = original
                else:
                    with tempfile.TemporaryDirectory(prefix="cspadoption-firefox-") as profile:
                        with log.open("w") as stream:
                            process = subprocess.Popen([str(args.binary), "--headless", "--no-remote",
                                "--profile", profile, url], stdout=stream, stderr=stream,
                                start_new_session=True)
                            try:
                                if not done.wait(args.timeout):
                                    rows[mode] = {"error": "page did not finish before deadline"}
                            finally:
                                if process.poll() is None:
                                    os.killpg(process.pid, signal.SIGTERM)
                                try:
                                    process.wait(timeout=5)
                                except subprocess.TimeoutExpired:
                                    os.killpg(process.pid, signal.SIGKILL)
                                    process.wait()
            except Exception as error:
                rows[mode] = {"error": str(error)}
            assertions = [assertion for case in rows[mode].get("cases", [])
                          for assertion in case["assertions"]]
            rows[mode]["summary"] = {"passed": sum(item["passed"] for item in assertions),
                                     "total": len(assertions),
                                     "cases_passed": sum(case["passed"] for case in rows[mode].get("cases", [])),
                                     "cases_total": len(rows[mode].get("cases", []))}
            print(json.dumps({"mode": mode, "summary": rows[mode]["summary"],
                              "error": rows[mode].get("error")}), flush=True)
            args.output.write_text(json.dumps(record, indent=2) + "\n")
    finally:
        server.shutdown()
        server.server_close()
        args.output.write_text(json.dumps(record, indent=2) + "\n")
    return 0 if all(row.get("done") and row["summary"]["passed"] == row["summary"]["total"]
                    for row in rows.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
