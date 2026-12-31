"""Run python3 servo/bench/indexeddb-history.py PATH_TO_SERVO.

Each case has its own temporary storage. A live connection must get versionchange,
and a cached page must survive Back unless another page needs to upgrade its database.
"""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
from threading import Thread
from time import monotonic, sleep

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from replay_servo import process_flags  # noqa: E402
from servo_browser import Browser, WebDriverError  # noqa: E402

PAGE = Path(__file__).with_suffix(".html").read_bytes()
BACK = "notes:load away:load notes:cached saved "
READ = "read:draft done"
CASES = {
    "blocked": BACK + "open2 version:2 blocked upgrade:1 " + READ,
    "cooperate": BACK + "open2 version:2 upgrade:1 " + READ,
    "closed": BACK + "editor:load open2 upgrade:1 " + READ,
    "retained": "notes:load saved away:load notes:cached " + READ,
    "direct": "notes:load saved editor:load open2 upgrade:1 " + READ,
    "history": BACK + "editor:load open2 upgrade:1 " + READ,
}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.split("?")[0] != "/":
            self.send_response(204)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(PAGE)))
        self.end_headers()
        self.wfile.write(PAGE)

    def log_message(self, *args):
        pass


def run(binary, port, multi, case, timeout):
    with Browser(binary, args=process_flags(binary, multi)) as browser:
        browser.call("POST", "/url", {"url": f"http://127.0.0.1:{port}/?case={case}"})
        deadline = monotonic() + timeout
        trace = ""
        while monotonic() < deadline:
            sleep(0.1)
            try:
                trace = browser.run("return sessionStorage.trace || ''", timeout=3).strip()
            except WebDriverError:
                # The document may change between sending and executing the script.
                continue
            if trace.endswith(("done", "lost")):
                break
        return trace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--timeout", type=float, default=10)
    parser.add_argument("--repeat", type=int, default=1)
    args = parser.parse_args()
    failed = False
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            for multi in (False, True):
                mode = "process-per-site" if multi else "single-process"
                for _ in range(args.repeat):
                    for case, expected in CASES.items():
                        actual = run(args.binary.resolve(), server.server_port, multi, case, args.timeout)
                        status = "PASS" if actual == expected else "FAIL"
                        print(mode, case, status, actual, flush=True)
                        failed |= actual != expected
        finally:
            server.shutdown()
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
