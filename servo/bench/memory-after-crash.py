"""End the processes of some pages, then ask the browser how much memory it uses."""
import argparse
import http.server
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import tempfile
import threading
import time
import urllib.request

REPORT = """const done = arguments[arguments.length - 1];
navigator.servo.reportMemory().then(text => done(JSON.parse(text).length), error => done(String(error)));"""


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = b"<!doctype html>page"
        if self.path == "/outer":
            body = f"<!doctype html><iframe src='http://inner.localhost:{self.server.server_port}/'></iframe>".encode()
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


def run(binary, kills):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    outer = f"http://outer.localhost:{server.server_port}/outer"

    def ask(path, body=None):
        request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", json.dumps(body or {}).encode(),
                                         {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=30) as answer:
            return json.load(answer)["value"]

    with tempfile.TemporaryDirectory() as directory:
        hosts = Path(directory) / "hosts"
        hosts.write_text("127.0.0.1 outer.localhost\n127.0.0.1 inner.localhost\n")
        env = {key: value for key, value in os.environ.items() if "proxy" not in key.lower()}
        browser = subprocess.Popen(
            [binary, "--headless", "--multiprocess", f"--webdriver={port}", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
            env={**env, "HOST_FILE": str(hosts), "XDG_CONFIG_HOME": directory})
        try:
            for _ in range(100):
                try:
                    session = "/session/" + ask("/session", {"capabilities": {}})["sessionId"]
                    break
                except OSError:
                    time.sleep(0.1)
            ask(session + "/timeouts", {"script": 10000})
            for _ in range(kills):
                before = children(browser.pid)
                ask(session + "/url", {"url": outer})
                time.sleep(1)
                for pid in children(browser.pid) - before:
                    os.kill(pid, signal.SIGKILL)
                time.sleep(0.5)
            ask(session + "/url", {"url": "about:memory"})
            answers = []
            for _ in range(2):
                try:
                    answers.append(f"{ask(session + '/execute/async', {'script': REPORT, 'args': []})}"
                                   f" of {1 + len(children(browser.pid))} processes")
                except OSError as error:
                    answers.append(f"no answer ({json.load(error)['value']['error'] if hasattr(error, 'read') else error})")
            return ", then ".join(answers)
        finally:
            if browser.poll() is None:
                os.killpg(browser.pid, signal.SIGKILL)
            browser.wait()
            server.shutdown()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path, nargs="+")
    parser.add_argument("--kills", type=int, default=3)
    args = parser.parse_args()
    for binary in args.binary:
        for kills in (0, args.kills):
            print(f"{binary.name}, {kills} pages ended: {run(binary, kills)}", flush=True)


if __name__ == "__main__":
    main()
