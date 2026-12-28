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


ROOT_TREE = "38d38f69db1aa74590d0f93381bc6fb488a30064"


MANIFEST_TREE = "f7fda0a8c96e4304c4737d735dbc2c75573639c7"


class Page(BaseHTTPRequestHandler):
    root_attribute = False
    manifest = False

    def do_GET(self):
        if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
            return self.send_error(400)
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        controls = {"restrict", "omit", "report"}
        if self.root_attribute:
            controls.add("alternate")
        if self.path in {f"/fixture/{p}.html" for p in controls}:
            self.server.mode = self.path
        elif self.path not in ("/fixture/match.html", "/fixture/denied.html"):
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        mode = None
        if self.path == "/fixture/match.html":
            mode = getattr(self.server, "mode", None)
            self.server.mode = None
        root = "<html>"
        first = ""
        if self.root_attribute:
            seed = "other" if mode == "/fixture/alternate.html" else "page"
            root = f"<html data-fixture='{seed}'>"
            first = (
                "globalThis.wrapperLeak=typeof document.documentElement.privateOnly;"
                "document.documentElement.pageOnly=1;"
                "globalThis.atFirstScript=document.documentElement.dataset.fixture;"
            )
        if self.manifest:
            first = (
                "if (typeof globalThis.chrome?.runtime?.getManifest !== 'undefined' || "
                "typeof globalThis.browser?.runtime?.getManifest !== 'undefined' || "
                "typeof globalThis.getManifest !== 'undefined') throw new Error('page binding');"
            )
        body = (
            f"<!doctype html>{root}<head><script>{first}"
            "globalThis.firstObservation=[typeof realmMarker,typeof Object.prototype.fixtureExpando,"
            "typeof onProbe].join(',')</script></head><body>control</body></html>"
        ).encode("ascii")
        if mode != "/fixture/omit.html":
            self.send_header("X-Servo-Test-Fixture", "live-root" if self.root_attribute else "dom-free")
        if mode == "/fixture/restrict.html":
            self.send_header("Content-Security-Policy", "script-src 'none'")
        if mode == "/fixture/report.html":
            self.send_header("Content-Security-Policy-Report-Only", "script-src 'none'")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class RootPage(Page):
    root_attribute = True


class ManifestPage(Page):
    manifest = True


def build(out, root_attribute=False, manifest=False):
    """Use the replay's normal lock and source overrides, including its verified JS archive."""
    if root_attribute and manifest:
        raise ValueError("The two overlays require separate replays")
    test_tree = MANIFEST_TREE if manifest else ROOT_TREE if root_attribute else TEST_TREE
    engine = out / "servo"
    stage, = [s for s in replay.PINS["patches"] if s["name"] == STAGE]
    for name, tree in stage["trees"].items():
        repo = out / name
        expected = test_tree if name == "servo" else tree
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


def run(out, root_attribute=False, manifest=False):
    binary = build(out, root_attribute, manifest)
    handler = ManifestPage if manifest else RootPage if root_attribute else Page
    with HTTPServer(("127.0.0.1", 43197), handler) as main, HTTPServer(("127.0.0.1", 43198), handler) as other:
        for server in (main, other):
            Thread(target=server.serve_forever, daemon=True).start()
        try:
            result = subprocess.run(
                [binary, "--exact", "granted_navigation_starts_once", "--nocapture"],
                cwd=out / "servo", text=True, timeout=45, stdout=subprocess.PIPE,
            )
            print(result.stdout)
            result.check_returncode()
            expected = (3, 0, 1, 13) if manifest else (2, 1, 0, 13) if root_attribute else (2, 0, 0, 12)
            if "1 passed" not in result.stdout or result.stdout.count("navigation ") != sum(expected):
                raise RuntimeError("Missing navigation observations")
            counts = tuple(result.stdout.count(f"result={value}") for value in ("Some(1)", "Some(0)", "Some(2)", "None"))
            if counts != expected:
                raise RuntimeError("Unexpected execution count")
        finally:
            main.shutdown()
            other.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="dedicated replay with navigation.patch applied")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--manifest", action="store_true", help="also requires manifest.patch")
    mode.add_argument("--root-attribute", action="store_true", help="also requires root-attribute.patch")
    args = parser.parse_args()
    run(args.out.resolve(), args.root_attribute, args.manifest)
