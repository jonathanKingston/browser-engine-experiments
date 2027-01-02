"""Focused SVG preparation probe. Requires repo scripts/servo_browser.py and Pillow.

The advisory lock covers one browser launch/run, releasing between cases. This
records setter and synchronous-flush JS timings, existing svg-direct/svg-raster
timings, and host time through a completed WebDriver screenshot. The last metric
includes IPC and screenshot capture/encoding; it is not presentation latency.
"""
import argparse
import base64
from contextlib import contextmanager
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlencode

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent


def default_repo():
    for root in HERE.parents:
        if (root / "scripts/servo_browser.py").is_file() and (root / "servo/pins.json").is_file():
            return root
    return HERE.parent / "repo"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@contextmanager
def temporary_alias(path):
    """Keep browser IPC socket names short while storing data in this output."""
    target = path.resolve()
    alias = Path("/private/tmp/skim-label-" + hashlib.sha256(str(target).encode()).hexdigest()[:12])
    if alias.is_symlink():
        if alias.resolve() != target:
            raise ValueError(f"Unexpected temporary alias: {alias}")
    elif alias.exists():
        raise ValueError(f"Unexpected temporary path: {alias}")
    else:
        alias.symlink_to(target, target_is_directory=True)
    try:
        yield alias
    finally:
        if alias.is_symlink() and alias.resolve() == target:
            alias.unlink()


def pixels(left, right):
    a, b = (Image.open(io.BytesIO(data)).convert("RGB") for data in (left, right))
    if a.size != b.size:
        return {"same_size": False}
    diff = ImageChops.difference(a, b)
    r, g, b = diff.split()
    hist = ImageChops.lighter(ImageChops.lighter(r, g), b).histogram()
    return {"same_size": True, "changed_pixels": sum(hist[1:]), "bounds": diff.getbbox()}


def preparation_lines(text):
    """Parse a completed log byte range; console messages have asynchronous delivery."""
    output = {"direct": [], "raster": []}
    for line in text.splitlines():
        match = re.search(r"svg-direct (.*?) elements=(\d+) images=(\d+) us=(\d+)", line)
        if match:
            output["direct"].append({"status": match[1], "elements": int(match[2]),
                                     "images": int(match[3]), "us": int(match[4])})
        match = re.search(r"svg-raster new=(\d+) images=(\d+) us=(\d+)", line)
        if match:
            output["raster"].append({"new": int(match[1]), "images": int(match[2]),
                                     "us": int(match[3])})
        match = re.search(r"svg-label-prep copies=(\d+) parses=(\d+)", line)
        if match:
            # Optional diagnostic builds only. Production builds do not emit these.
            output.setdefault("diagnostic_counts", []).append(
                {"copies": int(match[1]), "parses": int(match[2])})
    return output


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("binary", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--repo", type=Path, default=default_repo())
    p.add_argument("--n", default="0,1,10,100,1000")
    p.add_argument("--modes", default="unchanged,noop-fill,text-one,fill-one,transform-one")
    p.add_argument("--variant", choices=["ascii", "bidi", "nested"], default="ascii")
    p.add_argument("--kind", choices=["text", "rect"], default="text")
    p.add_argument("--repeats", type=int, default=7)
    p.add_argument("--rounds", type=int, default=3)
    p.add_argument("--identity", type=Path, help="JSON with exact source trees/build identity")
    p.add_argument("--single-process", action="store_true")
    args = p.parse_args()
    sys.path.insert(0, str(args.repo.resolve() / "scripts"))
    import servo_browser
    from replay_servo import process_flags
    servo_browser.WINDOW = (1000, 750)
    binary = args.binary.resolve()
    args.out.mkdir(parents=True, exist_ok=False)
    identity = {"binary": str(binary), "binary_sha256": digest(binary),
                "page_sha256": digest(HERE / "labels.html"), "runner_sha256": digest(Path(__file__)),
                "command": sys.argv, "sources": json.loads(args.identity.read_text()) if args.identity else None,
                "frame_metric": "Host elapsed through screenshot response, including WebDriver/capture overhead"}
    (args.out / "identity.json").write_text(json.dumps(identity, indent=2) + "\n")
    results = []
    cases = [(int(n), m) for n in args.n.split(",") for m in args.modes.split(",")]
    for round_number in range(args.rounds):
        for n, mode in cases[::1 if round_number % 2 == 0 else -1]:
            out = args.out / f"r{round_number + 1}-n{n}-{mode}"
            out.mkdir()
            for name in ("tmp", "cache", "config", "data"):
                (out / name).mkdir()
            query = {"n": n, "mode": mode, "kind": args.kind, "variant": args.variant}
            url = (HERE / "labels.html").as_uri() + "?" + urlencode(query)
            env = {"TMPDIR": str((out / "tmp").resolve()), "XDG_CACHE_HOME": str((out / "cache").resolve()),
                   "XDG_CONFIG_HOME": str((out / "config").resolve()), "XDG_DATA_HOME": str((out / "data").resolve())}
            flags = [*process_flags(binary, not args.single_process), "--device-pixel-ratio=1",
                     "--pref=layout_svg_direct_drawing_enabled=true",
                     "--pref=layout_svg_direct_drawing_log_enabled=true"]
            rows = []
            log_ranges = {}
            with temporary_alias(out / "tmp") as short_tmp, open("/private/tmp/skim-perf-native-work.lock", "a") as lock:
                env["TMPDIR"] = str(short_tmp)
                print(f"Waiting for native lock: {out.name}", flush=True)
                fcntl.flock(lock, fcntl.LOCK_EX)
                load = os.getloadavg()
                with servo_browser.Browser(binary, args=flags, log=out / "browser.log", env=env) as browser:
                    initial_start = (out / "browser.log").stat().st_size
                    browser.call("POST", "/url", {"url": url})
                    if not browser.run("return window.ready === true"):
                        raise RuntimeError("Fixture not ready")
                    browser.call("GET", "/screenshot")
                    log_ranges["initial"] = [initial_start, (out / "browser.log").stat().st_size]
                    browser.run("console.log('LABEL_INITIAL_END'); return true")
                    for warm in range(4):
                        browser.run("step(arguments[0]); return true", (warm + 1) % 2)
                        browser.call("GET", "/screenshot")
                    for sample in range(args.repeats):
                        state = (sample + 1) % 2
                        ident = f"sample-{sample}"
                        log_start = (out / "browser.log").stat().st_size
                        began = time.perf_counter()
                        row = browser.run("return sample(arguments[0], arguments[1])", state, ident)
                        response = browser.call("GET", "/screenshot")
                        ended = time.perf_counter()
                        log_ranges[ident] = [log_start, (out / "browser.log").stat().st_size]
                        browser.run("console.log('LABEL_END ' + arguments[0]); return true", ident)
                        row["host_to_screenshot_ms"] = (ended - began) * 1000
                        rows.append(row)
                        if sample == args.repeats - 1:
                            updated = base64.b64decode(response)
                    before = browser.run("return geometry()")
                    (out / "updated.png").write_bytes(updated)
                    browser.call("POST", "/url", {"url": "about:blank"})
                    fresh_query = {**query, "fresh": 1, "state": state}
                    browser.call("POST", "/url", {"url": (HERE / "labels.html").as_uri() + "?" + urlencode(fresh_query)})
                    fresh = base64.b64decode(browser.call("GET", "/screenshot"))
                    after = browser.run("return geometry()")
                    (out / "fresh.png").write_bytes(fresh)
                fcntl.flock(lock, fcntl.LOCK_UN)
            raw_log = (out / "browser.log").read_bytes()
            logs = {name: preparation_lines(raw_log[start:end].decode(errors="replace"))
                    for name, (start, end) in log_ranges.items()}
            for row in rows:
                row["preparation"] = logs[row["id"]]
            result = {"round": round_number + 1, "n": n, "mode": mode, "kind": args.kind,
                      "variant": args.variant, "load_before": load, "samples": rows,
                      "initial_preparation": logs["initial"], "log_byte_ranges": log_ranges,
                      "incremental_vs_fresh": pixels(updated, fresh), "geometry_equal": before == after,
                      "before_geometry": before, "fresh_geometry": after}
            (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")
            results.append(result)
            (args.out / "all.json").write_text(json.dumps({"identity": identity, "runs": results}, indent=2) + "\n")
            print(json.dumps({k: result[k] for k in ("round", "n", "mode", "incremental_vs_fresh", "geometry_equal")}), flush=True)


if __name__ == "__main__":
    main()
