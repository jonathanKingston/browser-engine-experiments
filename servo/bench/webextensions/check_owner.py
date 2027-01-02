"""Check browser registration isolation. No extension execution is expected."""
import argparse
import hashlib
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import threading
import time

from check_async import CONTROL, ISOLATED, package
from check_wake import Once, markers
from check_worker import ECHO, HERE, START, STOP, require

TOOLS = runpy.run_path(str(HERE.parent / "webdriver-tabs.py"))


class Session(TOOLS["Browser"]):
    def __init__(self, binary, server_port, mode, profile):
        self.port = TOOLS["free_port"]()
        self.had_content_processes = False
        self.multiprocess = True
        self.origins = [f"http://one.localhost:{server_port}"]
        self.profile = profile
        self.process = self.session = None
        self.log = open(profile / "log", "w+")
        hosts = profile / "hosts"
        hosts.write_text("127.0.0.1 one.localhost\n")
        env = {k: v for k, v in os.environ.items()
               if not k.startswith("SERVO_TEST_") and "proxy" not in k.lower()}
        env.update(HOME=str(profile), TMPDIR=str(profile), HOST_FILE=str(hosts),
                   XDG_DATA_HOME=str(profile / "data"), XDG_CACHE_HOME=str(profile / "cache"),
                   XDG_CONFIG_HOME=str(profile / "config"))
        if mode != "off":
            env["SERVO_TEST_WORKER_OWNER"] = "reviewed"
        engine = binary.parents[2]
        command = [binary, f"--webdriver={self.port}", "--headless", "--multiprocess",
                   "--config-dir", str(profile / "config"),
                   "--enable-experimental-web-platform-features",
                   "--prefs-file", str(engine / "resources/wpt-prefs.json"),
                   *(f"--pref={pref}" for pref in TOOLS["PREFS"])]
        if mode != "owned":
            command.append("--temporary-storage")
        self.process = subprocess.Popen([*command, "about:blank"], cwd=engine, env=env,
                                        stdout=self.log, stderr=self.log, start_new_session=True)
        try:
            for attempt in range(100):
                try:
                    self.command("GET", "/status")
                    break
                except OSError:
                    if self.process.poll() is not None or attempt == 99:
                        raise
                    time.sleep(.2)
            self.session = "/session/" + self.command(
                "POST", "/session", {"capabilities": {"alwaysMatch": {}}})["sessionId"]
            self.first = self.run("GET", "/window")
        except Exception:
            self._stop()
            raise


def exercise(browser, server, mode):
    expected = {
        "off": [],
        "temporary": ["refused"],
        "owned": ["installed generation=3 web_key=none checks=passed"],
    }[mode]

    def owner():
        return [line.split("OWNER_FIXTURE ", 1)[1] for line in browser._read_log().splitlines()
                if "OWNER_FIXTURE " in line]

    require(owner() == expected, f"unexpected browser registration {owner()}")
    tab = browser.tab(path="/client")
    require(browser.js(tab, ISOLATED), "page or dedicated worker binding")
    empty = "return (await navigator.serviceWorker.getRegistrations()).length === 0;"
    require(browser.js(tab, empty), "registration visible before page install")
    server.enabled.set()
    # Same bytes, path and declared scope as the pinned package, without host authority.
    require(browser.js(tab, """
        try {
          await navigator.serviceWorker.register("/background/echo.js");
          return false;
        } catch (error) {
          return error.name === "TypeError";
        }
    """), "page claimed identical package")
    require(server.requests == 1 and browser.js(tab, empty), "failed install persisted")
    server.script = CONTROL
    require(browser.js(tab, START) == "activated", "ordinary registration failed")
    require(browser.js(tab, ECHO, "control") is True, "ordinary runtime binding")
    require(browser.js(tab, """
        const regs = await navigator.serviceWorker.getRegistrations();
        return regs.length === 1 && regs[0].scope === location.origin + "/background/";
    """), "wrong web registration list")
    require(browser.js(tab, STOP) and browser.js(tab, empty), "ordinary removal")
    require(browser.content_processes(), "no content process")
    require(owner() == expected and not markers(browser), "unexpected delivery")
    # WebDriver keeps the shell alive after the last window closes.
    browser.run("DELETE", "/servo/shutdown")
    status = browser.process.wait(timeout=10)
    final = expected + (["removed generation=3"] if mode == "owned" else [])
    require(status == 0 and owner() == final, f"shutdown {status} {owner()}")
    return dict(mode=mode, owner=final, requests=server.requests,
                identical="refused", ordinary="activated and removed", visible_after=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--reviewed-binary-sha256", required=True)
    parser.add_argument("--mode", choices=["owned", "temporary", "off"], required=True)
    args = parser.parse_args()
    binary = args.binary.resolve()
    require(hashlib.sha256(binary.read_bytes()).hexdigest() == args.reviewed_binary_sha256,
            "unverified binary")
    with tempfile.TemporaryDirectory() as directory, ThreadingHTTPServer(("127.0.0.1", 0), Once) as server:
        server.enabled = threading.Event()
        server.refused = threading.Event()
        server.requests = 0
        server.script = package("global")
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            browser = Session(binary, server.server_port, args.mode, Path(directory))
            try:
                result = exercise(browser, server, args.mode)
            finally:
                if browser.process.poll() is None:
                    panics = browser.close()
                else:
                    output = browser._read_log()
                    browser.log.close()
                    panics = [line for line in output.splitlines() if TOOLS["PANIC"].match(line)]
            require(not panics, "browser panic")
        finally:
            server.shutdown()
    print(json.dumps(result))


if __name__ == "__main__":
    main()
