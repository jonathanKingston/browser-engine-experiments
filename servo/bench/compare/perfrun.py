#!/usr/bin/env python3
"""Cross-browser page timing harness.

Serves local pages, injects a tiny reporter into every HTML response and
launches each browser fresh per sample. Pages report through synchronous XHR so
the same page works unchanged in Servo, Chrome and Firefox.

Usage:
  perfrun.py --jobs jobs-mb.json --browser head=historyobjects --browser base=/path/to/servoshell \
      --browsers head,base,chrome,firefox --rounds 5 --out results.jsonl

See compare.md for the page mounts, job format and result fields.
"""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = next((d for d in HERE.parents if (d / "servo/pins.json").is_file()), Path.cwd())
MOUNTS = {
    "/p/": HERE / "pages",
    "/gen/": REPO / ".runs" / "compare" / "pages",
    "/bench/": REPO / "servo" / "bench",
    "/ext/": REPO / ".runs" / "ext",
}
HARNESS = (HERE / "harness.js").read_text()
W, H = 1024, 768

# --browser NAME=PATH overrides these paths. Any other name is a Servo build,
# and a bare executable name resolves under .runs/servo-current/servo/target/release/.
BROWSERS = {
    "chrome": Path(shutil.which("google-chrome") or "/usr/bin/google-chrome"),
    "firefox": Path(shutil.which("firefox") or "/usr/bin/firefox"),
}
FIREFOX_PREFS = HERE / "firefox-user.js"
# Everything else is a Servo build. "safari" is the web view that scripts/servo_safari.py builds on a Mac.
OTHERS = ("chrome", "firefox", "safari")


def browser_path(name, value):
    path = Path(value)
    if name not in OTHERS and len(path.parts) == 1:
        path = REPO / ".runs/servo-current/servo/target/release" / path
    return path.resolve()


def browser_prefs(specs, names):
    """Resolve each override once, before starting the first round."""
    prefs = {}
    for spec in specs:
        name, _, setting = spec.partition("=")
        key, separator, value = setting.partition("=")
        if (name not in names or name in OTHERS or not key or not separator or not value
                or key in prefs.get(name, {})):
            raise ValueError(f"Expected a Servo name and a unique preference, got {spec!r}")
        prefs.setdefault(name, {})[key] = value
    return prefs


def pref_args(prefs, name):
    return [arg for key, value in prefs.get(name, {}).items() for arg in ("--pref", f"{key}={value}")]


def command(name, url, tmp, extra):
    exe = str(BROWSERS[name.split("@")[0]])
    if name not in OTHERS:
        args = [exe, "--headless", f"--window-size={W}x{H}", "--temporary-storage",
                "--enable-experimental-web-platform-features"]
        if "@" in name:  # e.g. servo-head@y1 → single layout thread
            for flag in name.split("@")[1].split(","):
                if flag.startswith("y"):
                    args += ["-y", flag[1:]]
                if flag == "noexp":
                    args.remove("--enable-experimental-web-platform-features")
        return args + extra + [url]
    if name == "chrome":
        return [exe, "--headless=new", "--no-sandbox", f"--user-data-dir={tmp}",
                f"--window-size={W},{H}", "--no-first-run", "--no-default-browser-check",
                "--disable-background-networking", "--disable-component-update",
                "--disable-sync", "--disable-features=Translate,OptimizationHints,MediaRouter",
                "--metrics-recording-only", "--mute-audio",
                # Without these, Chrome asks for the user's keychain on macOS and waits for an answer.
                "--use-mock-keychain", "--password-store=basic", *extra, url]
    if name == "firefox":
        # The prefs turn off telemetry, updates and timer coarsening.
        shutil.copy(FIREFOX_PREFS, Path(tmp) / "user.js")
        return [exe, "--headless", "--no-remote", "--profile", tmp,
                "--window-size", f"{W},{H}", *extra, url]
    if name == "safari":
        # The view would measure the page after it settles. The harness stops it long before that.
        return [exe, url, f"{tmp}/page.png", os.devnull, "--size", f"{W}x{H}",
                "--limit", "86400", "--settle", "86400", *extra]
    raise ValueError(name)


def group_rss_mb(pgid):
    """Sum proportional memory (PSS) of every process in the browser's process group."""
    total = 0
    for stat in Path("/proc").glob("[0-9]*/stat"):
        try:
            fields = stat.read_text().rsplit(")", 1)[1].split()
            if int(fields[2]) == pgid:
                # PSS splits shared pages between processes, so multi-process
                # browsers are not double counted.
                rollup = (stat.parent / "smaps_rollup").read_text()
                total += int(re.search(r"^Pss:\s+(\d+) kB", rollup, re.M).group(1)) * 1024
        except (OSError, ValueError, IndexError):
            pass
    return total / 1e6


def group_cpu_seconds(pgid):
    """User plus system CPU time of every process in the group."""
    ticks = 0
    for stat in Path("/proc").glob("[0-9]*/stat"):
        try:
            fields = stat.read_text().rsplit(")", 1)[1].split()
            if int(fields[2]) == pgid:
                ticks += int(fields[11]) + int(fields[12])
        except (OSError, ValueError, IndexError):
            pass
    return ticks / os.sysconf("SC_CLK_TCK")


def browser_env():
    """Only what a browser needs: no proxies (pages are local) and no credentials."""
    keep = {k: os.environ[k] for k in ("PATH", "HOME", "TMPDIR", "LLVM_PROFILE_FILE") if k in os.environ}
    return dict(keep, LANG="C.UTF-8", LIBGL_ALWAYS_SOFTWARE="1", **EXTRA_ENV)


EXTRA_ENV = {}
PROFILE_DIR = None
PERF = os.environ.get("PERF", "perf")


class Quiet(ThreadingHTTPServer):
    daemon_threads = True
    # Python's default of 5 drops connections when a page loads many scripts at once.
    request_queue_size = 128

    def handle_error(self, request, client_address):
        pass


class Store:
    def __init__(self):
        self.lock = threading.Condition()
        self.runs = {}

    def add(self, run, kind, payload):
        with self.lock:
            entry = self.runs.setdefault(run, {"events": [], "first_request": None})
            payload["kind"] = kind
            payload["wall"] = time.monotonic()
            entry["events"].append(payload)
            self.lock.notify_all()

    def first(self, run):
        with self.lock:
            entry = self.runs.setdefault(run, {"events": [], "first_request": None})
            if entry["first_request"] is None:
                entry["first_request"] = time.monotonic()


STORE = Store()


class Handler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def translate(self):
        path = urllib.parse.urlsplit(self.path).path
        for prefix, root in MOUNTS.items():
            if path.startswith(prefix):
                rel = urllib.parse.unquote(path[len(prefix):])
                target = (root / rel).resolve()
                if root.resolve() in target.parents or target == root.resolve():
                    return target
        return None

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length)
        try:
            payload = json.loads(body or b"{}")
        except ValueError:
            payload = {"raw": body.decode("utf-8", "replace")}
        kind = urllib.parse.urlsplit(self.path).path.strip("/").replace("__", "")
        STORE.add(payload.get("run", ""), kind, payload)
        self.send_response(204)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        run = query.get("__run", [None])[0]
        if run:
            STORE.first(run)
        target = self.translate()
        if target is None or not target.exists():
            self.send_error(404)
            return
        if target.is_dir():
            target = target / "index.html"
        data = target.read_bytes()
        ctype = self.guess_type(str(target))
        if target.suffix in (".html", ".htm") and run:
            data = inject(data)
            ctype = "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)


def inject(data):
    tag = b"<script>" + HARNESS.encode() + b"</script>"
    match = re.match(rb"\s*(<!doctype[^>]*>)", data, re.I)
    if match:
        return data[:match.end()] + tag + data[match.end():]
    return tag + data


def serve(port):
    server = Quiet(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def finished(events, job):
    done = job.get("done", "load")
    if done == "load":
        need = "probe" if job.get("probe") else "load"
        return any(e["kind"] == need for e in events)
    if done == "done":
        return any(e["kind"] == "done" for e in events)
    pattern = re.compile(done)
    hits = [e for e in events if e["kind"] == "log" and pattern.search(e.get("msg", ""))]
    return len(hits) >= job.get("count", 1)


def run_one(name, job, port, sample, extra=()):
    run = f"{name}-{job['id']}-{sample}-{os.getpid()}-{time.monotonic_ns()}"
    sep = "&" if "?" in job["url"] else "?"
    path, _, frag = job["url"].partition("#")
    url = f"http://127.0.0.1:{port}{path}{sep}__run={urllib.parse.quote(run)}"
    if job.get("probe"):
        url += "&__probe=1"
    if frag:
        url += "#" + frag
    tmp = tempfile.mkdtemp(prefix="perf-")
    argv = command(name, url, tmp, list(job.get("args", {}).get(name.split("@")[0], [])) + list(extra))
    if PROFILE_DIR and name not in OTHERS:
        data = Path(PROFILE_DIR) / f"{name}-{job['id']}-{sample}.perf.data"
        argv = [PERF, "record", "-F", "1999", "--call-graph", "dwarf,32768", "-o", str(data), "--", *argv]
    timeout = job.get("timeout", 60)
    start = time.monotonic()
    log = open(Path(tmp) / "stdout.txt", "wb")
    proc = subprocess.Popen(argv, stdout=log, stderr=subprocess.STDOUT,
                            start_new_session=True, env=browser_env())
    status = "timeout"
    peak = 0.0
    end = None
    while end is None and time.monotonic() - start < timeout:
        with STORE.lock:
            entry = STORE.runs.get(run, {"events": []})
            if finished(entry["events"], job):
                status, end = "ok", time.monotonic()
            elif proc.poll() is not None:
                status, end = f"exit {proc.returncode}", time.monotonic()
            else:
                STORE.lock.wait(0.25)
        # Sample memory outside the lock so page reports are never delayed.
        peak = max(peak, group_rss_mb(proc.pid))
    end = end or time.monotonic()
    idle_cpu = None
    if status == "ok" and job.get("idle_cpu"):
        time.sleep(1.0)
        before = group_cpu_seconds(proc.pid)
        time.sleep(job["idle_cpu"])
        idle_cpu = 100 * (group_cpu_seconds(proc.pid) - before) / job["idle_cpu"]
    if PROFILE_DIR and name not in OTHERS:
        # Let perf flush its data before anything is killed.
        try:
            os.killpg(proc.pid, signal.SIGINT)
            proc.wait(timeout=120)
        except (ProcessLookupError, subprocess.TimeoutExpired):
            pass
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    proc.wait()
    log.close()
    entry = STORE.runs.pop(run, {"events": [], "first_request": None})
    tail = (Path(tmp) / "stdout.txt").read_bytes()[-4000:].decode("utf-8", "replace")
    shutil.rmtree(tmp, ignore_errors=True)
    result = {
        "browser": name, "job": job["id"], "sample": sample, "status": status,
        "wall_total": end - start,
        "rss_mb": round(peak, 1),
        "idle_cpu_pct": idle_cpu,
        "wall_first_request": (entry["first_request"] - start) if entry["first_request"] else None,
        "events": [{k: v for k, v in e.items() if k != "run"} | {"wall": e["wall"] - start}
                   for e in entry["events"]],
    }
    if status != "ok":
        result["stdout_tail"] = tail
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", required=True)
    parser.add_argument("--only", help="regex on job id")
    parser.add_argument("--browser", action="append", default=[], metavar="NAME=PATH",
                        help="a Servo build to run under NAME, or the chrome or firefox executable")
    parser.add_argument("--browsers", default="chrome,firefox",
                        help="comma-separated names to run, in order")
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--out", required=True)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--servo-arg", action="append", default=[])
    parser.add_argument("--profile-dir", help="record Servo runs with perf into this directory")
    args = parser.parse_args()
    for spec in args.browser:
        name, _, path = spec.partition("=")
        if not name or not path:
            parser.error(f"--browser expects NAME=PATH, got {spec!r}")
        BROWSERS[name] = browser_path(name, path)
    for name in args.browsers.split(","):
        base = name.split("@")[0]
        if base not in BROWSERS:
            parser.error(f"unknown browser {name!r}: add it with --browser {base}=PATH")
        if not os.access(BROWSERS[base], os.X_OK):
            parser.error(f"{base}: {BROWSERS[base]} is not an executable; set it with --browser {base}=PATH")
    global PROFILE_DIR
    PROFILE_DIR = args.profile_dir
    if PROFILE_DIR:
        Path(PROFILE_DIR).mkdir(parents=True, exist_ok=True)
    jobs = json.loads(Path(args.jobs).read_text())
    if args.only:
        jobs = [j for j in jobs if re.search(args.only, j["id"])]
    browsers = args.browsers.split(",")
    serve(args.port)
    with open(args.out, "a") as out:
        for job in jobs:
            for sample in range(args.rounds):
                for name in browsers:  # interleave browsers within each round
                    extra = args.servo_arg if name not in OTHERS else []
                    result = run_one(name, job, args.port, sample, extra)
                    out.write(json.dumps(result) + "\n")
                    out.flush()
                    brief = summarize(result)
                    print(f"{job['id']:32} {name:12} #{sample} {result['status']:8} "
                          f"{result['wall_total']:7.2f}s {brief}", flush=True)


def summarize(result):
    for e in result["events"]:
        if e["kind"] == "load":
            return f"load={e.get('loadEventEnd', 0):.0f}ms frame={e.get('frame', 0):.0f}ms"
    logs = [e.get("msg", "") for e in result["events"] if e["kind"] == "log"]
    return (logs[-1][:90] if logs else "")


if __name__ == "__main__":
    main()
