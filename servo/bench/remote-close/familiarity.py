"""Supplement the frozen close matrix with opener ownership and exact-origin cases.

Run with Python 3.11+: familiarity.py BINARY OUTPUT_DIRECTORY
Each case uses a fresh browser and only loopback documents.
"""
import argparse
import hashlib
import json
from pathlib import Path
from queue import Queue
import socket
from threading import Thread
from urllib.parse import urlparse

import check


# Use the frozen fixture's trusted-click/attempt instrumentation, adding a name
# and an acknowledgement for reusing an existing window.
check.FRAME = check.FRAME.replace(
    b"else if (event.data.url) popup = open(event.data.url);",
    b"""else if ('url' in event.data) {
        popup = open(event.data.url, event.data.name || '_blank');
        parent.postMessage({opened: !!popup}, '*');
    }""",
)


class Handler(check.Handler):
    def do_GET(self):
        if urlparse(self.path).path == "/error":
            # An ordinary same-origin URL whose network error document must have
            # an opaque origin. No request leaves this loopback server.
            self.close_connection = True
            self.connection.shutdown(socket.SHUT_RDWR)
            return
        super().do_GET()

    def end_headers(self):
        if urlparse(self.path).path == "/opaque":
            self.send_header("Content-Security-Policy", "sandbox allow-scripts")
        super().end_headers()


def open_from_frame(browser, index, url):
    browser.run("""
        window.afterClose = null;
        frames[arguments[0]].postMessage({url: arguments[1], name: 'owned'}, '*');
    """, index, url)
    check.wait_for(lambda: browser.run("return window.afterClose?.opened"), "window.open acknowledgement")


def close_from_frame(browser, server, index, target, expected):
    browser.run("window.afterClose = null; frames[arguments[0]].postMessage('close', '*')", index)
    attempt = server.attempts.get(timeout=5)
    if attempt != {"active": False, "popup": True, "trustedClick": False}:
        raise RuntimeError(f"Unexpected close attempt: {attempt}")
    closed = check.observe(browser, target, expected)
    result = {"closed": closed, "expected_closed": expected, "pass": closed == expected}
    if not closed:
        reply = check.wait_for(lambda: browser.run("return window.afterClose"), "close return")
        result["proxy_closed"] = reply["closed"]
        result["pass"] &= reply["closed"] is False
    return result


def run_case(browser, server, name):
    local = f"http://127.0.0.1:{server.server_port}"
    other = f"http://localhost:{server.server_port}"
    browser.call("POST", "/url", {"url": local + "/"})
    root = browser.call("GET", "/window")
    result = {}
    if name in ("reused-owner", "newly-sandboxed-creator", "escaped-disowned"):
        sandbox = None if name == "newly-sandboxed-creator" else "allow-popups"
        if name == "escaped-disowned":
            sandbox += " allow-popups-to-escape-sandbox"
        check.add_frame(browser, local + "/frame", sandbox)
        open_from_frame(browser, 0, local + "/target")
        target = check.new_window(browser, root, local + "/target")
        if name == "escaped-disowned":
            if not browser.run("opener = null; return opener === null"):
                raise RuntimeError("Opener was not disowned")
            check.select(browser, root)
            return close_from_frame(browser, server, 0, target, True)
        check.select(browser, root)
        if name == "reused-owner":
            browser.run("window.childReady = false")
            check.add_frame(browser, local + "/frame", "allow-popups")
            open_from_frame(browser, 1, "")
            if len(browser.call("GET", "/window/handles")) != 2:
                raise RuntimeError("Named window was not reused")
            result["new_opener"] = close_from_frame(browser, server, 1, target, False)
            if result["new_opener"]["closed"]:
                return {**result, "pass": False}
            result["original_creator"] = close_from_frame(browser, server, 0, target, True)
            result["pass"] = result["new_opener"]["pass"] and result["original_creator"]["pass"]
            return result
        browser.run("""
            window.childReady = false;
            const frame = document.querySelector('iframe');
            frame.sandbox = 'allow-scripts allow-same-origin allow-popups';
            frame.src += '?sandboxed';
        """)
        check.wait_for(lambda: browser.run("return window.childReady"), "sandboxed reload")
        open_from_frame(browser, 0, "")
        return close_from_frame(browser, server, 0, target, False)

    first = other if name == "disowned-cross-to-same" else local
    path = "/opaque" if name == "csp-opaque-disowned" else "/target"
    browser.run("window.popup = open(arguments[0], 'owned')", first + path)
    target = check.new_window(browser, root, first + path)
    if not browser.run("opener = null; return opener === null"):
        raise RuntimeError("Opener was not disowned")
    if name in ("disowned-cross-to-same", "disowned-same-to-cross", "error-document-disowned"):
        destination = (other if name == "disowned-same-to-cross" else local) + (
            "/error" if name == "error-document-disowned" else "/next")
        try:
            browser.call("POST", "/url", {"url": destination})
        except Exception as error:
            if name != "error-document-disowned":
                raise
            result["navigation_error"] = str(error)
        check.wait_for(lambda: browser.run("return document.readyState === 'complete'"), "navigation")
        result["opener_null_after_navigation"] = browser.run("return opener === null")
        if not result["opener_null_after_navigation"]:
            return {**result, "pass": False}
    if name in ("csp-opaque-disowned", "error-document-disowned"):
        result["origin"] = browser.run("return origin")
        if result["origin"] != "null":
            raise RuntimeError(f"Expected an opaque document, got {result['origin']}")
    check.select(browser, root)
    if name == "reopen-disowned":
        result["same_proxy"] = browser.run("return open('', 'owned') === popup")
        check.select(browser, target)
        result["opener_restored"] = browser.run("return opener !== null")
        check.select(browser, root)
    expected = name in ("same-disowned", "disowned-cross-to-same", "reopen-disowned")
    result["proxy_closed"] = browser.run("popup.close(); return popup.closed")
    result["closed"] = check.observe(browser, target, expected)
    result["expected_closed"] = expected
    result["pass"] = result["closed"] == expected and (expected or result["proxy_closed"] is False)
    if name == "reopen-disowned":
        result["pass"] &= result["same_proxy"] and result["opener_restored"]
    return result


CASES = ["same-disowned", "csp-opaque-disowned", "error-document-disowned",
         "disowned-cross-to-same", "disowned-same-to-cross", "reopen-disowned",
         "reused-owner", "newly-sandboxed-creator", "escaped-disowned"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--case", action="append", choices=CASES)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with args.binary.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    report = {"binary_sha256": digest, "fixture_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "shared_fixture_sha256": hashlib.sha256(Path(check.__file__).read_bytes()).hexdigest(), "results": []}
    with check.ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            for name in args.case or CASES:
                server.attempts = Queue()
                try:
                    with check.Browser(args.binary, log=args.output / f"{name}.log") as browser:
                        result = run_case(browser, server, name)
                except Exception as error:
                    result = {"error": str(error), "pass": False}
                row = {"name": name, **result}
                report["results"].append(row)
                print(json.dumps(row), flush=True)
                (args.output / "results.json").write_text(json.dumps(report, indent=2) + "\n")
        finally:
            server.shutdown()
    return 0 if all(row["pass"] for row in report["results"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
