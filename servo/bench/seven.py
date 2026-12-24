"""Serve seven.html and the six documents its `?http` variant requests, each with its own type.

Run from the repository root: seven.py [--port PORT]
Then open the address it prints. The page logs `ACID3_69 PASS` or `FAIL` with the load order.

The documents are the ones the page keeps for its Blob variant, so the two variants load the same
bytes. A file server cannot stand in: `xhtml.1` to `xhtml.3` have no extension that means XML.
"""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

PAGE = Path(__file__).resolve().with_suffix(".html")


def resources(page=PAGE):
    """Return the type and bytes of each document. The page makes one byte from each character."""
    table = re.search(r'<script type="application/json" id="resources">(.*?)</script>', page.read_text(), re.S)[1]
    return {name: (kind, text.encode("latin-1")) for name, (kind, text) in json.loads(table).items()}


class Pages(BaseHTTPRequestHandler):
    def do_GET(self):
        name = urlsplit(self.path).path.lstrip("/")
        found = resources().get(name)
        if name == PAGE.name:
            found = ("text/html; charset=utf-8", PAGE.read_bytes())
        self.send_response(200 if found else 404)
        kind, body = found or ("text/plain", b"")
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=0, help="default: any free port")
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Pages)
    print(f"http://127.0.0.1:{server.server_address[1]}/{PAGE.name}?http", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
