"""Cut off the upload of a page in different ways, and see what the server and the browser make of it."""
import argparse
import collections
import http.server
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import threading
import time

OUTER = """<!doctype html>outer<script>
async function next() {
  const text = await (await fetch("/next")).text();
  if (text === "add") {
    const frame = document.createElement("iframe");
    frame.src = "http://inner.localhost:PORT/inner";
    document.body.append(frame);
  } else if (text === "remove") {
    document.querySelector("iframe").remove();
  }
  setTimeout(next, 50);
}
next();
</script>"""
# The server answers /arrived once it has the first part of the body.
STREAM = """let controller;
const abort = new AbortController();
const body = new ReadableStream({start(c) { controller = c; c.enqueue(new Uint8Array(1000)); }});
fetch("/upload", {method: "POST", body, duplex: "half", signal: abort.signal}).then(
  () => fetch("/page?loaded"), () => fetch("/page?failed"));
fetch("/arrived").then(() => { ACTION });"""
# The server answers /started as soon as the first of these arrives.
MANY = """fetch("/started?wait");
for (let i = 0; i < 300; i++) {
  fetch("/upload", {method: "POST", body: "x".repeat(300000)});
}"""
# The page is gone right after it asked for the upload, but another browser would finish it.
LEAVE = """fetch("/upload", {method: "POST", body: BODY});
fetch("/started");"""
CASES = {
    "empty stream": STREAM.replace("c.enqueue(new Uint8Array(1000));", "c.close();").replace("ACTION", ""),
    "stream that closes": STREAM.replace("ACTION", "controller.close();"),
    "stream with an error": STREAM.replace("ACTION", "controller.error(1);"),
    "stream, aborted": STREAM.replace("ACTION", "abort.abort();"),
    "stream, frame removed": STREAM.replace("ACTION", "fetch('/started');"),
    "stream, process killed": STREAM.replace("ACTION", "fetch('/started');"),
    "text, frame removed": LEAVE.replace("BODY", "'x'.repeat(1000)"),
    "blob, frame removed": LEAVE.replace("BODY", "new Blob(['x'.repeat(1000)])"),
    "300 texts, process killed": MANY,
}


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def answer(self, body=""):
        body = body.replace("PORT", str(self.server.server_port)).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        if self.close_connection:
            self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        state = self.server.state
        body = ""
        if self.path == "/":
            body = OUTER
        elif self.path == "/next":
            body = state["next"].pop() if state["next"] else ""
        elif self.path == "/inner":
            body = f"<!doctype html>inner<script>{state['script']}</script>"
        elif self.path == "/arrived":
            state["arrived"].wait(10)
        elif self.path.startswith("/started"):
            if self.path.endswith("?wait"):
                state["upload"].wait(10)
            state["started"].set()
        elif self.path.startswith("/page?"):
            state["page"] = self.path[6:]
        self.answer(body)

    def do_POST(self):
        state = self.server.state
        state["upload"].set()
        size, left = 0, int(self.headers.get("Content-Length", 0))
        complete = False
        try:
            if self.headers.get("Transfer-Encoding") == "chunked":
                while line := self.rfile.readline():
                    length = int(line, 16)
                    part = self.rfile.read(length + 2)
                    if not length:
                        complete = part == b"\r\n"
                        break
                    size += max(len(part) - 2, 0)
                    state["arrived"].set()
            else:
                size = len(self.rfile.read(left))
                complete = size == left
        except OSError:
            pass
        with state["lock"]:
            state["server"][f"{'complete' if complete else 'failed'} after {size} bytes"] += 1
        self.close_connection = True
        if complete:
            self.answer()

    def log_message(self, *_):
        pass


class Server(http.server.ThreadingHTTPServer):
    def handle_error(self, *_):
        """Browsers close their connections at any time."""


def children(pid):
    return {int(child) for child in subprocess.run(
        ["pgrep", "-P", str(pid)], capture_output=True, text=True).stdout.split()}


def cpu_seconds(pid):
    fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    return (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK")


def run(binary, case):
    server = Server(("127.0.0.1", 0), Handler)
    state = server.state = {"script": CASES[case], "next": [], "arrived": threading.Event(),
                            "started": threading.Event(), "upload": threading.Event(),
                            "lock": threading.Lock(), "server": collections.Counter(), "page": "no answer"}
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as directory:
        hosts = Path(directory) / "hosts"
        hosts.write_text("127.0.0.1 outer.localhost\n127.0.0.1 inner.localhost\n")
        env = {key: value for key, value in os.environ.items() if "proxy" not in key.lower()}
        env["HOST_FILE"] = str(hosts)
        log = Path(directory) / "log"
        with log.open("w") as out:
            browser = subprocess.Popen(
                [binary, "--headless", "--multiprocess", f"http://outer.localhost:{server.server_port}/"],
                stdout=out, stderr=out, env=env, start_new_session=True)
        try:
            time.sleep(2)
            outer = children(browser.pid)
            state["next"].append("add")
            if "killed" in case or "removed" in case:
                if not state["started"].wait(20):
                    return "the page didn't start"
                if "300" not in case:
                    time.sleep(0.5)
                if "removed" in case:
                    state["next"].append("remove")
                else:
                    for pid in children(browser.pid) - outer:
                        try:
                            os.kill(pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
            time.sleep(3)
            before = cpu_seconds(browser.pid)
            time.sleep(3)
            busy = (cpu_seconds(browser.pid) - before) / 3
            with state["lock"]:
                server_saw = ", ".join(f"{count} {what}" for what, count in state["server"].items())
            return f"server: {server_saw or 'no request'}; page: {state['page']}; browser: {busy:.0%} of a core, {log.stat().st_size / 1e6:.1f} MB of log"
        finally:
            if browser.poll() is None:
                os.killpg(browser.pid, signal.SIGKILL)
            browser.wait()
            server.shutdown()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path, nargs="+")
    parser.add_argument("--case", choices=CASES, nargs="+", default=list(CASES))
    parser.add_argument("--rounds", type=int, default=1)
    args = parser.parse_args()
    for case in args.case:
        for binary in args.binary:
            for _ in range(args.rounds):
                print(f"{case}, {binary.name}: {run(binary, case)}", flush=True)


if __name__ == "__main__":
    main()
