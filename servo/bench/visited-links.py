"""Check which links `:visited` styles, and that script cannot tell.

A visit counts for the top-level site and the frame origin that it was made from. WPT cannot check
this, because a page may not read how its own links are painted. This drives a build through
WebDriver on several sites and reads the colour of each link from a screenshot: red for an
unvisited link and green for a visited one. Run it from the repository root, in one process and
with several:

    python3 servo/bench/visited-links.py --binary BUILD
    python3 servo/bench/visited-links.py --binary BUILD --multiprocess

Requires Pillow, available in the WPT environment.
"""
import argparse
import base64
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import urlsplit

from PIL import Image

# Each subdomain of localhost is a site of its own.
SITES = ("one", "two", "three")
SIZE = 20
COLOURS = {(255, 0, 0): "unvisited", (0, 255, 0): "visited", (255, 255, 255): "nothing"}
# The links of a page are squares in a row, at the top of it. Its frame starts below them.
PAGE = """<!doctype html><meta charset=utf-8><title>links</title>
<style>
body { margin: 0 } iframe { border: 0; display: block; height: 40px; width: 300px }
#links { height: 20px; display: flex }
#links a { display: block; width: 20px; height: 20px }
a:link { background: rgb(255, 0, 0) } a:visited { background: rgb(0, 255, 0) }
</style>
<div id=links></div>
<script>
const row = document.getElementById("links");
function show(...urls) {
  row.replaceChildren(...urls.map(url => Object.assign(document.createElement("a"), {href: url})));
}
function frame(url, sandbox) {
  const frame = document.createElement("iframe");
  if (sandbox) frame.sandbox = sandbox;
  return new Promise(resolve => {
    frame.onload = () => resolve(true);
    frame.src = url;
    document.body.append(frame);
  });
}
onmessage = ({data}) => { if (data.show) show(...data.show); else location.href = data.go; };
</script>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path, _, query = self.path.partition("?")
        if path == "/redirect":
            self.send_response(302)
            self.send_header("Location", query)
            self.send_header("Content-Length", "0")
            return self.end_headers()
        body = PAGE.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class Browser:
    def __init__(self, binary, flags):
        self.port = free_port()
        self.profile = tempfile.TemporaryDirectory()
        hosts = Path(self.profile.name) / "hosts"
        hosts.write_text("".join(f"127.0.0.1 {site}.localhost\n" for site in SITES))
        env = {key: value for key, value in os.environ.items() if "proxy" not in key.lower()}
        env["HOST_FILE"] = str(hosts)
        self.process = subprocess.Popen(
            [binary, "--headless", "--enable-experimental-web-platform-features", f"--webdriver={self.port}", "--window-size", "400x300",
             "--temporary-storage", "--config-dir", self.profile.name, *flags, "about:blank"],
            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        for _ in range(200):
            try:
                self.session = self.send("POST", "/session", {"capabilities": {}})["sessionId"]
                return
            except OSError:
                time.sleep(0.1)
        raise TimeoutError("The build did not start its WebDriver server")

    def send(self, method, path, body=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        connection.request(method, path, None if body is None else json.dumps(body),
                           {"Content-Type": "application/json"})
        response = connection.getresponse()
        value = json.loads(response.read())["value"]
        connection.close()
        if response.status != 200:
            raise RuntimeError(f"{path}: {value}")
        return value

    def command(self, method, path, body=None):
        return self.send(method, f"/session/{self.session}{path}", body)

    def go(self, url):
        self.command("POST", "/url", {"url": url})

    def run(self, script, *args):
        return self.command("POST", "/execute/sync", {"script": script, "args": list(args)})

    def wait(self, script, *args):
        """Run an asynchronous function."""
        return self.command("POST", "/execute/async", {
            "script": f"(async (...args) => {{ {script} }})(...arguments)"
                      ".then(arguments[arguments.length - 1])", "args": list(args)})

    def follow(self, url):
        """Click a link, and wait for the page at its other end."""
        self.run("show(arguments[0]); row.firstChild.click()", url)
        for _ in range(200):
            if self.command("GET", "/url") != self.last_page:
                break
            time.sleep(0.02)
        self.run("return document.readyState")

    def page(self, url):
        self.go(url)
        self.last_page = self.command("GET", "/url")

    def links(self, count, top=0):
        """The state of each link in the row, once it is the same for a while."""
        previous = None
        for _ in range(50):
            time.sleep(0.05)
            png = base64.b64decode(self.command("GET", "/screenshot"))
            image = Image.open(BytesIO(png)).convert("RGB")
            now = [COLOURS.get(image.getpixel((SIZE * i + SIZE // 2, top + SIZE // 2)), "other")
                   for i in range(count)]
            if now == previous:
                return now
            previous = now
        return previous

    def close(self):
        os.killpg(self.process.pid, signal.SIGKILL)  # Its content processes too.
        self.process.wait()
        self.profile.cleanup()


def checks(browser, port, other_port):
    """Yield a name, the states found and the states expected."""
    one, two, three = (f"http://{name}.localhost:{port}" for name in SITES)
    seen, new = "visited", "unvisited"

    browser.page(f"{one}/start")
    browser.run("show(...arguments)", f"{one}/start", "", f"{one}/start#hash", f"{two}/a")
    yield "a page's own address", browser.links(4), [seen, seen, new, new]

    browser.page(f"{one}/start")
    browser.follow(f"{two}/a")
    browser.run("show(...arguments)", f"{two}/a", f"{one}/start")
    yield "the page a link led to", browser.links(2), [seen, new]
    browser.page(f"{one}/other")
    browser.run("show(...arguments)", f"{two}/a", f"{two}/b")
    yield "another page of the site with the link", browser.links(2), [seen, new]
    browser.page(f"{three}/other")
    browser.run("show(...arguments)", f"{two}/a", f"{one}/start")
    yield "another site", browser.links(2), [new, new]
    browser.page(f"http://one.localhost:{other_port}/other")
    browser.run("show(...arguments)", f"{two}/a")
    yield "another origin of the same site", browser.links(1), [new]

    browser.page(f"{one}/start")
    browser.run("""
      show(...arguments);
      for (const link of row.children) link.target = "_blank";
      row.children[0].rel = "opener";
      for (const link of row.children) link.click();""", f"{two}/opener", f"{two}/noopener")
    time.sleep(0.5)
    yield "links that open other tabs", browser.links(2), [seen, seen]

    browser.page(f"{one}/start")
    browser.run("show(...arguments)", f"{two}/framed")
    before = browser.links(1)
    browser.wait("return frame(args[0])", f"{two}/framed")
    yield "a link after its address loads in a frame", before + browser.links(1), [new, seen]
    browser.run("frames[0].postMessage({show: arguments[0]}, '*')", [f"{two}/framed", f"{two}/a"])
    yield "links in that frame", browser.links(2, top=SIZE), [new, new]
    browser.run("frames[0].postMessage({go: arguments[0]}, '*')", f"{two}/deep")
    time.sleep(0.5)
    browser.run("frames[0].postMessage({show: arguments[0]}, '*')", [f"{two}/deep", f"{two}/framed"])
    browser.run("show(...arguments)", f"{two}/deep")
    yield "a page the frame went to", browser.links(1) + browser.links(2, top=SIZE), [new, seen, new]
    browser.page(f"{two}/top")
    browser.run("show(...arguments)", f"{two}/deep")
    yield "the same origin at the top level", browser.links(1), [new]
    browser.page(f"{three}/top")
    browser.wait("return frame(args[0])", f"{two}/again")
    browser.run("frames[0].postMessage({show: arguments[0]}, '*')", [f"{two}/deep"])
    yield "the same origin in a frame of another site", browser.links(1, top=SIZE), [new]

    browser.page(f"{one}/start")
    browser.wait("return frame(args[0], 'allow-scripts')", f"{one}/sandboxed")
    browser.run("frames[0].postMessage({show: arguments[0]}, '*')", [f"{two}/a", f"{one}/start"])
    yield "a frame with an opaque origin", browser.links(2, top=SIZE), [new, new]

    browser.page(f"{one}/start")
    browser.follow(f"{one}/redirect?{two}/target")
    browser.page(f"{one}/start")
    browser.run("show(...arguments)", f"{one}/redirect?{two}/target", f"{two}/target")
    yield "a redirect", browser.links(2), [seen, new]

    browser.page(f"{one}/start")
    browser.run("history.pushState(0, '', '/pushed'); location.hash = 'part';"
                "show(...arguments)", f"{one}/pushed", f"{one}/pushed#part", f"{one}/pushed#no")
    yield "addresses within a document", browser.links(3), [seen, seen, new]
    browser.page(f"{one}/other")
    browser.run("show(...arguments)", f"{one}/pushed", f"{one}/pushed#part")
    yield "the same addresses later", browser.links(2), [seen, seen]

    browser.page(f"{one}/dir/other")
    browser.run("""
      const [one, two] = arguments;
      show(two + "/a", two + "/b", "start", two + "/b", two + "/a", two + "/a");
      document.body.offsetWidth;
      const links = row.children;
      links[0].href = two + "/b";
      links[1].href = two + "/a";
      document.head.append(Object.assign(document.createElement("base"), {href: one}));
      links[3].removeAttribute("href"); links[3].setAttribute("href", two + "/a");
      links[4].removeAttribute("href");
      links[5].remove();
      row.insertAdjacentHTML("beforeend", `<a href="${two}/a"></a>`);
      const host = document.createElement("div");
      host.attachShadow({mode: "open"}).innerHTML =
        document.querySelector("style").outerHTML + `<div id=links><a href="${two}/a"></a></div>`;
      row.append(host);""", one, two)
    yield "changed links", browser.links(7), [new, seen, seen, seen, "nothing", seen, seen]

    browser.run("""
      show(arguments[0], arguments[0], arguments[0]);
      document.querySelector("style").append(`
        #links a > b { display: block; height: 20px }
        #links a:nth-child(1) { background: none; color: red }
        #links a:nth-child(1):visited { color: lime }
        #links a:nth-child(1) > b { background: currentcolor }
        #links a:nth-child(2) { background: none }
        #links a:nth-child(2):visited { background: lime }
        #links a:nth-child(3):visited { margin-top: 20px }`);
      for (const link of row.children) link.append(document.createElement("b"));""", f"{two}/a")
    yield "only colours change, and not their alpha", browser.links(3), [seen, "nothing", seen]

    browser.page(f"{one}/other")
    found = browser.run("""
      show(...arguments);
      const [link] = row.children;
      const all = [...row.children].map(link => [
        getComputedStyle(link).backgroundColor, link.matches(":visited"), link.matches(":link"),
        link.matches(":any-link"), link.matches(":not(:visited)")]);
      return [JSON.stringify(all[0]) === JSON.stringify(all[1]), ...all[0],
              document.querySelectorAll(":visited").length, document.querySelectorAll(":link").length,
              row.matches(":has(:visited)")];""", f"{two}/a", f"{two}/b")
    yield "what script sees", found, [True, "rgb(255, 0, 0)", False, True, True, True, 0, 2, False]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--binary", required=True)
    parser.add_argument("--multiprocess", action="store_true")
    args = parser.parse_args()
    servers = [ThreadingHTTPServer(("127.0.0.1", 0), Handler) for _ in range(2)]
    for server in servers:
        threading.Thread(target=server.serve_forever, daemon=True).start()
    browser = Browser(args.binary, ["--multiprocess"] if args.multiprocess else [])
    failures = 0
    try:
        for name, found, expected in checks(browser, *(s.server_address[1] for s in servers)):
            failures += found != expected
            print(f"{'ok  ' if found == expected else 'FAIL'} {name}"
                  + ("" if found == expected else f"\n     found {found}\n     expected {expected}"),
                  flush=True)
    finally:
        browser.close()
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
