"""Exercise ordinary service worker tasks after closing the registering tab."""

import argparse
from collections import Counter
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import runpy
import threading

from check_wake import Once
from check_worker import ECHO, HERE, START, STOP, require


SCRIPT = b"""
let count = 0;
self.addEventListener("message", event => {
  const port = event.ports[0];
  const request = event.data.nonce;
  event.waitUntil((async () => {
    const response = await fetch("/client", {cache: "no-store"});
    const ok = response.ok && (await response.text()).includes("Outside worker scope");
    await new Promise(resolve => setTimeout(resolve, 10));
    await new Promise(resolve => queueMicrotask(resolve));
    port.postMessage([request, ++count, ok]);
    port.close();
  })());
});
"""


def routes(browser):
    log = (browser.profile / "log").read_text(errors="replace")
    return re.findall(r"SW_TASK (\w+) has_pipeline=(true|false)", log)


def probe(browser, server, baseline, mode):
    creator = browser.tab(path="/client")
    require(browser.js(creator, START) == "activated", "activation")
    other = browser.tab(path="/client")
    require(browser.js(other, ECHO, "before") == ["before", 1, True], "initial message")
    browser.close_tab(creator)
    require(creator not in browser.run("GET", "/window/handles"), "creator still open")
    offset = len(routes(browser))
    for index in (2, 3):
        nonce = f"after-{index}"
        require(browser.js(other, ECHO, nonce) == [nonce, index, True], "worker continuity")
    events = routes(browser)[offset:]
    sources = Counter(source for source, _ in events)
    require(browser.js(other, STOP), "worker did not become redundant")
    require(server.requests == 1, "script refetched")
    require(bool(browser.content_processes()) == (mode == "multi"), "process mode")
    if not baseline:
        require(all(flag == "false" for _, flag in events), f"page route {events}")
        require(sources["Networking"] >= 2 and sources["Timer"] >= 2,
                f"missing task observations {events}")
    return dict(messages=3, script_requests=server.requests, redundant=True,
                after_close=sources, baseline=baseline, mode=mode)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--baseline", action="store_true", help="Behavior only on unpatched build")
    parser.add_argument("--mode", choices=("single", "multi"), required=True)
    args = parser.parse_args()
    for name in list(os.environ):
        if name.startswith("SERVO_TEST_"):
            del os.environ[name]
    browser_class = runpy.run_path(str(HERE.parent / "webdriver-tabs.py"))["Browser"]
    with ThreadingHTTPServer(("127.0.0.1", 0), Once) as server:
        server.enabled = threading.Event()
        server.enabled.set()
        server.refused = threading.Event()
        server.requests = 0
        server.script = SCRIPT
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            browser = browser_class(str(args.binary.resolve()), args.mode, server.server_port)
            try:
                result = probe(browser, server, args.baseline, args.mode)
            finally:
                panics = browser.close()
            require(not panics, "browser panic")
        finally:
            server.shutdown()
    print(json.dumps(result))


if __name__ == "__main__":
    main()
