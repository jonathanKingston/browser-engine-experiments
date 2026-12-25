"""Serve pages that show what five compat preferences change, where WPT has no steady page for it.

Each page logs one line that starts with RESULT. Load it with the preference on, then off:

    python3 servo/bench/compat-switches.py --font wpt/fonts/Ahem.ttf
    servo --headless http://127.0.0.1:8765/cue.html --pref=compat_empty_cue_text_node_enabled=false

| Page | Preference | On | Off |
|---|---|---|---|
| cue.html | compat_empty_cue_text_node_enabled | children=1 | children=0 |
| area.html | compat_area_focus_links_only_enabled | plain->BODY | plain->plain |
| sheets.html | compat_preferred_sheet_document_order_enabled | A:enabled B:disabled | A:disabled B:enabled |
| frame.html | compat_traversed_frame_load_event_enabled | loads=1 | loads=0 |
| font.html | compat_web_font_load_event_enabled | about 1500 ms | about 0 ms |
"""
import argparse
import http.server
from pathlib import Path
import socketserver
import time
import urllib.parse

# A red square of 40 pixels.
IMAGE = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACgAAAAoCAIAAAADnC86AAAALUlEQVR4nO3NMQkAAAwD"
         "sPo3vckolED+5JKKzioWi8VisVgsFovFYrFYLB6NH6r1OhvW1o1iAAAAAElFTkSuQmCC")

PAGES = {
    "/cue.html": """<!doctype html><script>
console.log("RESULT cue children=" + new VTTCue(0, 1, "").getCueAsHTML().childNodes.length);
</script>""",
    "/area.html": f"""<!doctype html>
<img src="{IMAGE}" usemap="#m" width="40" height="40">
<map name="m"><area id="plain" shape="rect" coords="0,0,20,40">
<area id="link" href="#x" shape="rect" coords="20,0,40,40"></map>
<script>
onload = () => {{
  const focused = id => {{
    document.activeElement.blur();
    document.getElementById(id).focus();
    return document.activeElement.id || document.activeElement.tagName;
  }};
  console.log("RESULT area link->" + focused("link") + " plain->" + focused("plain"));
}};
</script>""",
    # The first sheet in the document arrives last.
    "/sheets.html": """<!doctype html>
<link rel="stylesheet" title="A" href="a.css?ms=700">
<link rel="stylesheet" title="B" href="b.css">
<script>
onload = () => console.log("RESULT sheets " + [...document.styleSheets].map(
  sheet => sheet.title + (sheet.disabled ? ":disabled" : ":enabled")).join(" "));
</script>""",
    "/a.css": "p { color: green }",
    "/b.css": "p { background-color: green }",
    # A frame's document is only kept for a traversal if a frame inside it has history, so middle.html
    # navigates its own frame first.
    "/frame.html": """<!doctype html>
<iframe id="f" src="middle.html"></iframe>
<script>
let loads = 0, step = 0;
const frame = document.getElementById("f");
onmessage = () => {
  if (step == 0) { step = 1; frame.contentWindow.location = "other.html"; }
};
frame.onload = () => {
  loads++;
  if (step != 1) return;
  step = 2;
  const before = loads;
  history.back();
  setTimeout(() => console.log("RESULT frame loads=" + (loads - before) +
                               " showing " + frame.contentWindow.location.pathname), 2500);
};
</script>""",
    "/middle.html": """<!doctype html><iframe id="i" src="one.html"></iframe>
<script>
let loads = 0;
const inner = document.getElementById("i");
inner.onload = () => {
  if (++loads == 1) inner.contentWindow.location = "two.html";
  else if (loads == 2) parent.postMessage("ready", "*");
};
</script>""",
    "/other.html": "<!doctype html><p>other",
    "/one.html": "<!doctype html><p>one",
    "/two.html": "<!doctype html><p>two",
    "/font.html": """<!doctype html>
<style>@font-face { font-family: slow; src: url("font.ttf?ms=1500"); } p { font-family: slow; }</style>
<p>text</p>
<script>
const start = Date.now();
onload = () => console.log("RESULT font load after about " +
                           Math.round((Date.now() - start) / 500) * 500 + " ms");
</script>""",
}


class Handler(http.server.BaseHTTPRequestHandler):
    font = None

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        delay = urllib.parse.parse_qs(url.query).get("ms")
        if delay:
            time.sleep(int(delay[0]) / 1000)
        if url.path == "/font.ttf" and self.font:
            body, kind = self.font.read_bytes(), "font/ttf"
        elif url.path in PAGES:
            body = PAGES[url.path].encode()
            kind = "text/css" if url.path.endswith(".css") else "text/html"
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


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--font", type=Path, help="any font file, which font.html needs")
    args = parser.parse_args()
    Handler.font = args.font
    Server(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
