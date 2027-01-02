"""End the processes of pages with canvases, and see what the browser keeps of them."""
import argparse
import http.server
import os
from pathlib import Path
import re
import signal
import subprocess
import tempfile
import threading
import time

# Each frame is on another site, so it has a process of its own.
OUTER = """<!doctype html><body>outer<script>
let count = 0;
async function next() {
  if ((await (await fetch("/next")).text()) !== "yes") return setTimeout(next, 50);
  document.querySelector("iframe")?.remove();
  const frame = document.createElement("iframe");
  frame.src = `http://s${count++ % 5}.localhost:PORT/inner`;
  document.body.append(frame);
  setTimeout(next, 50);
}
next();
</script>"""
DRAW = {
    "webgl": """const gl = c.getContext("webgl");
gl.clearColor(0, 1, 0, 1), gl.clear(gl.COLOR_BUFFER_BIT);
gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));""",
    "2d": """const context = c.getContext("2d");
context.fillStyle = "green", context.fillRect(0, 0, 2000, 2000), context.getImageData(0, 0, 1, 1);""",
    "none": "",
}


class Handler(http.server.BaseHTTPRequestHandler):
    kind = "none"
    ask = threading.Event()
    drawn = threading.Event()

    def do_GET(self):
        body = ""
        if self.path == "/next":
            body = "yes" if Handler.ask.is_set() else "no"
            Handler.ask.clear()
        elif self.path == "/drawn":
            Handler.drawn.set()
        elif self.path == "/inner":
            body = ("<!doctype html><canvas id=c width=2000 height=2000></canvas><script>" + DRAW[Handler.kind]
                    + "requestAnimationFrame(() => setTimeout(() => fetch('/drawn'), 100))</script>")
        else:
            body = OUTER.replace("PORT", str(self.server.server_port))
        body = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


def children(pid):
    return {int(child) for child in subprocess.run(
        ["pgrep", "-P", str(pid)], capture_output=True, text=True).stdout.split()}


def measure(pid):
    status = Path(f"/proc/{pid}/status").read_text()
    return int(re.search(r"VmRSS:\s+(\d+)", status)[1]) // 1024, len(os.listdir(f"/proc/{pid}/fd"))


def run(binary, kind, kill, frames):
    Handler.kind = kind
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as directory:
        hosts = Path(directory) / "hosts"
        hosts.write_text("".join(f"127.0.0.1 {name}.localhost\n" for name in ["outer", *(f"s{i}" for i in range(5))]))
        env = {key: value for key, value in os.environ.items() if "proxy" not in key.lower()}
        env["HOST_FILE"] = str(hosts)
        browser = subprocess.Popen(
            [binary, "--headless", "--multiprocess", f"http://outer.localhost:{server.server_port}/"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env, start_new_session=True)
        try:
            time.sleep(2)
            outer = children(browser.pid)
            sizes = []
            for _ in range(frames):
                Handler.drawn.clear()
                Handler.ask.set()
                if not Handler.drawn.wait(20):
                    return f"stopped after {len(sizes)} frames"
                if kill:
                    for pid in children(browser.pid) - outer:
                        try:
                            os.kill(pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                    time.sleep(0.3)
                sizes.append(measure(browser.pid))
            if browser.poll() is not None:
                return "the browser ended"
            (memory, files), (more_memory, more_files) = sizes[frames // 4], sizes[-1]
            count = frames - 1 - frames // 4
            return (f"{memory} to {more_memory} MB, {files} to {more_files} open files: "
                    f"{(more_memory - memory) / count:.1f} MB and {(more_files - files) / count:.1f} files per process")
        finally:
            if browser.poll() is None:
                os.killpg(browser.pid, signal.SIGKILL)
            browser.wait()
            server.shutdown()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path, nargs="+")
    parser.add_argument("--frames", type=int, default=40)
    args = parser.parse_args()
    for kill in (True, False):
        for kind in DRAW:
            for binary in args.binary:
                print(f"{'killed' if kill else 'removed'}, {kind}, {binary.name}: {run(binary, kind, kill, args.frames)}", flush=True)


if __name__ == "__main__":
    main()
