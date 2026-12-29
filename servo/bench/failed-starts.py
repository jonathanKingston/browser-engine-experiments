"""Make the processes of new pages fail as they start, and check that the browser still loads pages after that."""
import argparse
import http.server
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import tempfile
import threading
import time

FRAMES = 200
# Each frame is on another site, so it has a process of its own.
OUTER = """<!doctype html><body>outer<script>
let count = 0;
setInterval(() => {
  document.querySelector("iframe")?.remove();
  const frame = document.createElement("iframe");
  const url = `http://s${count}.localhost:PORT/inner`;
  // A redirect to another site moves the navigation to another process later.
  frame.src = count++ % 2 ? url : `/to?${url}`;
  document.body.append(frame);
  // The first of these workers starts while processes fail. The others should work again.
  if (count > 7) {
    new SharedWorker(`/worker?shared${count}`);
    navigator.serviceWorker.register(`/worker?service${count}`, {scope: `/${count}/`}).catch(error => fetch(`/error?${error}`));
  }
}, 700);
</script>"""


class Handler(http.server.BaseHTTPRequestHandler):
    scripts = []
    workers = {"shared": [], "service": []}

    def do_GET(self):
        # The script of a frame only runs in its process, but the browser can fetch the page before that.
        if self.path == "/ran":
            Handler.scripts.append(time.monotonic())
        if self.path.startswith("/to?"):
            self.send_response(302)
            self.send_header("Location", self.path[4:])
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        for kind, times in Handler.workers.items():
            if self.path == f"/{kind}":
                times.append(time.monotonic())
        page = OUTER if self.path == "/" else '<!doctype html><script>fetch("/ran")</script>'
        content_type = "text/html"
        if self.path.startswith("/worker?"):
            content_type = "text/javascript"
            page = 'fetch(location.search.startsWith("?shared") ? "/shared" : "/service")'
        body = page.replace("PORT", str(self.server.server_port)).encode()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


def children(pid):
    found = set()
    for task in Path(f"/proc/{pid}/task").iterdir():
        try:
            found.update(map(int, (task / "children").read_text().split()))
        except OSError:
            pass  # This thread has ended.
    return found


def ran_since(start):
    return sum(when > start for when in Handler.scripts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("how", choices=["none", "missing", "exits", "killed"],
                        help="nothing fails, the program is gone, ends at once, or is killed within a few milliseconds, every other time")
    parser.add_argument("--seconds", type=int, default=5)
    args = parser.parse_args()
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory(dir=args.binary.parent) as directory:
        directory = Path(directory)
        hosts = directory / "hosts"
        hosts.write_text("".join(f"127.0.0.1 {name}.localhost\n"
                                 for name in ["outer", *(f"s{i}" for i in range(FRAMES))]))
        env = {key: value for key, value in os.environ.items() if "proxy" not in key.lower()}
        env["HOST_FILE"] = str(hosts)
        env["RUST_LOG"] = "warn"
        program = directory / "browser"
        os.link(args.binary, program)
        log = directory / "log"
        with log.open("wb") as output:
            browser = subprocess.Popen(
                [program, "--headless", "--pref=dom_serviceworker_enabled", "--pref=dom_indexeddb_enabled",
                 f"http://127.0.0.1:{server.server_port}/"],
                stdout=output, stderr=output, env=env, start_new_session=True)
        try:
            time.sleep(4)
            before = ran_since(0)
            failing = time.monotonic()
            kills = started = 0
            # Linux names the program of a running process like this once its file is gone.
            renamed = directory / "browser (deleted)"
            if args.how == "killed":
                known = children(browser.pid)
                while time.monotonic() < failing + args.seconds and browser.poll() is None:
                    for child in children(browser.pid) - known:
                        known.add(child)
                        started += 1
                        # The next one is for the crash page.
                        if started % 2:
                            os.kill(child, signal.SIGKILL)
                            kills += 1
                    time.sleep(0.001)
            elif args.how == "none":
                time.sleep(args.seconds)
            else:
                program.unlink()
                if args.how == "exits":
                    shutil.copy("/bin/false", renamed)
                time.sleep(args.seconds)
                renamed.unlink(missing_ok=True)
                os.link(args.binary, renamed)
            during = ran_since(failing)
            working = time.monotonic()
            time.sleep(6)
            after = ran_since(working + 1)
            alive = browser.poll() is None
            workers = {kind: sum(when > working for when in times) for kind, times in Handler.workers.items()}
        finally:
            if browser.poll() is None:
                os.killpg(browser.pid, signal.SIGKILL)
            browser.wait()
        text = log.read_text(errors="replace")
        print(f"{'goes on' if alive and after else 'STOPPED' if alive else 'ENDED'}: {before} frames ran before, "
              f"{during} during and {after} after the failing starts. "
              f"{len(re.findall('replacement pipeline for crash page', text))} crash pages, {text.count('crash page crashed')} of them failed, {kills} kills. "
              f"Workers after: {workers}.")
        for line in text.splitlines():
            if "panic_hook]" in line:
                print(line[:200])
        return not (alive and after)


if __name__ == "__main__":
    raise SystemExit(main())
