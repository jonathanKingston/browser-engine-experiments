"""Show how long a screenshot waits for an image that a page asks for after `load`.

    python3 servo/bench/screenshot-image-wait.py path/to/servo [--pref NAME=VALUE]

The page gives a 100 pixel square a background image once it has loaded. The server sends the
image in a chosen way: after a wait, in parts with a gap between them, or never. For each case
the script takes a screenshot with Servo and prints how long that took and whether the image is in
it.

| Image | `screenshotimages` | `screenshotimagestall` |
|---|---|---|
| at once | 0.2 s, shown | 0.2 s, shown |
| after 1.5 s | 1.6 s, shown | 1.6 s, shown |
| after 5 s | 3.1 s, missing | 3.1 s, missing |
| never | 3.1 s, missing | 3.1 s, missing |
| after 0.5 s, 10 parts 0.5 s apart | 3.1 s, missing | 5.1 s, shown |
| after 2.5 s, 4 parts 2.5 s apart | 3.1 s, missing | 10.1 s, shown |
| after 0.5 s, 3 parts 4 s apart | 3.1 s, missing | 3.6 s, missing |
"""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import struct
import subprocess
import tempfile
import threading
import time
from urllib.parse import parse_qs, urlsplit
import zlib

CASES = (
    ("at once", ""),
    ("after 1.5 s", "first=1500"),
    ("after 5 s", "first=5000"),
    ("never", "never"),
    ("after 0.5 s, 10 parts 0.5 s apart", "first=500&parts=10&gap=500"),
    ("after 2.5 s, 4 parts 2.5 s apart", "first=2500&parts=4&gap=2500"),
    ("after 0.5 s, 3 parts 4 s apart", "first=500&parts=3&gap=4000"),
)
GREEN = (0, 128, 0)
PAGE = """<!DOCTYPE html>
<html class="reftest-wait">
<style>body { margin: 0; background: white } div { width: 100px; height: 100px }</style>
<div id="square"></div>
<script>
onload = () => {
  document.getElementById("square").style.backgroundImage = "url(/image.png?%s)";
  requestAnimationFrame(() => document.documentElement.classList.remove("reftest-wait"));
};
</script>
"""


def chunk(kind, data):
    body = kind + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))


def png(width, height, colour):
    """An image of one colour. It is not compressed, so that it is large enough to send in parts."""
    rows = (b"\0" + bytes(colour) * width) * height
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows, 0)) +
            chunk(b"IEND", b""))


def pixel(data, x, y):
    """The colour of one pixel of a PNG with eight bits for each channel."""
    position, packed = 8, b""
    while position < len(data):
        length, kind = struct.unpack(">I4s", data[position:position + 8])
        body = data[position + 8:position + 8 + length]
        position += 12 + length
        if kind == b"IHDR":
            width, _, _, colour_type = struct.unpack(">IIBB", body[:10])
        elif kind == b"IDAT":
            packed += body
    size = {2: 3, 6: 4}[colour_type]
    stride = width * size + 1
    raw = zlib.decompress(packed)
    previous = bytearray(width * size)
    for row in range(y + 1):
        kind = raw[row * stride]
        line = bytearray(raw[row * stride + 1:(row + 1) * stride])
        for i in range(len(line)):
            left = line[i - size] if i >= size else 0
            up = previous[i]
            corner = previous[i - size] if i >= size else 0
            if kind == 1:
                line[i] = (line[i] + left) & 255
            elif kind == 2:
                line[i] = (line[i] + up) & 255
            elif kind == 3:
                line[i] = (line[i] + (left + up) // 2) & 255
            elif kind == 4:
                estimate = left + up - corner
                nearest = min((left, up, corner), key=lambda value: abs(estimate - value))
                line[i] = (line[i] + nearest) & 255
        previous = line
    return tuple(previous[x * size:x * size + 3])


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    image = png(100, 100, GREEN)

    def log_message(self, *args):
        pass

    def do_GET(self):
        url = urlsplit(self.path)
        query = parse_qs(url.query, keep_blank_values=True)
        if url.path == "/page.html":
            return self.answer("text/html", (PAGE % url.query).encode())
        if "never" in query:
            return time.sleep(3600)
        time.sleep(int(query.get("first", ["0"])[0]) / 1000)
        self.answer("image/png", self.image, int(query.get("parts", ["1"])[0]),
                    int(query.get("gap", ["0"])[0]) / 1000)

    def answer(self, kind, body, parts=1, gap=0):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        size = -(-len(body) // parts)
        try:
            for start in range(0, len(body), size):
                if start:
                    time.sleep(gap)
                self.wfile.write(body[start:start + size])
                self.wfile.flush()
        except ConnectionError:
            # Servo has taken the screenshot and gone.
            self.close_connection = True


class Server(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("servo", type=Path)
    parser.add_argument("--pref", action="append", default=[], metavar="NAME=VALUE")
    args = parser.parse_args()
    server = Server(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    prefs = ["network_http_proxy_uri=", "network_https_proxy_uri=", *args.pref]
    with tempfile.TemporaryDirectory() as directory:
        for index, (label, query) in enumerate(CASES):
            output = Path(directory) / f"{index}.png"
            url = f"http://127.0.0.1:{server.server_port}/page.html?{query}"
            command = [args.servo, "--headless", *(f"--pref={pref}" for pref in prefs), "-x", "-o", output, url]
            start = time.monotonic()
            try:
                subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30, check=False)
            except subprocess.TimeoutExpired:
                # Without a limit, Servo waits for an image that never comes.
                pass
            seconds = time.monotonic() - start
            if not output.exists():
                result = "no screenshot"
            else:
                result = "shown" if pixel(output.read_bytes(), 50, 50) == GREEN else "missing"
            print(f"| {label} | {seconds:.1f} s, {result} |", flush=True)


if __name__ == "__main__":
    main()
