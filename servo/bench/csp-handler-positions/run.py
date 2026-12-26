"""Bounded CSP handler-position checks on a caller-supplied Servo binary.

Browser scripting only navigates. The nonce-authorized fixture performs its own
mutations, so reported callers belong to its saved external script.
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

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MODES = ("enforce", "report-only")
POSITION_TOKENS = {
    "document-write": ("document", "write", "("),
    # Assignment bytecode may retain the right-hand expression's source position.
    "inner-html": ("container", "innerHTML", "=", "markup"),
    "insert-adjacent-html": ("container", "insertAdjacentHTML", "("),
}


def fixtures():
    script = (HERE / "probe.js").read_text()
    expected = {}
    for number, line in enumerate(script.splitlines(), 1):
        if "// @position " not in line:
            continue
        name = line.split("// @position ", 1)[1].strip()
        if name in expected:
            raise ValueError(f"Duplicate position marker: {name}")
        tokens = POSITION_TOKENS.get(name, ("element", "setAttribute", "("))
        expected[name] = {"line": number,
                          "columns": sorted({line.index(token) + 1 for token in tokens}),
                          "sourceFile": "/probe.js"}
    for name in ("parser-near", "parser-far"):
        expected[name] = {"line": 0, "columns": [0, 1], "sourceFile": None}
    def button(name):
        return (f'<button id="{name}" onclick="/*case:{name}*/'
                'this.dataset.executions=String(+(this.dataset.executions||0)+1);'
                f"this.dataset.lastCase='{name}'\">"
                f'{name}</button>\n')
    page = ('<!doctype html>\n<meta charset="utf-8">\n'
            '<title>CSP handler source positions</title>\n<body>\n'
            '<pre id="result">running</pre>\n'
            '<script nonce="position" src="/probe.js"></script>\n'
            + button("parser-near") + '\n' * 48 + button("parser-far"))
    return {"index.html": page.encode(), "probe.js": script.encode(),
            "expected.json": (json.dumps(expected, indent=2) + "\n").encode()}


def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--fixtures-dir", type=Path)
    parser.add_argument("--fixtures-only", action="store_true")
    parser.add_argument("--mode", choices=MODES, action="append")
    parser.add_argument("--browser-arg", action="append", default=[])
    parser.add_argument("--timeout", type=float, default=20)
    args = parser.parse_args()
    if not args.fixtures_only and args.binary is None:
        parser.error("--binary is required unless --fixtures-only is set")
    if args.binary is not None and not args.binary.is_file():
        parser.error("--binary must name an existing file")
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    assets = fixtures()
    fixture_dir = args.fixtures_dir or args.output.with_suffix(".fixtures")
    fixture_dir.mkdir(parents=True, exist_ok=True)
    for name, body in assets.items():
        (fixture_dir / name).write_bytes(body)
    fixture_hashes = {name: hashlib.sha256(body).hexdigest() for name, body in assets.items()}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.fixtures_only:
        print(json.dumps({"fixtures": str(fixture_dir), "sha256": fixture_hashes,
                          "cases_per_mode": 13, "position_cases_per_mode": 12}, indent=2))
        return 0

    rows = {}
    reports = {mode: [] for mode in MODES}
    done = threading.Event()
    policies = {}
    for mode in MODES:
        header = "Content-Security-Policy" + ("-Report-Only" if mode == "report-only" else "")
        policies[mode] = (header, "script-src 'nonce-position'; "
                          "script-src-attr 'none' 'report-sample'; "
                          f"report-uri /report?mode={mode}")

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            request = urlparse(self.path)
            name = {"/": "index.html", "/probe.js": "probe.js",
                    "/expected.json": "expected.json"}.get(request.path)
            if name is None:
                self.send_error(404)
                return
            mode = parse_qs(request.query).get("mode", ["enforce"])[0]
            if mode not in MODES:
                self.send_error(400)
                return
            body = assets[name]
            self.send_response(200)
            content_type = {"index.html": "text/html", "probe.js": "text/javascript",
                            "expected.json": "application/json"}[name]
            self.send_header("Content-Type", content_type + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            if name == "index.html":
                self.send_header(*policies[mode])
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            request = urlparse(self.path)
            mode = parse_qs(request.query).get("mode", [None])[0]
            if mode not in MODES or request.path not in ("/done", "/report"):
                self.send_error(400)
                return
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 200000:
                self.send_error(413)
                return
            try:
                body = json.loads(self.rfile.read(length))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self.send_error(400)
                return
            if request.path == "/done":
                rows[mode] = body
                done.set()
            else:
                reports[mode].append(body)
            self.send_response(204)
            self.end_headers()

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
            url = f"http://127.0.0.1:{server.server_port}/?mode={mode}"
            try:
                with Browser(args.binary, args=args.browser_arg,
                             log=args.output.with_suffix(f".{mode}.log")) as browser:
                    browser.call("POST", "/url", {"url": url})
                    if not done.wait(args.timeout):
                        rows[mode] = {"error": f"Fixture did not finish in {args.timeout} seconds",
                                      "pass": False, "done": False}
            except Exception as error:
                rows[mode] = {"error": str(error), "pass": False, "done": False}
            print(json.dumps({"mode": mode, "pass": rows[mode].get("pass", False),
                              "cases": len(rows[mode].get("cases", [])),
                              "error": rows[mode].get("error")}), flush=True)
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join()
        tempfile.TemporaryDirectory = original_temporary_directory
        checks = [check for row in rows.values() for case in row.get("cases", [])
                  for check in case["checks"]]
        checks.extend(check for row in rows.values() for check in row.get("checks", []))
        record = {"engine": "servo", "binary": str(args.binary.resolve()),
                  "binary_sha256": digest(args.binary), "browser_arguments": args.browser_arg,
                  "browser_helper": "scripts/servo_browser.py; experimental features enabled",
                  "fixture_directory": str(fixture_dir), "fixture_sha256": fixture_hashes,
                  "http_policies": policies, "results": rows, "http_reports": reports,
                  "summary": {"checks": len(checks),
                              "passed": sum(check["pass"] for check in checks),
                              "failed": sum(not check["pass"] for check in checks)},
                  "limits": ["Binary hash does not establish its source provenance.",
                             "No inert adoption security correction is asserted.",
                             "Parser-handler sourceFile is recorded without a new expectation.",
                             "HTTP report payloads are retained; per-case counts assert DOM events."]}
        args.output.write_text(json.dumps(record, indent=2) + "\n")
    return 0 if rows and all(row.get("pass") for row in rows.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
