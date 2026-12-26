"""Check that a held mouse button can't suppress the next reftest's click."""
import argparse
from contextlib import closing
import logging
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from replay_servo import process_flags
from replay_servo_harness import manifest
from servo_browser import Browser
from setup import check_wpt, git


def fixture(event, release):
    # Both documents allocate the same pointer id. Only the second lifts the button.
    return f"""<!doctype html><html class="reftest-wait"><style>html {{ background: red }}</style>
<script src="/resources/testdriver.js"></script>
<script src="/resources/testdriver-actions.js"></script>
<body><script>
addEventListener("{event}", () => document.documentElement.style.background = "green");
new test_driver.Actions().pointerMove(80, 80).pointerDown(){release}.send().then(() => {{
  document.documentElement.classList.remove("reftest-wait");
}});
</script>"""


def server_for(wpt):
    from wptserve.handlers import StaticHandler, StringHandler
    from wptserve.server import WebTestHttpd

    runner = wpt / "tools/wptrunner/wptrunner"
    # Use the same testdriver message queue as wptrunner's environment.py.
    driver = [wpt / "resources/testdriver.js", runner / "executors/message-queue.js", runner / "testdriver-extra.js"]
    routes = [
        ("GET", "/testharness_runner.html", StaticHandler([runner / "testharness_runner.html"], {}, "text/html")),
        ("GET", "/resources/testdriver.js", StaticHandler(driver, {}, "text/javascript")),
        ("GET", "/resources/testdriver-actions.js",
         StaticHandler([wpt / "resources/testdriver-actions.js"], {}, "text/javascript")),
        ("GET", "/hold", StringHandler(fixture("pointerdown", ""), "text/html")),
        ("GET", "/click", StringHandler(fixture("click", ".pointerUp()"), "text/html")),
        ("GET", "/green", StringHandler("<!doctype html><style>html { background: green }</style>", "text/html")),
        ("GET", "/red", StringHandler("<!doctype html><style>html { background: red }</style>", "text/html")),
    ]
    return WebTestHttpd(host="127.0.0.1", port=0, routes=routes)


def run(binary, wpt, server, pages):
    from wptrunner.environment import wait_for_service
    from wptrunner.executors.executorservo import ServoRefTestExecutor
    from wptrunner.wpttest import ReftestTest

    logger = logging.getLogger("reftestactions")
    config = {"browser_host": server.host, "ports": {"http": [server.port]}}
    args = [*process_flags(binary), "--pref=network_http_proxy_uri=", "--pref=network_https_proxy_uri="]
    # Let the executor open the WebDriver session in this new browser.
    with closing(Browser(binary, args=args)) as browser:
        wait_for_service(logger, server.host, browser.port, timeout=10, server_process=browser.process)
        driver = SimpleNamespace(webdriver_url=f"http://{server.host}:{browser.port}", pac=None)
        executor = ServoRefTestExecutor(logger, driver, config, capabilities={}, screenshot_cache={})
        executor.setup(None)
        try:
            reference = ReftestTest("/", str(wpt), "/green", [], None, [])
            statuses = []
            for page in pages:
                test = ReftestTest("/", str(wpt), page, [], None, [(reference, "==")], testdriver=True)
                result, _ = executor.do_test(test)
                statuses.append(result.status)
                print(browser.process.pid, page, result.status)
        finally:
            executor.teardown()
    return statuses


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wpt", type=Path)
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    pins = manifest("reftestactions")
    wpt = args.wpt.resolve()
    tree = git(wpt, "write-tree")
    if tree not in pins["trees"].values():
        parser.error("Expected the pristine, test-only or patched reftestactions tree")
    check_wpt(wpt, pins["wpt"], full=True, tree=tree)
    sys.path.insert(0, str(wpt))
    from tools import localpaths  # noqa: F401

    server = server_for(wpt)
    server.start()
    try:
        fresh = run(args.binary.resolve(), wpt, server, ["/click", "/red"])
        shared = run(args.binary.resolve(), wpt, server, ["/hold", "/click", "/red"])
    finally:
        server.stop()
    # An unrelated mismatch must still fail in both sessions.
    return int(fresh != ["PASS", "FAIL"] or shared != ["PASS", "PASS", "FAIL"])


if __name__ == "__main__":
    sys.exit(main())
