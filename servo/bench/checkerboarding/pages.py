"""Serve pages that fill in while they scroll, for checkerboarding.rs in Servo's tests.

Each page has a magenta background that its green contents cover, so magenta means blank.
Add ?busy for 50 ms of script in every frame. Images take 100 ms to arrive.
"""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import time
from urllib.parse import urlsplit

IMAGE = b'<svg xmlns="http://www.w3.org/2000/svg" width="500" height="100"><path d="M0 0h500v100H0" fill="green"/></svg>'
STYLE = """html { background: rgb(255, 0, 255) } body { margin: 0 }
img, iframe, section { display: block; width: 500px; height: 100px; border: 0 }"""
BUSY = """(function frame() {
  const end = performance.now() + 50;
  while (performance.now() < end);
  document.body.dataset.frame = end;
  requestAnimationFrame(frame);
})();"""
OBSERVE = """const observer = new IntersectionObserver(entries => {
  for (const entry of entries)
    if (entry.isIntersecting) entry.target.style.background = "green";
}, { rootMargin: "200px" });
for (const section of document.querySelectorAll("section")) observer.observe(section);"""
PAGES = {
    "/eager": "".join(f'<img src="/image{i}">' for i in range(120)),
    "/lazy": "".join(f'<img loading="lazy" src="/image{i}">' for i in range(120)),
    "/embeds": "".join(f'<iframe scrolling="no" src="/frame{i}"></iframe>' for i in range(30))
               + '<section style="background: green; height: 9000px"></section>',
    "/observer": "<section></section>" * 120 + f"<script>{OBSERVE}</script>",
}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        kind = "text/html"
        if url.path.startswith("/image"):
            time.sleep(0.1)
            kind, body = "image/svg+xml", IMAGE
        elif url.path.startswith("/frame"):
            body = b'<!DOCTYPE html><body style="background: green">'
        elif url.path in PAGES:
            busy = f"<script>{BUSY}</script>" if url.query == "busy" else ""
            body = f"<!DOCTYPE html><style>{STYLE}</style><body>{PAGES[url.path]}{busy}".encode()
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0)
    server = ThreadingHTTPServer(("127.0.0.1", parser.parse_args().port), Handler)
    print(f"http://127.0.0.1:{server.server_port}", *PAGES, flush=True)
    server.serve_forever()
