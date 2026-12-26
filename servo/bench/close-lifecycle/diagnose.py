"""Paired window-close observations; official WPT remains a separate validation."""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import threading
import time
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
from servo_browser import Browser


CASES = [
    {"name": "official-opaque-allowed", "sandbox": "allow-scripts allow-top-navigation", "official": True, "expect_closed": True},
    {"name": "official-opaque-denied", "sandbox": "allow-scripts", "official": True, "expect_closed": False},
    {"name": "official-cross-denied", "sandbox": "allow-scripts", "cross": True, "official": True, "expect_closed": False},
    {"name": "same-saved", "sandbox": "allow-scripts allow-same-origin allow-top-navigation", "saved": True, "expect_closed": True},
    {"name": "same-after", "sandbox": "allow-scripts allow-same-origin allow-top-navigation", "expect_closed": True},
    {"name": "opaque-saved", "sandbox": "allow-scripts allow-top-navigation", "saved": True, "expect_closed": True},
    {"name": "opaque-after", "sandbox": "allow-scripts allow-top-navigation", "expect_closed": True},
    {"name": "cross-saved", "sandbox": "allow-scripts allow-same-origin allow-top-navigation", "cross": True, "saved": True, "expect_closed": True},
    {"name": "cross-after", "sandbox": "allow-scripts allow-same-origin allow-top-navigation", "cross": True, "expect_closed": True},
    {"name": "opaque-denied", "sandbox": "allow-scripts", "saved": True, "expect_closed": False},
    {"name": "cross-unsandboxed", "cross": True, "saved": True, "expect_closed": True},
    {"name": "opaque-disowned", "sandbox": "allow-scripts allow-top-navigation", "disowned": True, "saved": True, "expect_closed": True},
    {"name": "opaque-stale-opener", "sandbox": "allow-scripts allow-top-navigation", "stale": True, "saved": True, "expect_closed": True},
    {"name": "opaque-repeated-close", "sandbox": "allow-scripts allow-top-navigation", "saved": True, "repeat": True, "expect_closed": True},
    {"name": "opaque-navigate-after-close", "sandbox": "allow-scripts allow-top-navigation", "saved": True, "navigate": True, "expect_closed": True},
    {"name": "same-remove-after-close", "sandbox": "allow-scripts allow-same-origin allow-top-navigation", "saved": True, "remove": True, "expect_closed": True},
]

OFFICIAL_HELPER = """<!doctype html>
<script>
try { window.top.close(); } catch(e) {}
window.parent.opener.postMessage('done', '*');
</script>
"""

PROBE = """
const cfg = CONFIG;
const mark = (stage, extra = {}) => {
  const value = {stage, ...extra};
  console.log('CLOSE_LIFECYCLE ' + cfg.id + ' ' + JSON.stringify(value));
  fetch(cfg.events + '?id=' + encodeURIComponent(cfg.id) + '&data=' +
    encodeURIComponent(JSON.stringify(value)), {mode:'no-cors', keepalive:true}).catch(() => {});
};
const kind = value => value === null ? 'null' : value === undefined ? 'undefined' : 'window';
let saved;
mark('started');
if (cfg.saved) {
  try {
    saved = parent.opener;
    mark('saved-opener', {kind:kind(saved), closed:saved ? saved.closed : null});
    if (saved) saved.postMessage({case:cfg.id, stage:'before'}, '*');
  } catch (error) { mark('saved-error', {error:String(error)}); }
}
try {
  top.close();
  if (cfg.repeat) top.close();
  mark('after-close-call', {closed:top.closed});
} catch (error) { mark('close-error', {error:String(error)}); }
if (cfg.navigate) {
  try { location.href = 'about:blank'; mark('navigation-requested'); }
  catch (error) { mark('navigation-error', {error:String(error)}); }
}
if (cfg.remove) {
  try { frameElement.remove(); mark('frame-removed'); }
  catch (error) { mark('removal-error', {error:String(error)}); }
}
let target;
try {
  target = cfg.saved ? saved : parent.opener;
  mark('post-close-opener', {kind:kind(target), closed:target ? target.closed : null});
  if (target) target.postMessage({case:cfg.id, stage:'after'}, '*');
  mark('post-call-returned');
} catch (error) { mark('post-error', {error:String(error)}); }
Promise.resolve().then(() => {
  mark('microtask', {closed:top.closed});
  try { if (target) target.postMessage({case:cfg.id, stage:'microtask'}, '*'); }
  catch (error) { mark('microtask-error', {error:String(error)}); }
});
mark('script-end');
"""

SETUP = """
const cfg = arguments[0];
window.__close_messages = [];
window.addEventListener('message', event => window.__close_messages.push({
  data:event.data, origin:event.origin, sourceNull:event.source === null
}));
if (cfg.stale) {
  window.__old_opener = open('about:blank');
  window.__old_opener.document.write('<script>window.__close_child = open("about:blank");<\\/script>');
  window.__close_popup = window.__old_opener.__close_child;
  window.__close_setup = {openerIsIntermediate:window.__close_popup.opener === window.__old_opener};
  window.__old_opener.close();
} else {
  window.__close_popup = open('about:blank');
  window.__close_setup = {};
}
if (cfg.disowned) window.__close_popup.opener = null;
window.__close_setup.openerNull = window.__close_popup.opener === null;
return window.__close_setup;
"""

APPEND_FRAME = """
const cfg = arguments[0];
const frame = window.__close_popup.document.createElement('iframe');
if ('sandbox' in cfg) frame.sandbox = cfg.sandbox;
frame.src = cfg.url;
window.__close_popup.document.body.appendChild(frame);
return true;
"""


def digest(path):
    with Path(path).open("rb") as source:
        result = hashlib.sha256()
        for block in iter(lambda: source.read(1024 * 1024), b""):
            result.update(block)
        return result.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", nargs=3, action="append", required=True,
                        metavar=("NAME", "BUILD_RECORD", "PREFS"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--case", action="append", choices=[row["name"] for row in CASES])
    parser.add_argument("--observe", type=float, default=2.0)
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--omit-single-process-for", action="append", default=[], metavar="NAME",
                        help="Older Servo CLIs already default to one process and reject this flag")
    args = parser.parse_args()
    if args.observe <= 0:
        parser.error("--observe must be positive")
    if not 1 <= args.repeat <= 100:
        parser.error("--repeat must be between 1 and 100")
    args.output.mkdir(parents=True, exist_ok=True)
    events = {}
    configs = {}
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urlsplit(self.path)
            query = parse_qs(parsed.query)
            if parsed.path == "/event":
                with lock:
                    events.setdefault(query["id"][0], []).append(json.loads(query["data"][0]))
                content = b"ok"
            elif parsed.path == "/frame":
                cfg = configs[query["id"][0]]
                content = (OFFICIAL_HELPER if cfg.get("official") else
                           "<!doctype html><script>" + PROBE.replace("CONFIG", json.dumps(cfg)) + "</script>").encode()
            else:
                content = b"<!doctype html><title>Window-close lifecycle control</title>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(content)))
            try:
                self.end_headers()
                self.wfile.write(content)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    other = f"http://localhost:{server.server_port}"
    rows = [row for row in CASES if not args.case or row["name"] in args.case]
    rows = [dict(row, repetition=repetition) for repetition in range(args.repeat) for row in rows]
    reports = []
    try:
        for variant, record_path, prefs in args.variant:
            record = json.loads(Path(record_path).read_text())
            binary = record["binary"]
            binary_hash = digest(binary)
            if binary_hash != record["binary_sha256"]:
                raise ValueError(f"Binary differs from build record: {variant}")
            log = args.output / (variant + ".log")
            observations = []
            browser_args = ["--prefs-file", prefs]
            if variant not in args.omit_single_process_for:
                browser_args.insert(0, "--single-process")
            with Browser(binary, args=browser_args, log=log) as browser:
                for row in rows:
                    cfg = dict(row, id=f"{variant}:{row['name']}:{row['repetition']}", events=base + "/event")
                    cfg["url"] = (other if cfg.get("cross") else base) + "/frame?id=" + cfg["id"]
                    configs[cfg["id"]] = cfg
                    browser.call("POST", "/url", {"url": base + "/?case=" + cfg["id"]}, timeout=30)
                    setup = browser.run(SETUP, cfg, timeout=30)
                    stale_closed = None
                    if cfg.get("stale"):
                        deadline = time.monotonic() + 5
                        while True:
                            stale_closed = browser.run("return window.__old_opener.closed", timeout=5)
                            if stale_closed or time.monotonic() > deadline:
                                break
                            time.sleep(0.05)
                    browser.run(APPEND_FRAME, cfg, timeout=30)
                    deadline = time.monotonic() + args.observe
                    while time.monotonic() < deadline:
                        time.sleep(0.05)
                    snapshot = browser.run("return {closed:window.__close_popup.closed,messages:window.__close_messages}", timeout=5)
                    with lock:
                        snapshot["fetch_milestones"] = list(events.get(cfg["id"], []))
                    snapshot["name"] = row["name"]
                    snapshot["repetition"] = row["repetition"]
                    snapshot["expected_closed"] = row["expect_closed"]
                    snapshot["closed_matches"] = snapshot["closed"] == row["expect_closed"]
                    snapshot["stale_opener_closed_before_frame"] = stale_closed
                    snapshot["setup"] = setup
                    observations.append(snapshot)
                    print(json.dumps({"variant": variant, **snapshot}), flush=True)
                    browser.run("if (!window.__close_popup.closed) window.__close_popup.close(); return true;", timeout=5)
            report = {"variant": variant, "binary_sha256": binary_hash,
                      "source_trees": record.get("source_trees"), "prefs_sha256": digest(prefs),
                      "browser_args": browser_args,
                      "observe_seconds": args.observe, "repetitions": args.repeat, "cases": observations}
            (args.output / (variant + ".json")).write_text(json.dumps(report, indent=2) + "\n")
            reports.append(report)
    finally:
        server.shutdown()
        server.server_close()
    result = {"scope": "Instrumented causal diagnostics, not official WPT results",
              "harness_sha256": digest(__file__), "official_helper_sha256": hashlib.sha256(OFFICIAL_HELPER.encode()).hexdigest(),
              "limits": ["Fetch milestones can be cancelled by teardown; absence alone does not prove script did not execute.",
                         "A cached opener changes timing and materializes the proxy; compare with the uninstrumented official helper.",
                         "Disowned and closed/stale opener cases intentionally cannot deliver completion to this harness.",
                         "No automatic full-suite pass claim; named message and closed-state observations must be interpreted separately."],
              "variants": reports}
    (args.output / "comparison.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
