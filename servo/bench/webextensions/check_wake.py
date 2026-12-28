"""Opt-in lifecycle probe for the fixed package from the worker control."""
import argparse
import json
import os
from pathlib import Path
import runpy
import threading
import time
import uuid
from http.server import ThreadingHTTPServer

from check_worker import DENIED, HERE, START, STOP, Fixture, pinned_script, require


class Once(Fixture):
    def do_GET(self):
        if self.path == "/background/echo.js":
            self.server.requests += 1
        super().do_GET()


def markers(browser):
    lines = (browser.profile / "log").read_text(errors="replace").splitlines()
    return [line.split("ECHO_FIXTURE ", 1)[1] for line in lines if "ECHO_FIXTURE " in line]


def probe(browser, server, expect_stop, uninstall):
    tab = browser.tab(path="/client")
    scope = browser.origins[0] + "/background/"
    server.enabled.set()
    require(browser.js(tab, START) == "activated", "activation")
    # Neither a second registration nor a second successful network load is allowed.
    server.enabled.clear()
    require(browser.js(tab, """
        window.saved = await navigator.serviceWorker.getRegistration("/background/");
        window.oldWorker = saved.active;
        window.receipts = [];
        return oldWorker.state === "activated" && !navigator.serviceWorker.controller
            && typeof window.browser?.runtime === "undefined";
    """), "initial state")

    def echo(sequence):
        nonce = str(uuid.uuid4())
        reply = browser.js(tab, """
            const reg = await navigator.serviceWorker.getRegistration("/background/");
            if (reg !== saved || reg.active !== oldWorker || oldWorker.state !== "activated") {
              throw Error("worker or registration replaced");
            }
            const channel = new MessageChannel();
            const response = new Promise(resolve => channel.port1.onmessage = event => {
              receipts.push(event.data.nonce);
              resolve(event.data);
            });
            oldWorker.postMessage({type: "echo", nonce: args[0]}, [channel.port2]);
            return await response;
        """, nonce)
        boot = reply["boot"]
        require(uuid.UUID(boot).version == 4 and boot != nonce, "boot token")
        require(reply == dict(nonce=nonce, boot=boot, sequence=sequence, serviceWorker=True,
                              extendable=True, scope=scope, runtime="undefined"), "unexpected reply")
        return nonce, boot

    original, first = echo(1)
    if expect_stop:
        deadline = time.monotonic() + 8
        while not markers(browser) and time.monotonic() < deadline:
            time.sleep(.05)
        lines = markers(browser)
        require(len(lines) == 1 and lines[0].startswith("stopped "), "no verified stop")
    else:
        time.sleep(.5)
        require(not markers(browser), "control stopped")
    nonces = [original]
    boots = [first]
    if not uninstall:
        nonce, second = echo(1 if expect_stop else 2)
        require((second != first) == expect_stop, "wrong execution identity")
        nonces.append(nonce)
        boots.append(second)
        nonce, third = echo(2 if expect_stop else 3)
        require(second == third, "unexpected second restart")
        nonces.append(nonce)
    require(server.requests == 1, "unexpected script request")
    require(browser.js(tab, STOP), "registration did not become redundant")
    require(browser.js(tab, """
        const channel = new MessageChannel();
        channel.port1.onmessage = event => receipts.push(event.data.nonce);
        try {
          retired.postMessage({type: "echo", nonce: args[0]}, [channel.port2]);
        } catch (error) {
          if (error.name !== "InvalidStateError") throw error;
        }
        await new Promise(resolve => setTimeout(resolve, 500));
        return JSON.stringify(receipts) === JSON.stringify(args[1])
            && (await navigator.serviceWorker.getRegistrations()).length === 0;
    """, str(uuid.uuid4()), nonces), "duplicate or post-removal receipt")
    require(browser.js(tab, DENIED) and server.refused.is_set(), "registration after disable")
    require(browser.content_processes(), "no content process")
    lines = markers(browser)
    if expect_stop and not uninstall:
        ids = lines[0].removeprefix("stopped ")
        require(len(lines) == 3 and lines[1] == "wake " + ids and
                lines[2].startswith("ready ") and lines[2].endswith(" queued 1") and
                ids.endswith(" " + lines[2][6:-9]), "wrong engine transitions")
    else:
        require(len(lines) == int(expect_stop), "unexpected wake")
    return dict(mode="stop" if expect_stop else "control", uninstall_before_wake=uninstall,
                boots=boots, markers=lines, echoes=len(nonces), requests=server.requests)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--allow-echo-fixture", action="store_true", required=True)
    parser.add_argument("--control", action="store_true")
    parser.add_argument("--uninstall-before-wake", action="store_true")
    args = parser.parse_args()
    browser_class = runpy.run_path(str(HERE.parent / "webdriver-tabs.py"))["Browser"]
    with ThreadingHTTPServer(("127.0.0.1", 0), Once) as server:
        server.enabled = threading.Event()
        server.refused = threading.Event()
        server.requests = 0
        server.script = pinned_script()
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            os.environ.pop("SERVO_TEST_ECHO_PORT", None)
            if not args.control:
                os.environ["SERVO_TEST_ECHO_PORT"] = str(server.server_port)
            browser = browser_class(str(args.binary.absolute()), "multi", server.server_port)
            try:
                result = probe(browser, server, not args.control, args.uninstall_before_wake)
            finally:
                server.enabled.clear()
                panics = browser.close()
            require(not panics, "browser panic")
        finally:
            server.shutdown()
    print(json.dumps(result))


if __name__ == "__main__":
    main()
