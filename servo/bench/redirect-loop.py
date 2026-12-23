"""Navigate to redirect loops and chains on a local server, the way servo_sites.py loads a site.

Run from the repository root: redirect-loop.py SERVO_CHECKOUT/target/release/STAGE [CASE...]

self: an address that redirects to itself.
pair: two addresses that redirect to each other.
hosts: the same, between two origins.
chain19, chain20, chain21: that many redirects, then a page.
plain: a page.

Each line gives how the load ended and how many requests each path received. A loop should end
as `error` with "Too many redirects", after the 20 redirects that Fetch allows.
"""
import argparse
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import threading
import time
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from servo_sites import visit  # noqa: E402

CASES = {"self": "/self", "pair": "/a", "hosts": "/hosts", "chain19": "/chain?left=19",
         "chain20": "/chain?left=20", "chain21": "/chain?left=21", "plain": "/chain?left=0"}
PAGE = b"<!doctype html><title>Arrived</title><p>The chain ended here."
REQUESTS = Counter()
LOCK = threading.Lock()


class Pages(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def answer(self):
        url = urlsplit(self.path)
        query = parse_qs(url.query)
        if url.path == "/favicon.ico":
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        with LOCK:
            REQUESTS[url.path] += 1
        location = None
        if url.path == "/self":
            location = self.path
        elif url.path in ("/a", "/b"):
            location = "/b" if url.path == "/a" else "/a"
        elif url.path == "/hosts":
            other = "localhost" if self.headers.get("Host", "").startswith("127.") else "127.0.0.1"
            location = f"http://{other}:{self.server.server_address[1]}/hosts"
        elif url.path == "/chain" and (left := int(query.get("left", ["0"])[0])) > 0:
            location = f"/chain?left={left - 1}"
        if location is None:
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(PAGE)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(PAGE)
            return
        # ?status=307 picks another redirect status.
        self.send_response(int(query.get("status", ["302"])[0]))
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()

    do_GET = do_HEAD = do_POST = answer

    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("binary", type=Path)
    parser.add_argument("cases", nargs="*", choices=CASES, metavar="CASE")
    parser.add_argument("--browser", choices=["servo", "chrome", "firefox"], default="servo",
                        help="what the binary is, to compare with another browser")
    parser.add_argument("--limit", type=int, default=30,
                        help="seconds before a load counts as a timeout, as in servo_sites.py")
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", 0), Pages)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    slow = False
    for case in args.cases or CASES:
        REQUESTS.clear()
        start = time.monotonic()
        found = visit(args.browser, args.binary.resolve(),
                      f"http://127.0.0.1:{server.server_address[1]}{CASES[case]}", args.limit)
        slow |= found["status"] == "timeout"
        print(json.dumps({"case": case, "seconds": round(time.monotonic() - start, 1),
                          "requests": dict(REQUESTS), **found}), flush=True)
    sys.exit(slow)


if __name__ == "__main__":
    main()
