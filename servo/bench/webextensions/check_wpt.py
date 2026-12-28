"""Run the page companion against a dedicated manifest.patch replay."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread

import check_navigation as nav

HERE = Path(__file__).resolve().parent
WPT = nav.replay.PINS["wpt"]
REPORT = b"""
add_completion_callback((tests, status) => {
  globalThis.wptResult = status.status === 0 && tests.length === 2 &&
      tests.every(t => t.status === 0)
    ? "PASS 2"
    : JSON.stringify([status.status, status.message, tests.map(t => [t.name, t.status, t.message])]);
});
"""


def handler(wpt):
    def resource(name):
        return subprocess.check_output(["git", "-C", wpt, "show", f"{WPT}:resources/{name}"])

    folder = HERE / "wpt/web-extensions"
    files = {
        "/fixture/match.html": (folder / "manifest-visibility.tentative.html").read_bytes(),
        "/fixture/resources/manifest-visibility-worker.js":
            (folder / "resources/manifest-visibility-worker.js").read_bytes(),
        "/resources/testharness.js": resource("testharness.js"),
        "/resources/testharnessreport.js": resource("testharnessreport.js") + REPORT,
    }

    class Page(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
                return self.send_error(400)
            if self.path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
                return
            if self.path not in files:
                return self.send_error(404)
            body = files[self.path]
            html = self.path == "/fixture/match.html"
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8" if html else "text/javascript")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            if html:
                self.send_header("X-Servo-Test-Fixture", "dom-free")
            self.end_headers()
            self.wfile.write(body)

    return Page


def run(out, wpt):
    page = handler(wpt)
    # Verify the exact clean replay and prebuilt library before adding a temporary test.
    nav.build(out, manifest=True)
    engine = out / "servo"
    replay = nav.replay
    stage, = [s for s in replay.PINS["patches"] if s["name"] == nav.STAGE]
    crates = [key for key in stage["trees"] if key in replay.CRATES]
    env = dict(os.environ, **replay.engine_variables(out, crates))
    if "MOZJS_ARCHIVE" in os.environ:
        env["MOZJS_ARCHIVE"] = str(Path(os.environ["MOZJS_ARCHIVE"]).resolve())
    env.setdefault("CARGO_BUILD_JOBS", "2")
    env.setdefault("CARGO_PROFILE_TEST_DEBUG", "0")
    with TemporaryDirectory(dir=engine / "components/servo/tests", prefix="visibility_") as tmp:
        target = Path(tmp)
        shutil.copyfile(HERE / "wpt_webview.rs", target / "main.rs")
        with replay.local_sources(out, crates) as config:
            command = [
                "cargo", "test", "--config", str(config), "--locked", "-p", "servo",
                "--no-default-features", "--features", "testbinding,aws-lc-rs,bundled,js_jit",
                "--test", target.name, "--no-run", "--message-format=json-render-diagnostics",
            ]
            output = subprocess.check_output(command, cwd=engine, env=env, text=True)
        binary, = [r["executable"] for r in map(json.loads, output.splitlines())
                   if r["reason"] == "compiler-artifact" and r["target"]["name"] == target.name
                   and r.get("executable")]
        with ThreadingHTTPServer(("127.0.0.1", 43197), page) as main, ThreadingHTTPServer(
            ("127.0.0.1", 43198), page
        ) as other:
            for server in (main, other):
                Thread(target=server.serve_forever, daemon=True).start()
            try:
                result = subprocess.run(
                    [binary, "--exact", "manifest_visibility", "--nocapture"],
                    cwd=engine, text=True, timeout=120, stdout=subprocess.PIPE,
                )
                print(result.stdout)
                result.check_returncode()
                if "1 passed" not in result.stdout or result.stdout.count("harness=PASS tests=2") != 6:
                    raise RuntimeError("Incomplete isolation checks")
            finally:
                main.shutdown()
                other.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--wpt", type=Path, required=True, help="WPT git clone containing the pinned resources")
    args = parser.parse_args()
    run(args.out.resolve(), args.wpt.resolve())
