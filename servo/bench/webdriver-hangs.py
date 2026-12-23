"""Look for WebDriver commands that wait on a window long after its last navigation.

Run from the repository root: webdriver-hangs.py SERVO_CHECKOUT/target/release/STAGE CASE

no-content: a page navigates to a 204 response before its own load event.
close-race: popups close themselves while the client switches to them.
worker-start: a page keeps starting workers while the client opens windows.
"""
import argparse
import http.client
import http.server
import json
import os
from pathlib import Path
import random
import socket
import subprocess
import threading
import time

LIMIT = 10  # Seconds before a command counts as hung. Servo's own limit is 300.
PAGE = b"""<!doctype html><script async src=/slow.js></script>
<script>setTimeout(() => location.href = "/no-content", 200)</script>"""
POPUPS = """const [origin, delay] = arguments;
const popups = [0, 1, 2, 3].map(i => open(origin + "/popup" + i));
setTimeout(() => popups.forEach(popup => popup.close()), delay);"""

WORKERS = """const url = URL.createObjectURL(new Blob(["postMessage(0)"]));
function start() {
  const worker = new Worker(url);
  worker.onmessage = () => { worker.terminate(); start(); };
}
for (let i = 0; i < 4; i++) start();"""


class Pages(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = PAGE if self.path == "/page" else b""
        if self.path == "/slow.js":
            time.sleep(3)
        elif self.path.startswith("/popup"):
            time.sleep(0.05)
        self.send_response(204 if self.path == "/no-content" else 200)
        self.send_header("Content-Type", "text/javascript" if self.path == "/slow.js" else "text/html")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def free_port():
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        return server.getsockname()[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("binary", type=Path)
    parser.add_argument("case", choices=["no-content", "close-race", "worker-start"])
    parser.add_argument("--rounds", type=int, default=250, help="rounds for close-race and worker-start")
    args = parser.parse_args()

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Pages)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = f"http://127.0.0.1:{server.server_port}"
    port = free_port()
    binary = args.binary.resolve()
    env = {key: value for key, value in os.environ.items() if "proxy" not in key.lower()}
    browser = subprocess.Popen(
        [binary, f"--webdriver={port}", "--headless", "--temporary-storage", "about:blank"],
        cwd=binary.parents[2], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def command(method, path, body=None):
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=LIMIT)
        connection.request(method, path, None if body is None else json.dumps(body),
                           {"Content-Type": "application/json"})
        response = connection.getresponse()
        return response.status, json.loads(response.read())["value"]

    try:
        for _ in range(100):
            try:
                command("GET", "/status")
                break
            except OSError:
                time.sleep(0.2)
        session = "/session/" + command("POST", "/session", {"capabilities": {}})[1]["sessionId"]
        step = "load"
        try:
            if args.case == "no-content":
                command("POST", session + "/url", {"url": origin + "/page"})
                step = "get window after load"
                command("GET", session + "/window")
                print("PASS")
                return 0
            command("POST", session + "/url", {"url": origin + "/"})
            main_window = command("GET", session + "/window")[1]
            if args.case == "worker-start":
                command("POST", session + "/execute/sync", {"script": WORKERS, "args": []})
                for index in range(args.rounds):
                    step = f"round {index}: open window"
                    handle = command("POST", session + "/window/new", {"type": "tab"})[1]["handle"]
                    step = f"round {index}: close window"
                    command("POST", session + "/window", {"handle": handle})
                    command("DELETE", session + "/window")
                    step = f"round {index}: return to main window"
                    command("POST", session + "/window", {"handle": main_window})
                print(f"PASS {args.rounds} rounds")
                return 0
            for index in range(args.rounds):
                step = f"round {index}: open popups"
                command("POST", session + "/execute/sync",
                        {"script": POPUPS, "args": [origin, random.randrange(92)]})
                time.sleep(random.random() * 0.08)
                step = f"round {index}: list windows"
                for handle in command("GET", session + "/window/handles")[1]:
                    if handle == main_window:
                        continue
                    step = f"round {index}: switch to popup"
                    if command("POST", session + "/window", {"handle": handle})[0] == 200:
                        step = f"round {index}: close popup"
                        command("DELETE", session + "/window")
                step = f"round {index}: return to main window"
                command("POST", session + "/window", {"handle": main_window})
            print(f"PASS {args.rounds} rounds")
            return 0
        except TimeoutError:
            print(f"HANG {step}, no answer in {LIMIT} s")
            return 1
    finally:
        browser.kill()
        browser.wait()


if __name__ == "__main__":
    raise SystemExit(main())
