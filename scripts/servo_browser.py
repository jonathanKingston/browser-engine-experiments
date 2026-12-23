"""Start Servo or Chrome with WebDriver, for checks outside wptrunner."""
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

WINDOW = (1024, 768)
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class WebDriverError(Exception):
    pass


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class Browser:
    """One fresh browser with its own profile. Use it as a context manager."""

    def __init__(self, binary, driver=None, args=(), log=None, env=None):
        self.port = free_port()
        self.temporary = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        binary = str(Path(binary).absolute())
        width, height = WINDOW
        if driver:
            command = [str(driver), f"--port={self.port}"]
            options = {"binary": binary, "args": [
                "--headless=new", "--no-sandbox", f"--window-size={width},{height}",
                f"--user-data-dir={self.temporary.name}", *args]}
            self.capabilities = {"goog:chromeOptions": options, "acceptInsecureCerts": False}
        else:
            command = [binary, "--headless", f"--webdriver={self.port}", "--temporary-storage",
                       f"--window-size={width}x{height}",
                       "--enable-experimental-web-platform-features", *args, "about:blank"]
            self.capabilities = {}
        self.log = open(log or os.devnull, "wb")
        self.process = subprocess.Popen(command, stdout=self.log, stderr=subprocess.STDOUT,
                                        env={**os.environ, **(env or {})}, start_new_session=True)
        self.session = None

    def __enter__(self):
        try:
            deadline = time.monotonic() + 30
            while True:
                try:
                    self.call("GET", "/status", timeout=3)
                    break
                except (OSError, WebDriverError):
                    if self.process.poll() is not None or time.monotonic() > deadline:
                        raise WebDriverError("The browser did not start") from None
                    time.sleep(0.1)
            value = self.call("POST", "/session",
                              {"capabilities": {"alwaysMatch": self.capabilities}}, timeout=60)
            self.session = value["sessionId"]
            return self
        except BaseException:
            self.close()
            raise

    def __exit__(self, *exc):
        self.close()

    def call(self, method, path, body=None, timeout=60):
        if self.session:
            path = f"/session/{self.session}{path}"
        data = json.dumps(body or {}).encode() if method == "POST" else None
        request = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data,
                                         {"Content-Type": "application/json"}, method=method)
        try:
            with OPENER.open(request, timeout=timeout) as response:
                return json.load(response)["value"]
        except urllib.error.HTTPError as error:
            try:
                value = json.load(error)["value"]
                message = f"{value['error']}: {value['message']}"
            except (ValueError, KeyError, TypeError):
                message = str(error)
            raise WebDriverError(message.splitlines()[0]) from None

    def run(self, script, *args, timeout=60):
        return self.call("POST", "/execute/sync", {"script": script, "args": args}, timeout)

    @property
    def alive(self):
        return self.process.poll() is None

    def close(self):
        """Stop the browser and everything it started."""
        try:
            os.killpg(self.process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        self.process.wait()
        self.log.close()
        self.temporary.cleanup()
