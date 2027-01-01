"""Print the memory of Servo, in MB, while a page that keeps using new data is hidden or visible.

run.py BINARY KIND SLOT SECONDS hidden|visible [--pref=...]
KIND is a name in page.html. SLOT keeps the ports of runs at the same time apart.
Q adds to the query of the page, such as "&ms=250&cc=max-age%3D3600".
"""
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request

binary, kind, slot, seconds, mode = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
options = sys.argv[6:]
here = os.path.dirname(os.path.abspath(__file__))
home = tempfile.mkdtemp(prefix="memory-")
log = os.path.join(home, "visibility")
env = {key: value for key, value in os.environ.items() if not key.lower().endswith("_proxy")}
env["HOME"] = home
port, web = 7100 + slot, 8100 + slot
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def webdriver(method, path, data=None):
    body = json.dumps(data or {}).encode() if method == "POST" else None
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", method=method, data=body,
                                     headers={"Content-Type": "application/json"})
    return json.load(opener.open(request, timeout=60))["value"]


def memory():
    """The resident memory of each process of the browser."""
    lines = subprocess.check_output(["ps", "-A", "-o", "pid=,pgid=,rss="], text=True).splitlines()
    rows = (map(int, line.split()) for line in lines)
    return {pid: rss // 1024 for pid, group, rss in rows if group == browser.pid}


server = subprocess.Popen([sys.executable, os.path.join(here, "server.py"), str(web), log])
browser = subprocess.Popen([binary, "--headless", f"--webdriver={port}", *options, "about:blank"], env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
try:
    time.sleep(3)
    session = "/session/" + webdriver("POST", "/session", {"capabilities": {}})["sessionId"]
    before = set(memory())
    webdriver("POST", session + "/url", {"url": f"http://127.0.0.1:{web}/page?kind={kind}{os.environ.get('Q', '')}"})
    time.sleep(1)
    page = set(memory()) - before
    if mode == "hidden":
        tab = webdriver("POST", session + "/window/new", {"type": "tab"})["handle"]
        webdriver("POST", session + "/window", {"handle": tab})
    start, rows = time.time(), []
    while time.time() - start < seconds:
        now = memory()
        rows.append((now.get(browser.pid, 0), sum(now.get(pid, 0) for pid in page)))
        time.sleep(max(3, seconds / 15))
    print(kind, mode, *options)
    print("  page:", *(row[1] for row in rows))
    print("  main:", *(row[0] for row in rows))
    if os.path.exists(log):
        with open(log) as file:
            print("  the page last said it was", file.read().split()[-1])
finally:
    os.killpg(browser.pid, signal.SIGKILL)
    server.kill()
