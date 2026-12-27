"""Time Speedometer 3 suites in several headless Servo builds, step by step.

Prints the median ms of each step, and the ratios to the first build. The builds take turns.
With --perf it also records a profile of the last build, and saves the times of the steps beside it."""
import argparse
import functools
import http.server
import json
import os
from pathlib import Path
import random
import signal
import statistics
import subprocess
import tempfile
import threading
import time

# Sends the results back once the page shows a score.
REPORT = b"""<script>const poll = setInterval(() => {
const metrics = globalThis.benchmarkClient && benchmarkClient.metrics;
if (!metrics || !metrics.Score || !document.getElementById('result-number').textContent) return;
clearInterval(poll);
const values = Object.fromEntries(Object.entries(metrics).map(([name, metric]) => [name, metric.values]));
const measures = performance.getEntriesByType('measure').map(
    entry => [entry.name, performance.timeOrigin + entry.startTime, entry.duration]);
fetch('/done', {method: 'POST', body: JSON.stringify({values, measures})});
}, 300)</script>"""


def serve(root):
    results, done = [], threading.Event()

    class Handler(http.server.SimpleHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".mjs": "text/javascript"}

        def log_message(self, *args):
            pass

        def do_POST(self):
            results.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(204)
            self.end_headers()
            done.set()

        def do_GET(self):
            if not self.path.startswith("/?"):
                return super().do_GET()
            page = (root / "index.html").read_bytes().replace(b"</body>", REPORT + b"</body>")
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(page)))
            self.end_headers()
            self.wfile.write(page)

    http.server.ThreadingHTTPServer.handle_error = lambda *args: None
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=root))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server.server_port, results, done


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--speedometer", type=Path, required=True, help="checkout of WebKit/Speedometer")
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--iterations", type=int, default=5)
    parser.add_argument("--suites", required=True, help="names from Speedometer, separated by commas")
    parser.add_argument("--perf", type=Path, help="record a profile here, for one round of one build")
    parser.add_argument("--perf-binary", default="perf")
    parser.add_argument("builds", nargs="+", metavar="NAME=BINARY")
    args = parser.parse_args()
    builds = [build.split("=", 1) for build in args.builds]
    if args.perf and (len(builds) != 1 or args.rounds != 1):
        parser.error("--perf needs --rounds 1 and one build")
    port, results, done = serve(args.speedometer.resolve())
    url = (f"http://127.0.0.1:{port}/?startAutomatically=true&iterationCount={args.iterations}"
           f"&suites={args.suites}")
    times = {}
    for number in range(args.rounds):
        order = builds[:]
        random.Random(number).shuffle(order)
        for name, binary in order:
            results.clear()
            done.clear()
            record = [args.perf_binary, "record", "-q", "-k", "mono", "-F", "999", "--call-graph", "fp",
                      "-o", str(args.perf)] if args.perf else []
            with tempfile.TemporaryFile() as log:
                process = subprocess.Popen(
                    [*record, binary, "--headless", "--window-size=1024x768", "--temporary-storage",
                     "--enable-experimental-web-platform-features", url],
                    stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
                done.wait(300)
                # perf needs an interrupt to finish its file.
                os.killpg(process.pid, signal.SIGINT if args.perf else signal.SIGKILL)
                process.wait()
            if not results:
                print(f"round {number}: {name} gave no result in 300 s")
                continue
            if args.perf:
                offset = time.time() - time.clock_gettime(time.CLOCK_MONOTONIC)
                windows = [[step, start / 1000 - offset, (start + duration) / 1000 - offset]
                           for step, start, duration in results[0]["measures"]]
                Path(f"{args.perf}.windows").write_text(json.dumps(windows))
            for step, values in results[0]["values"].items():
                if not step.startswith("Iteration-") and step.count("/") < 2:
                    times.setdefault(step, {}).setdefault(name, []).append(statistics.median(values))
    names = [name for name, _ in builds]
    print(f"{'':62}" + "".join(f"{name:>12}" for name in names))
    for step, found in times.items():
        medians = [statistics.median(found[name]) if name in found else float("nan") for name in names]
        ratios = "".join(f"  {value / medians[0]:5.3f}" for value in medians[1:] if medians[0])
        print(f"{step:62}" + "".join(f"{value:12.1f}" for value in medians) + ratios)


if __name__ == "__main__":
    main()
