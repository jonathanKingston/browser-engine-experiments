"""Compare decoration lines that skip ink in two builds after changes from script.

This loads skip-ink-changes.html four times for its named cases and for each seed: in both
builds, with a frame painted after every change and with all changes made before the first frame.
The four screenshots should be the same. A page whose screenshots differ is loaded again, several
times each way, and is then one of these:

- `unstable`: every way gives the same set of pictures.
- `stale in both`: the builds agree with each other both ways, but painting after every change
  ends with another picture than painting once. The second build did not cause that.
- `different`: the builds disagree. Only this and a page that fails make the exit status 1.

Run it from the repository root:

    python3 servo/bench/skip-ink-changes.py --before OLD --after NEW --out .runs/skip-ink-changes

Add `--scale 2` for two device pixels per CSS pixel, and `--pref NAME=VALUE` for a preference.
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


def load(binary, url, image, extra):
    """Return what one page printed and a digest of its screenshot."""
    image.unlink(missing_ok=True)
    command = [binary, "--headless", "--window-size=1024x768", "--temporary-storage",
               "--enable-experimental-web-platform-features", *extra, "--exit", "--output", image, url]
    try:
        log = subprocess.run(command, capture_output=True, timeout=90).stdout.decode(errors="replace")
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
    parser.add_argument("--repeats", type=int, default=4, help="loads each way of a page that differs")
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--scale", help="device pixels per CSS pixel")
    parser.add_argument("--pref", action="append", default=[], metavar="NAME=VALUE")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    extra = [f"--pref={pref}" for pref in args.pref]
    if args.scale:
        extra.append(f"--device-pixel-ratio={args.scale}")
    builds = {"before": args.before.resolve(), "after": args.after.resolve()}
    ways = {f"{build}{suffix}": (path, query) for build, path in builds.items()
            for suffix, query in (("", ""), (".fresh", "fresh"))}
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=Path(__file__).parent))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}/skip-ink-changes.html"

    def compare(seed):
        name = "cases" if seed is None else f"seed-{seed}"
        query = "" if seed is None else f"seed={seed}"

        def one(way, suffix="png"):
            path, mode = ways[way]
            return load(path, f"{base}?{'&'.join(filter(None, [query, mode]))}", args.out / f"{name}.{way}.{suffix}", extra)

        seen = {way: [one(way)] for way in ways}
        if any(not picture or text in ("timed out", "no result") for [(text, picture)] in seen.values()):
            return name, "failed", seen
        if len({rows[0][1] for rows in seen.values()}) == 1:
            for way in ways:
                (args.out / f"{name}.{way}.png").unlink()
            return name, "same", seen
        for way in ways:
            for _ in range(args.repeats):
                seen[way].append(one(way, "again.png"))
            (args.out / f"{name}.{way}.again.png").unlink(missing_ok=True)
        sets = {way: frozenset(picture for _, picture in rows) for way, rows in seen.items()}
        if len(set(sets.values())) == 1:
            return name, "unstable", seen
        agree = all(sets[f"before{suffix}"] == sets[f"after{suffix}"] for suffix in ("", ".fresh"))
        return name, "stale in both" if agree else "different", seen

    totals = {"same": 0, "unstable": 0, "stale in both": 0, "different": 0, "failed": 0}
    with ThreadPoolExecutor(args.jobs) as pool:
        for name, verdict, seen in pool.map(compare, [None, *range(args.start, args.start + args.count)]):
            totals[verdict] += 1
            if verdict != "same":
                print(f"{name}: {verdict}", flush=True)
            if verdict in ("different", "failed"):
                for way, rows in seen.items():
                    print(f"  {way}: {rows[0][0]}; pictures {sorted({(picture or 'none')[:8] for _, picture in rows})}")
    print(totals)
    server.shutdown()
    return 1 if totals["different"] or totals["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
