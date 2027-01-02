"""Headless end-to-end probe for the opt-in fixture listener adapter."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import threading
import time
import uuid
from http.server import ThreadingHTTPServer

from check_wake import Once, markers
from check_worker import DENIED, ECHO, HERE, START, STOP, pinned_script, require


def probe(browser, server, revoke):
    tab = browser.tab(path="/client")
    server.enabled.set()
    start = START.replace("if (!worker)", "window.pair = [reg, worker]; if (!worker)")
    require(browser.js(tab, start) == "activated", "activation")
    server.enabled.clear()

    deadline = time.monotonic() + 8
    expected = 8 if revoke else 7
    while time.monotonic() < deadline and len(markers(browser)) < expected:
        time.sleep(.05)
    lines = markers(browser)
    require(len(lines) == expected, f"incomplete transitions {lines}")
    _, registration, worker, warm = lines[0].split()
    cold = lines[3].split()[-1]
    require(all(re.fullmatch("[0-9a-f]{32}", value) for value in (warm, cold))
            and warm != cold, "invalid nonce")
    ids = f"{registration} {worker}"
    first = lines[1].split()[-1]
    require(uuid.UUID(first).version == 4, "warm boot")
    transitions = [
        f"queued {ids} {warm}",
        f"ack {ids} {warm} {first}",
        f"stopped {ids}",
        f"queued {ids} {cold}",
        f"wake {ids}",
        f"ready {worker} queued 1",
    ]
    if revoke:
        transitions += [f"revoked {worker}", f"discarded {cold}"]
    else:
        transitions.append(f"ack {ids} {cold} {lines[6].split()[-1]}")
    require(lines == transitions, f"unexpected transitions {lines}")
    require(browser.js(tab, """
        const reg = await navigator.serviceWorker.getRegistration("/background/");
        return reg === pair[0] && reg.active === pair[1] &&
            reg.active.state === "activated" && !navigator.serviceWorker.controller &&
            typeof window.browser?.runtime === "undefined" &&
            typeof receiveFixtureMessage === "undefined";
    """), "client binding or replaced worker")

    # A normal message after dispatch acts as a barrier on the same event loop.
    # The revoked case must still have a live, responsive cold execution.
    nonce = str(uuid.uuid4())
    reply = browser.js(tab, ECHO, nonce)
    second = reply["boot"]
    require(uuid.UUID(second).version == 4 and second != first, "cold boot")
    require(reply == dict(nonce=nonce, boot=second, sequence=1, serviceWorker=True,
                          extendable=True, scope=browser.origins[0] + "/background/",
                          runtime="undefined"), "ordinary message")
    require(revoke or lines[-1].endswith(" " + second), "wrong listener execution")
    require(server.requests == 1, "script refetched")
    require(browser.js(tab, STOP), "unregister")
    require(browser.js(tab, DENIED) and server.refused.is_set(), "registration after disable")
    require(browser.content_processes(), "no content process")
    require(markers(browser) == transitions, "late or duplicate event")
    return dict(revoke=revoke, markers=lines, cold=second, requests=server.requests)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--allow-echo-fixture", action="store_true", required=True)
    parser.add_argument("--revoke", action="store_true")
    args = parser.parse_args()
    browser_class = runpy.run_path(str(HERE.parent / "webdriver-tabs.py"))["Browser"]
    with ThreadingHTTPServer(("127.0.0.1", 0), Once) as server:
        server.enabled = threading.Event()
        server.refused = threading.Event()
        server.requests = 0
        server.script = pinned_script()
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            os.environ["SERVO_TEST_ECHO_PORT"] = str(server.server_port)
            os.environ["SERVO_TEST_FIXTURE_ROUTE"] = "revoke" if args.revoke else "allow"
            browser = browser_class(str(args.binary.absolute()), "multi", server.server_port)
            try:
                result = probe(browser, server, args.revoke)
            finally:
                server.enabled.clear()
                panics = browser.close()
            require(not panics, "browser panic")
        finally:
            server.shutdown()
    print(json.dumps(result))


if __name__ == "__main__":
    main()
