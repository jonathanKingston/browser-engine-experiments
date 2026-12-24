"""Compare inline SVG in two builds after changes from script.

This loads svg-changes.html in both builds, first its named cases and then one page of random
changes for each seed. The measurements that script made and the final screenshot must match.
A page that differs is loaded again, several times in each build. If the builds then share a
result, the page is unstable rather than different. Seeds 1, 10 and 33 are: stage 1605 gives two
pictures for each, even without `svgserializelate`. Run it from the repository root:

    python3 servo/bench/svg-changes.py --before OLD --after NEW --out .runs/svg-changes
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import subprocess
import sys
import threading


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def load(binary, url, image):
    """Return what one page printed and a digest of its screenshot."""
    image.unlink(missing_ok=True)
    command = [binary, "--headless", "--window-size=1024x768", "--temporary-storage",
               "--enable-experimental-web-platform-features", "--exit", "--output", image, url]
    try:
        log = subprocess.run(command, capture_output=True, timeout=40).stdout.decode(errors="replace")
    except subprocess.TimeoutExpired:
        return "timed out", None
    found = re.search(r"RESULT (.*)", log)
    return found[1] if found else "no result", hashlib.sha256(image.read_bytes()).hexdigest() if image.exists() else None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--start", type=int, default=1, help="first seed")
    parser.add_argument("--count", type=int, default=50, help="number of seeds")
    parser.add_argument("--repeats", type=int, default=10, help="loads per build of a page that differs")
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    builds = {"before": args.before.resolve(), "after": args.after.resolve()}
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=Path(__file__).parent))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/svg-changes.html"

    def compare(seed):
        name = "cases" if seed is None else f"seed-{seed}"
        url = base if seed is None else f"{base}?seed={seed}"
        seen = {build: [load(path, url, args.out / f"{name}.{build}.png")] for build, path in builds.items()}
        if any(not picture or text in ("timed out", "no result") for [(text, picture)] in seen.values()):
            return name, "failed", seen
        if seen["before"] == seen["after"]:
            for build in builds:
                (args.out / f"{name}.{build}.png").unlink()
            return name, "same", seen
        for build, path in builds.items():
            for _ in range(args.repeats):
                seen[build].append(load(path, url, args.out / f"{name}.{build}.again.png"))
            (args.out / f"{name}.{build}.again.png").unlink(missing_ok=True)
        return name, "unstable" if set(seen["before"]) & set(seen["after"]) else "different", seen

    totals = {"same": 0, "unstable": 0, "different": 0, "failed": 0}
    with ThreadPoolExecutor(args.jobs) as pool:
        for name, verdict, seen in pool.map(compare, [None, *range(args.start, args.start + args.count)]):
            totals[verdict] += 1
            if verdict != "same":
                texts, pictures = (len({r[i] for rows in seen.values() for r in rows}) for i in (0, 1))
                print(f"{name}: {verdict}, {texts} sets of measurements, {pictures} pictures", flush=True)
            if verdict in ("different", "failed"):
                for build, rows in seen.items():
                    print(f"  {build}: {rows[0][0]}")
    print(totals)
    server.shutdown()
    return 1 if totals["different"] or totals["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
