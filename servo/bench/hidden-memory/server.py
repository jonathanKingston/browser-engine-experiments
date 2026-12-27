"""Serve the test page, a 2.6 MB text and a 2.6 MB picture. Log the visibility that the page reports."""
import os
import struct
import sys
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
TEXT = os.urandom(1_300_000).hex().encode()


def picture(size=806):
    """A PNG that takes 2.6 MB when it is decoded."""
    rows = b"".join(b"\0" + os.urandom(8) * (size // 2) for _ in range(size))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


PICTURE = picture()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def do_GET(self):
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if url.path == "/page":
            with open(os.path.join(HERE, "page.html"), "rb") as file:
                body, kind = file.read(), "text/html"
        elif url.path == "/blob":
            body, kind = TEXT, "text/plain"
            with open(sys.argv[2], "a") as log:
                log.write(query.get("v", [""])[0] + "\n")
        elif url.path == "/png":
            body, kind = PICTURE, "image/png"
        else:
            body, kind = b"", "text/plain"
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", query.get("cc", ["no-store"])[0])
        self.end_headers()
        self.wfile.write(body)


ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
