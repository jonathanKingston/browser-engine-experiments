"""Run one explicitly selected synthetic package in a fresh test profile."""
import argparse
import hashlib
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import runpy
import threading
import time
import uuid

from check_wake import Once, markers
from check_worker import DENIED, ECHO, HERE, START, STOP, require


PACKAGE = Path(__file__).resolve().parent / "async"
MANIFEST = "d29d0fe189b0a723cbc077b06dc2045f8eb798786534188026b3b000a7a8d09e"
SCRIPTS = {
    "cache": "8c34b2268628cff45ec5185e1e48ecf0043f0275e25be2b7de94003af42c1631",
    "global": "f4c04b5f7b516913e3de9f580e20ca9c8e5d7253a53bb968a4b0159594f3201c",
}
CONTROL = b"""
self.addEventListener("message", event => {
  event.ports[0].postMessage(typeof self.browser?.runtime === "undefined");
});
"""


def package(variant):
    manifest = (PACKAGE / "manifest.json").read_bytes()
    require(hashlib.sha256(manifest).hexdigest() == MANIFEST, "manifest digest")
    data = json.loads(manifest)
    require(data["manifest_version"] == 3 and
            data["background"] == {"service_worker": "echo.js"}, "background")
    prefix = b"const useCache = true;\n" if variant == "cache" else b"const useCache = false;\n"
    source = prefix + (PACKAGE / "echo.js").read_bytes()
    require(hashlib.sha256(source).hexdigest() == SCRIPTS[variant], "package digest")
    return source


ISOLATED = """
if (typeof self.browser?.runtime !== "undefined" ||
    typeof deliverPinnedEvent !== "undefined") return false;
const url = URL.createObjectURL(new Blob([
    "postMessage(typeof self.browser?.runtime === 'undefined')"
], {type: "text/javascript"}));
const worker = new Worker(url);
try {
  return await new Promise((resolve, reject) => {
    worker.onmessage = e => resolve(e.data);
    worker.onerror = () => reject(Error("dedicated worker"));
  });
} finally {
  worker.terminate();
  URL.revokeObjectURL(url);
}
"""


def retained_markers(browser):
    lines = (browser.profile / "log").read_text(errors="replace").splitlines()
    return [line.split("RETAINED_START ", 1)[1] for line in lines if "RETAINED_START " in line]


def probe(browser, server, variant, revoke, control, stale):
    tab = browser.tab(path="/client")
    require(browser.js(tab, ISOLATED), "page or dedicated worker binding")
    server.enabled.set()
    start = START.replace("if (!worker)", "window.pair = [reg, worker]; if (!worker)")
    require(browser.js(tab, start) == "activated", "activation")
    server.enabled.clear()
    if not control:
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline:
            if stale and len(retained_markers(browser)) >= 2:
                break
            if not stale and len(markers(browser)) >= 9:
                break
            time.sleep(.05)
    lines = markers(browser)
    require(browser.js(tab, """
        const reg = await navigator.serviceWorker.getRegistration("/background/");
        return reg === pair[0] && reg.active === pair[1] &&
            reg.active.state === "activated" && !navigator.serviceWorker.controller &&
            typeof window.browser?.runtime === "undefined";
    """), "client or registration changed")
    if control:
        require(not lines and browser.js(tab, ECHO, "ordinary") is True, "ordinary binding")
    else:
        require(len(lines) == (7 if stale else 9), f"unexpected transitions {lines}")
        _, registration, worker, warm = lines[0].split()
        cold = lines[4].split()[-1]
        require(all(re.fullmatch("[0-9a-f]{32}", n) for n in (warm, cold))
                and warm != cold, "event nonces")
        _, _, first, value, _ = lines[2].split()
        require(uuid.UUID(first).version == uuid.UUID(value).version == 4 and
                first != value, "install or execution identity")
        ids = f"{registration} {worker}"
        transitions = [
            f"queued {ids} {warm}",
            f"pending {warm} true",
            f"async {warm} {first} {value} 1",
            f"stopped {ids}",
            f"queued {ids} {cold}",
            f"wake {ids}",
            f"ready {worker} queued 1",
        ]
        # An ordinary message confirms liveness after the delivery decision.
        reply = browser.js(tab, ECHO, "counts")
        second = reply["boot"]
        require(uuid.UUID(second).version == 4 and first != second, "new execution")
        require(reply == dict(boot=second, installs=0, messages=int(not (revoke or stale))), "counts")
        if stale:
            require(retained_markers(browser) == [f"response {worker}", f"stale {cold}"],
                    "stale delivery was not refused")
        elif revoke:
            transitions += [f"revoked {worker}", f"discarded {cold}"]
        else:
            recovered = value if variant == "cache" else "missing"
            transitions += [f"pending {cold} false", f"async {cold} {second} {recovered} 0"]
        require(lines == transitions, f"wrong listener results {lines}")
    require(server.requests == 1, "script refetched")
    require(browser.js(tab, STOP), "unregister")
    require(browser.js(tab, DENIED) and server.refused.is_set(), "disabled")
    require(browser.content_processes(), "no content process")
    require(markers(browser) == lines, "late callback")
    return dict(package=variant, revoke=revoke, stale=stale, control=control, markers=lines,
                requests=server.requests, cold=None if control else reply)


def check_scheduled_start(browser, result, retained):
    # Read only fixture transitions. The task must run once on the cold
    # execution, between the manager's wake request and evaluation receipt.
    lines = (browser.profile / "log").read_text(errors="replace").splitlines()
    observed = []
    for line in lines:
        if retained and "RETAINED_START " in line:
            observed.append(line.split("RETAINED_START ", 1)[1])
        elif "PINNED_START " in line:
            observed.append(line.split("PINNED_START ", 1)[1])
        elif "ECHO_FIXTURE " in line:
            observed.append(line.split("ECHO_FIXTURE ", 1)[1])
    expected = list(result["markers"])
    if not result["control"]:
        worker = expected[0].split()[2]
        expected.insert(6, f"task {worker}")
        if retained:
            expected.insert(6, f"response {worker}")
        if result["stale"]:
            expected.append("stale " + result["markers"][4].split()[-1])
    require(observed == expected, f"wrong startup ordering {observed}")
    result["startup_tasks"] = int(not result["control"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--install-test-package", required=True, choices=sorted(SCRIPTS))
    parser.add_argument("--expect-scheduled-start", action="store_true")
    parser.add_argument("--expect-retained-response", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--revoke", action="store_true")
    mode.add_argument("--ordinary-control", action="store_true")
    mode.add_argument("--stale", action="store_true")
    args = parser.parse_args()
    os.environ.pop("SERVO_TEST_STALE_DELIVERY", None)
    if args.stale:
        os.environ["SERVO_TEST_STALE_DELIVERY"] = "1"
        args.expect_retained_response = True
    variant = args.install_test_package
    source = package(variant)
    browser_class = runpy.run_path(str(HERE.parent / "webdriver-tabs.py"))["Browser"]
    with ThreadingHTTPServer(("127.0.0.1", 0), Once) as server:
        server.enabled = threading.Event()
        server.refused = threading.Event()
        server.requests = 0
        server.script = CONTROL if args.ordinary_control else source
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            os.environ["SERVO_TEST_ECHO_PORT"] = str(server.server_port)
            os.environ["SERVO_TEST_FIXTURE_ROUTE"] = "revoke" if args.revoke else "allow"
            os.environ["SERVO_TEST_PINNED_PACKAGE"] = variant
            browser = browser_class(str(args.binary.absolute()), "multi", server.server_port)
            try:
                result = probe(browser, server, variant, args.revoke, args.ordinary_control, args.stale)
                if args.expect_scheduled_start or args.expect_retained_response:
                    check_scheduled_start(browser, result, args.expect_retained_response)
            finally:
                server.enabled.clear()
                panics = browser.close()
            require(not panics, "browser panic")
        finally:
            server.shutdown()
    print(json.dumps(result))


if __name__ == "__main__":
    main()
