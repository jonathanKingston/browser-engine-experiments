"""Run a single testbinding integration test in a disposable stage 3211 replay."""
import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Thread

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
import replay_servo as replay


STAGE = "blankframecanvas"
TEST_TREE = "22786c54270008ad85651af0e3508bbd7f383b41"


class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
            return self.send_error(400)
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        if self.path not in {f"/fixture/{p}.html" for p in ("match", "denied", "restrict", "omit", "report")}:
            return self.send_error(404)
        if self.path in ("/fixture/restrict.html", "/fixture/omit.html", "/fixture/report.html"):
            self.server.mode = self.path
        body = b"<!doctype html><html><head><script>globalThis.firstObservation=[typeof realmMarker,typeof Object.prototype.fixtureExpando,typeof onProbe].join(',')</script></head><body>control</body></html>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        mode = None
        if self.path == "/fixture/match.html":
            mode = getattr(self.server, "mode", None)
            self.server.mode = None
        if mode != "/fixture/omit.html":
            self.send_header("X-Servo-Test-Fixture", "dom-free")
        if mode == "/fixture/restrict.html":
            self.send_header("Content-Security-Policy", "script-src 'none'")
        if mode == "/fixture/report.html":
            self.send_header("Content-Security-Policy-Report-Only", "script-src 'none'")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def build(out):
    """Use the replay's normal lock and source overrides, including its verified JS archive."""
    engine = out / "servo"
    stage, = [s for s in replay.PINS["patches"] if s["name"] == STAGE]
    for name, tree in stage["trees"].items():
        repo = out / name
        expected = TEST_TREE if name == "servo" else tree
        if (replay.git(repo, "write-tree") != expected
                or replay.git(repo, "diff", "--name-only")
                or replay.git(repo, "ls-files", "--others", "--exclude-standard")):
            raise ValueError(f"Expected a clean staged tree {expected} in {repo}")
    crates = [key for key in stage["trees"] if key in replay.CRATES]
    # Allow an existing offline copy only when its digest also matches.
    variables = replay.engine_variables(out, crates)
    if "MOZJS_ARCHIVE" not in variables:
        raise ValueError("This focused test requires the pinned SpiderMonkey prebuild")
    expected = json.loads((replay.DATA / "mozjs-library.json").read_text())["sha256"]
    if "MOZJS_ARCHIVE" in os.environ:
        variables["MOZJS_ARCHIVE"] = str(Path(os.environ["MOZJS_ARCHIVE"]).resolve())
    with open(variables["MOZJS_ARCHIVE"], "rb") as archive:
        if hashlib.file_digest(archive, "sha256").hexdigest() != expected:
            raise ValueError("Cached SpiderMonkey archive failed digest verification")
    env = dict(os.environ, **variables)
    env.setdefault("CARGO_BUILD_JOBS", "2")
    env.setdefault("CARGO_PROFILE_TEST_DEBUG", "0")
    with replay.local_sources(out, crates) as config:
        command = [
            "cargo", "test", "--config", str(config), "--locked", "-p", "servo",
            "--no-default-features", "--features", "testbinding,aws-lc-rs,bundled,js_jit",
            "--test", "loopback_fixture", "--no-run", "--message-format=json-render-diagnostics",
        ]
        output = subprocess.check_output(command, cwd=engine, env=env, text=True)
    binary, = [row["executable"] for row in map(json.loads, output.splitlines())
               if row["reason"] == "compiler-artifact" and row["target"]["name"] == "loopback_fixture"
               and row.get("executable")]
    return binary


def run(out):
    binary = build(out)
    with HTTPServer(("127.0.0.1", 43197), Page) as main, HTTPServer(("127.0.0.1", 43198), Page) as other:
        for server in (main, other):
            Thread(target=server.serve_forever, daemon=True).start()
        try:
            result = subprocess.run(
                [binary, "--exact", "granted_navigation_starts_once", "--nocapture"],
                cwd=out / "servo", text=True, timeout=45, stdout=subprocess.PIPE,
            )
            print(result.stdout)
            result.check_returncode()
            if "1 passed" not in result.stdout or result.stdout.count("navigation ") != 14:
                raise RuntimeError("Missing navigation observations")
            if result.stdout.count("result=Some(1)") != 2 or result.stdout.count("result=None") != 12:
                raise RuntimeError("Unexpected execution count")
        finally:
            main.shutdown()
            other.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="dedicated replay with navigation.patch applied")
    run(parser.parse_args().out.resolve())
