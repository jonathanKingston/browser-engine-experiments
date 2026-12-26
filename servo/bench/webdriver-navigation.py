"""Check Classic navigation waits against gated loopback responses.

Run with python3 servo/bench/webdriver-navigation.py PATH_TO_SERVO.
Times are observations. The assertions check response ordering and document state.
"""
import argparse
import base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from threading import Event, Thread
from time import monotonic, sleep

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from servo_browser import Browser, WebDriverError  # noqa: E402

PAGE_LOAD_MS = 600
PIXEL = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")


class Fixture(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        key, _, resource = self.path.removeprefix("/").partition("/")
        if key != self.server.key:
            self.send_error(404)
            return
        case = self.server.case
        if resource in ("interactive", "loaded"):
            if resource == "interactive":
                self.server.interactive.set()
            else:
                self.server.loaded.set()
            body, mime = b"ok", "text/plain"
        elif resource == "page":
            extra = {
                "script": '<iframe srcdoc="child"></iframe><script src="script"></script>',
                "image": '<img src="image">',
                "short": '<img src="short">',
            }.get(case, "")
            body = (f'<!doctype html><title>{key}</title><body onload="fetch(\'loaded\')">'
                    '<script>document.addEventListener("readystatechange", () => {'
                    'if (document.readyState == "interactive") fetch("interactive")'
                    '})</script>'
                    f'{extra}<p id="end">parsed</p>').encode()
            mime = "text/html"
        elif resource == "script":
            body, mime = b"window.scriptRan = true", "application/javascript"
        elif resource in ("image", "short"):
            body, mime = PIXEL, "image/png"
        else:
            self.send_error(404)
            return

        if resource == case:
            self.server.requested.set()
            if case == "short":
                sleep(0.2)
            elif not self.server.release.wait(3):
                self.server.expired = True
            self.server.released_at = monotonic()
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def navigate(browser, server, strategy, case, expected):
    server.key = key = f"{strategy}-{case}"
    server.case = case
    server.requested, server.release = Event(), Event()
    server.interactive, server.loaded = Event(), Event()
    server.released_at = None
    server.expired = False
    url = f"http://127.0.0.1:{server.server_port}/{key}/page"
    start = monotonic()
    early = None
    try:
        try:
            value = browser.call("POST", "/url", {"url": url}, timeout=5)
            result = "ok" if value is None else repr(value)
        except WebDriverError as error:
            result = str(error).split(":", 1)[0]
        returned = monotonic()
        if case != "fast" and not server.requested.wait(1):
            raise AssertionError(f"{key} resource never requested")
        if case == "image" and not server.interactive.wait(1):
            raise AssertionError(f"{key} document never became interactive while the image was held")
        if case == "image" and strategy == "eager" and result == "ok":
            early = browser.run("return [document.title, document.readyState, "
                                "document.querySelector('#end')?.textContent, document.images[0]?.complete]",
                                timeout=2)
        interactive = server.interactive.is_set()
    finally:
        server.release.set()
    if not server.loaded.wait(3):
        raise AssertionError(f"{key} load did not finish after release")
    final = browser.run("return [document.title, document.readyState, window.scriptRan || false, "
                        "document.images[0]?.naturalWidth || 0]", timeout=3)
    ok = result == expected and not server.expired
    if case != "fast":
        ok &= server.released_at is not None and ((returned >= server.released_at) == (case == "short"))
    if case in ("page", "script"):
        ok &= not interactive
    if case == "image" and strategy == "eager":
        ok &= early == [key, "interactive", "parsed", False]
    ok &= final == [key, "complete", case == "script", int(case in ("image", "short"))]
    print(json.dumps(dict(strategy=strategy, case=case, expected=expected, result=result,
                          returned_ms=round((returned - start) * 1000, 1),
                          released_ms=round((server.released_at - start) * 1000, 1) if server.released_at else None,
                          interactive_before_release=interactive if case in ("page", "script", "image") else None,
                          early=early, final=final, passed=ok)))
    return ok


def check(browser, server):
    browser.call("DELETE", "")
    browser.session = None
    results = []
    for strategy in ("none", "eager", "normal", "default"):
        caps = {"timeouts": {"pageLoad": PAGE_LOAD_MS}}
        if strategy != "default":
            caps["pageLoadStrategy"] = strategy
        session = browser.call("POST", "/session", {"capabilities": {"alwaysMatch": caps}})
        browser.session = session["sessionId"]
        try:
            actual = session["capabilities"]
            assert actual["pageLoadStrategy"] == caps.get("pageLoadStrategy", "normal")
            assert actual["timeouts"]["pageLoad"] == PAGE_LOAD_MS
            try:
                browser.call("POST", "/url", {"url": "relative"})
            except WebDriverError as error:
                assert str(error).startswith("invalid argument:"), error
            else:
                raise AssertionError("Accepted a relative URL")
            for case in ("fast", "page", "script", "image"):
                early = strategy == "none" or (strategy == "eager" and case == "image")
                expected = "ok" if early or case == "fast" else "timeout"
                results.append(navigate(browser, server, strategy, case, expected))
            if strategy in ("normal", "default"):
                results.append(navigate(browser, server, strategy, "short", "ok"))
        finally:
            browser.call("DELETE", "")
            browser.session = None
    try:
        browser.call("POST", "/session", {"capabilities": {"alwaysMatch": {"pageLoadStrategy": "unknown"}}})
    except WebDriverError as error:
        assert str(error).startswith("invalid argument:"), error
    else:
        raise AssertionError("Accepted an unknown strategy")
    print(f"{sum(results)}/{len(results)} navigations passed", file=sys.stderr)
    return all(results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    args = ["--multiprocess", "--pref=network_http_proxy_uri=", "--pref=network_https_proxy_uri="]
    with ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with Browser(parser.parse_args().binary, args=args) as browser:
                sys.exit(0 if check(browser, server) else 1)
        finally:
            server.shutdown()
            thread.join()
