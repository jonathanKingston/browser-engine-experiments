"""Check nullable ReportingObserver CSP source positions on a supplied Servo.

This separate fixture preserves the stable run.py/probe.js measurements. The
report-to directive enables observation; endpoint delivery is outside its scope.
"""
import argparse
import hashlib
import http.server
import json
from pathlib import Path
import sys
import tempfile
import threading
from urllib.parse import parse_qs, urlparse

from run import digest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MODES = ("enforce", "report-only")


def fixtures():
    script = (HERE / "report-observer.js").read_text()
    marked = [(number, line) for number, line in enumerate(script.splitlines(), 1)
              if "// @position dynamic-observer" in line]
    if len(marked) != 1:
        raise ValueError("Expected exactly one dynamic-observer source marker")
    number, line = marked[0]
    expected = {"parser": {"sourceFile": None, "lineNumber": None, "columns": None},
                "dynamic": {"sourceFile": "/report-observer.js", "lineNumber": number,
                            "columns": sorted({line.index(token) + 1
                                               for token in ("element", "setAttribute", "(")})}}
    page = ('<!doctype html>\n<meta charset="utf-8">\n'
            '<title>CSP ReportingObserver source positions</title>\n<body>\n'
            '<script nonce="observer" src="/report-observer.js"></script>\n'
            '<button id="parser-observer" onclick="/*case:parser-observer*/'
            'this.dataset.executions=String(+(this.dataset.executions||0)+1)">parser</button>\n')
    return {"index.html": page.encode(), "report-observer.js": script.encode(),
            "observer-expected.json": (json.dumps(expected, indent=2) + "\n").encode()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--fixtures-only", action="store_true")
    parser.add_argument("--browser-arg", action="append", default=[])
    parser.add_argument("--mode", choices=MODES, action="append")
    parser.add_argument("--timeout", type=float, default=20)
    args = parser.parse_args()
    if not args.fixtures_only and (args.binary is None or not args.binary.is_file()):
        parser.error("--binary must name an existing file")
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    assets = fixtures()
    fixture_dir = args.output.with_suffix(".fixtures")
    fixture_dir.mkdir(parents=True, exist_ok=True)
    for name, body in assets.items():
        (fixture_dir / name).write_bytes(body)
    hashes = {name: hashlib.sha256(body).hexdigest() for name, body in assets.items()}
    if args.fixtures_only:
        print(json.dumps({"fixtures": str(fixture_dir), "sha256": hashes,
                          "cases_per_mode": 2, "expected_assertions_per_mode": 48}, indent=2))
        return 0
    policies = {mode: ("Content-Security-Policy" + ("-Report-Only" if mode == "report-only" else ""),
                       "script-src 'nonce-observer'; script-src-attr 'none' 'report-sample'; "
                       "report-to position-observer") for mode in MODES}
    results = {}
    done = threading.Event()

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            request = urlparse(self.path)
            name = "index.html" if request.path == "/" else request.path.lstrip("/")
            if name not in assets:
                self.send_error(404)
                return
            mode = parse_qs(request.query).get("mode", ["enforce"])[0]
            if mode not in MODES:
                self.send_error(400)
                return
            self.send_response(200)
            content_type = ("text/html" if name.endswith("html") else
                            "text/javascript" if name.endswith("js") else "application/json")
            self.send_header("Content-Type", content_type + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(assets[name])))
            if name == "index.html":
                self.send_header(*policies[mode])
            self.end_headers()
            self.wfile.write(assets[name])

        def do_POST(self):
            request = urlparse(self.path)
            mode = parse_qs(request.query).get("mode", [None])[0]
            if request.path != "/done" or mode not in MODES:
                self.send_error(400)
                return
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 100000:
                self.send_error(413)
                return
            try:
                results[mode] = json.loads(self.rfile.read(length))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self.send_error(400)
                return
            self.send_response(204)
            self.end_headers()
            done.set()

        def log_message(self, *args):
            pass

    sys.path.insert(0, str(ROOT / "scripts"))
    from servo_browser import Browser
    original_temporary_directory = tempfile.TemporaryDirectory
    def compatible_temporary_directory(*pos, **kwargs):
        if sys.version_info < (3, 10):
            kwargs.pop("ignore_cleanup_errors", None)
        return original_temporary_directory(*pos, **kwargs)
    tempfile.TemporaryDirectory = compatible_temporary_directory
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        for mode in args.mode or MODES:
            done.clear()
            try:
                with Browser(args.binary, args=args.browser_arg,
                             log=args.output.with_suffix(f".{mode}.log")) as browser:
                    browser.call("POST", "/url", {"url": f"http://127.0.0.1:{server.server_port}/?mode={mode}"})
                    if not done.wait(args.timeout):
                        results[mode] = {"done": False, "pass": False,
                                         "error": f"Fixture did not finish in {args.timeout} seconds"}
            except Exception as error:
                results[mode] = {"done": False, "pass": False, "error": str(error)}
            print(json.dumps({"mode": mode, "pass": results[mode].get("pass"),
                              "error": results[mode].get("error")}), flush=True)
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join()
        tempfile.TemporaryDirectory = original_temporary_directory
        checks = [check for row in results.values() for case in row.get("cases", [])
                  for check in case["checks"]]
        checks.extend(check for row in results.values() for check in row.get("checks", []))
        record = {"engine": "servo", "binary": str(args.binary.resolve()),
                  "binary_sha256": digest(args.binary), "browser_arguments": args.browser_arg,
                  "browser_helper": "scripts/servo_browser.py; experimental features enabled",
                  "fixture_directory": str(fixture_dir), "fixture_sha256": hashes,
                  "http_policies": policies, "results": results,
                  "summary": {"checks": len(checks), "passed": sum(check["pass"] for check in checks),
                              "failed": sum(not check["pass"] for check in checks)},
                  "limits": ["No report endpoint is configured or delivery claimed.",
                             "Binary hash requires separately recorded source provenance.",
                             "No inert-handler adoption correction is asserted."]}
        args.output.write_text(json.dumps(record, indent=2) + "\n")
    return 0 if results and all(row.get("pass") for row in results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
