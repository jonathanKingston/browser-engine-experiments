"""Run python3 servo/bench/indexeddb-lifecycle.py PATH_TO_SERVO from this checkout.

A delayed close can run while the navigation response is pending. Check what
happens if the same response commits after blocked but before the close.
"""
import argparse
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
from time import monotonic, sleep

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from replay_servo import process_flags  # noqa: E402
from servo_browser import Browser, WebDriverError  # noqa: E402

PAGE = Path(__file__).with_suffix(".html").read_bytes()
WORKER = b"""
let owner, version;
const request = indexedDB.open("notes", 1);
request.onupgradeneeded = () => request.result.createObjectStore("data").put("draft", 1);
request.onsuccess = () => {
  owner = request.result;
  owner.onversionchange = event => version = event.newVersion;
  postMessage("ready");
};
onmessage = () => {
  postMessage("worker-version:" + version);
  owner.close();
};
"""
RESULT = "upgrade:1 draft done"
CASES = {
    "mixed": ("loaded ready two cached:true loaded ready visible:version:2 live:1:saved close / "
              "loaded blocked upgrade:1 v2:saved draft done"),
    "worker": "loaded ready blocked worker-version:2 " + RESULT,
    "restore": "loaded ready loaded restored visible:version:2 blocked " + RESULT,
    "recache": ("loaded ready loaded restored visible:version:2 blocked " + RESULT +
                " loaded restored same-window"),
    "active": "loaded ready visible:version:2 / loaded blocked " + RESULT,
    "close-first": "loaded ready visible:version:2 close loaded / loaded blocked " + RESULT + " / restored",
    "navigate-first": "loaded ready visible:version:2 loaded / loaded blocked " + RESULT + " / loaded",
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == "/favicon.ico":
            return self.send_error(404)
        if self.path == "/pending":
            self.server.pending.set()
            if not self.server.resume.wait(15):
                return self.send_error(504)
        if self.path == "/start" and not self.server.pending.wait(10):
            return self.send_error(504)
        if self.path == "/blocked":
            self.server.blocked.set()
        if self.path == "/closed":
            self.server.closed.set()
        worker = self.path == "/owner.js"
        data = WORKER if worker else PAGE
        self.send_response(200)
        self.send_header("Content-Type", "text/javascript" if worker else "text/html")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def run(browser, server, case):
    def go(path):
        browser.call("POST", "/url", {"url": f"http://127.0.0.1:{server.server_port}/{path}"})

    def switch(tab):
        browser.call("POST", "/window", {"handle": tab})

    def trace():
        return browser.run("return sessionStorage.trace || ''", timeout=3).strip()

    def wait(label, timeout=6):
        end = monotonic() + timeout
        while monotonic() < end:
            try:
                current = trace()
                if label in current:
                    return current
            except WebDriverError:
                pass  # A navigation can replace the document while polling.
            sleep(0.05)
        raise TimeoutError(f"waiting for {label!r}, got {trace()!r}")

    first = browser.call("GET", "/window")
    go("notes")
    wait("loaded")
    if case == "worker":
        browser.run("startWorker()")
        wait("worker-version:")
        return wait("done")
    browser.run("openDraft()")
    wait("ready")
    if case in ("restore", "recache"):
        browser.run("restoreUpgrade = true; location.assign('/away')")
        wait("ready loaded")
        browser.call("POST", "/back", {})
        wait("blocked")
        browser.run("owner.close()")
        if case == "restore":
            return wait("done")
        # Confirm the same JS heap survives a second trip after the v1 close.
        wait("done")
        browser.run("restoreUpgrade = false; window.marker = 'same-window'; location.assign('/away')")
        wait("done loaded")
        browser.call("POST", "/back", {})
        wait("done loaded restored")
        browser.run("record(window.marker)")
        return trace()

    if case == "mixed":
        browser.run("cacheTwo()")
        wait("two cached:true loaded")
        browser.run("openDraft()")
        wait("cached:true loaded ready")
    second = browser.call("POST", "/window/new", {"type": "tab"})["handle"]
    switch(second)
    go("mixed" if case == "mixed" else "editor")
    wait("loaded")
    browser.run("editor = true; fetch('/start').then(upgrade)")
    switch(first)
    if case in ("active", "mixed"):
        server.pending.set()
        if not server.blocked.wait(5):
            raise TimeoutError("no blocked event with the owner in the foreground")
        if case == "mixed":
            # The blocked message must precede the live read and the explicit close.
            # The v2 success below then requires both cached connections to be gone.
            browser.run("readWhileBlocked()")
            wait("live:1:saved")
            switch(second)
            if trace() != "loaded blocked":
                raise WebDriverError("upgrade advanced before the live connection closed")
            switch(first)
            browser.run("owner.close(); record('close')")
            owner = trace()
        else:
            owner = trace()
            browser.run("owner.close()")
    else:
        browser.run("navigatePending = true; setTimeout(() => location.assign('/pending'), 0)")
        if not server.pending.wait(5) or not server.blocked.wait(5):
            raise TimeoutError("upgrade did not block during navigation")
        if case == "close-first" and not server.closed.wait(5):
            raise TimeoutError("owner did not close while the response was pending")
        server.resume.set()
        owner = wait(" loaded")
    switch(second)
    try:
        result = wait("done")
    except TimeoutError:
        if case == "mixed":
            raise  # Never return to the cached owner to make this pass.
        # Diagnostic only. A successful retry after Back is still a failure.
        result = "TIMEOUT " + trace()
        switch(first)
        browser.call("POST", "/back", {})
        result += " / Back: " + wait("close")
        switch(second)
        result += " / " + wait("done")
    else:
        # Back must reuse a page that closed in time. Only the still-blocking
        # history entry should need a fresh document.
        if case in ("close-first", "navigate-first"):
            switch(first)
            browser.call("POST", "/back", {})
            result += " / " + wait(owner + " ").split()[-1]
    return f"{owner} / {result}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--case", choices=CASES)
    args = parser.parse_args()
    failed = False
    for multi in (False, True):
        mode = "process-per-site" if multi else "single-process"
        for _ in range(args.repeat):
            for case, expected in CASES.items():
                if args.case and args.case != case:
                    continue
                with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server, TemporaryDirectory() as home:
                    server.pending, server.resume = Event(), Event()
                    server.blocked, server.closed = Event(), Event()
                    Thread(target=server.serve_forever, daemon=True).start()
                    env = dict(HOME=home, XDG_DATA_HOME=home, XDG_CONFIG_HOME=home, XDG_CACHE_HOME=home)
                    flags = process_flags(args.binary.resolve(), multi)
                    try:
                        with Browser(args.binary, args=flags, env=env) as browser:
                            actual = run(browser, server, case)
                    except (TimeoutError, WebDriverError) as error:
                        actual = str(error)
                    finally:
                        server.resume.set()
                        server.shutdown()
                    print(mode, case, "PASS" if actual == expected else "FAIL", actual, flush=True)
                    failed |= actual != expected
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
