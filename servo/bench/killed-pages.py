"""Close and kill the processes of pages while they send a lot, and watch the browser."""
import argparse
import http.server
import os
from pathlib import Path
import random
import re
import signal
import subprocess
import tempfile
import threading
import time

HOSTS = 5
# Each frame is on another site, so it has a process of its own.
OUTER = """<!doctype html><body>outer<script>
let count = 0;
function next() {
  document.querySelector("iframe")?.remove();
  const frame = document.createElement("iframe");
  frame.width = 600, frame.height = 400;
  frame.src = `http://s${count++ % HOSTS}.localhost:PORT/inner`;
  document.body.append(frame);
}
next();
setInterval(next, 700);
</script>"""
INNER = {
    "lists": """<!doctype html><div id=root></div><script>
root.innerHTML = Array.from({length: 4000}, (_, i) =>
  `<p>Section ${i}${" lorem ipsum dolor sit amet".repeat(4)}</p>`).join("");
let i = 0;
(function change() {
  root.firstChild.textContent = `frame ${i++}`;
  requestAnimationFrame(change);
})();
</script>""",
    "messages": """<!doctype html><script>
const text = "x".repeat(20e6);
setInterval(() => parent.postMessage(text, "*"));
</script>""",
}


class Handler(http.server.BaseHTTPRequestHandler):
    inner = 0
    latest = 0.0
    send = "lists"

    def do_GET(self):
        page = INNER[Handler.send] if self.path == "/inner" else OUTER
        if self.path == "/inner":
            Handler.inner += 1
            Handler.latest = time.monotonic()
        body = page.replace("PORT", str(self.server.server_port)).replace("HOSTS", str(HOSTS)).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


def megabytes(path, field):
    return int(re.search(rf"{field}:\s+(\d+)", Path(path).read_text())[1]) // 1024


def children(pid):
    return [int(child) for child in subprocess.run(
        ["pgrep", "-P", str(pid)], capture_output=True, text=True).stdout.split()]


def resident(pid):
    try:
        return megabytes(f"/proc/{pid}/status", "VmRSS")
    except (OSError, TypeError):
        return 0  # It ended in the meantime.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--send", choices=INNER, default="lists")
    parser.add_argument("--seconds", type=int, default=75)
    parser.add_argument("--seed", type=int, default=4)
    args = parser.parse_args()
    random.seed(args.seed)
    Handler.send = args.send
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as directory:
        hosts = Path(directory) / "hosts"
        hosts.write_text("".join(f"127.0.0.1 {name}.localhost\n"
                                 for name in ["outer", *(f"s{i}" for i in range(HOSTS))]))
        env = {key: value for key, value in os.environ.items() if "proxy" not in key.lower()}
        env["HOST_FILE"] = str(hosts)
        shared = megabytes("/proc/meminfo", "Shmem")
        log = Path(directory) / "log"
        with log.open("wb") as output:
            browser = subprocess.Popen(
                [args.binary, "--headless", f"http://outer.localhost:{server.server_port}/"],
                stdout=output, stderr=output, env=env, start_new_session=True)
        time.sleep(1.2)
        outer = min(children(browser.pid))
        kills = peak = 0
        end = time.monotonic() + args.seconds
        while time.monotonic() < end and browser.poll() is None:
            time.sleep(random.uniform(0.2, 0.9))
            sizes = {pid: resident(pid) for pid in [browser.pid, *children(browser.pid)]}
            peak = max(peak, sum(sizes.values()))
            # A frame's process is over 110 MB once it has built its sections.
            frames = [pid for pid, size in sizes.items() if pid not in (browser.pid, outer) and size > 110]
            if frames and random.random() < 0.5:
                try:
                    os.kill(random.choice(frames), signal.SIGKILL)
                    kills += 1
                except ProcessLookupError:
                    pass
        alive = browser.poll() is None
        # The outer page asks for a new frame every 0.7 seconds.
        goes_on = alive and time.monotonic() - Handler.latest < 10
        files = len(os.listdir(f"/proc/{browser.pid}/fd")) if alive else 0
        if alive:
            os.killpg(browser.pid, signal.SIGKILL)
        browser.wait()
        time.sleep(1)
        print(f"{'alive' if goes_on else 'STOPPED' if alive else 'ENDED'} after {Handler.inner} frames and {kills} killed processes. "
              f"The browser had {files} open files. All processes had up to {peak} MB. "
              f"{megabytes('/proc/meminfo', 'Shmem') - shared} MB more shared memory is left.")
        for line in log.read_text(errors="replace").splitlines():
            if "panicked" in line or "panic_hook" in line:
                print(line)
        return not goes_on


if __name__ == "__main__":
    raise SystemExit(main())
