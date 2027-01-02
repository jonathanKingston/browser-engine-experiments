"""Capture each SVG label mutation state and compare with a freshly laid-out page."""
import argparse
import base64
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlencode

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("svg_label_probe", HERE / "run.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
pixels, temporary_alias = probe.pixels, probe.temporary_alias


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--repo", type=Path, default=probe.default_repo())
    parser.add_argument("--cases", help="comma-separated subset")
    parser.add_argument("--control", type=Path, help="previous gallery output to compare build pixels/geometry")
    args = parser.parse_args()
    sys.path.insert(0, str(args.repo.resolve() / "scripts"))
    import servo_browser
    from replay_servo import process_flags
    servo_browser.WINDOW = (600, 200)
    args.out.mkdir(parents=True, exist_ok=False)
    binary = args.binary.resolve()
    for directory in ("tmp", "cache", "config", "data"):
        (args.out / directory).mkdir()
    env = {"TMPDIR": str((args.out / "tmp").resolve()), "XDG_CACHE_HOME": str((args.out / "cache").resolve()),
           "XDG_CONFIG_HOME": str((args.out / "config").resolve()), "XDG_DATA_HOME": str((args.out / "data").resolve())}
    flags = [*process_flags(binary, True), "--device-pixel-ratio=1", "--pref=layout_svg_direct_drawing_enabled=true"]
    old = json.loads((args.control / "gallery.json").read_text()) if args.control else None
    old_rows = {(row["case"], row["state"]): row for row in old["cases"]} if old else {}
    result = {"binary": str(binary), "sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
              "runner_sha256": probe.digest(Path(__file__)), "helpers_sha256": probe.digest(HERE / "run.py"),
              "fixture_sha256": hashlib.sha256((HERE / "gallery.html").read_bytes()).hexdigest(), "cases": []}
    def save():
        (args.out / "gallery.json").write_text(json.dumps(result, indent=2) + "\n")
    with temporary_alias(args.out / "tmp") as short_tmp, open("/private/tmp/skim-perf-native-work.lock", "a") as lock:
        env["TMPDIR"] = str(short_tmp)
        print("Waiting for native lock: SVG correctness gallery", flush=True)
        fcntl.flock(lock, fcntl.LOCK_EX)
        with servo_browser.Browser(binary, args=flags, log=args.out / "browser.log", env=env) as browser:
            def visit(name, fresh=0):
                url = (HERE / "gallery.html").as_uri() + "?" + urlencode({"case": name, "fresh": fresh})
                browser.call("POST", "/url", {"url": url})
                if not browser.run("return window.ready === true"):
                    raise RuntimeError(f"Fixture not ready: {name}")
            def capture(name):
                png = base64.b64decode(browser.call("GET", "/screenshot"))
                (args.out / name).write_bytes(png)
                return png
            visit("attribute-fill")
            cases = args.cases.split(",") if args.cases else browser.run("return galleryCases")
            for name in cases:
                visit(name)
                capture(name + "-initial.png")
                states = []
                for state in (1, 2):
                    browser.run("return applyThrough(arguments[0])", state)
                    updated = capture(f"{name}-{state}-updated.png")
                    geometry = browser.run("return galleryState()")
                    states.append((state, updated, geometry))
                for state, updated, geometry in states:
                    browser.call("POST", "/url", {"url": "about:blank"})
                    visit(name, state)
                    fresh = capture(f"{name}-{state}-fresh.png")
                    fresh_geometry = browser.run("return galleryState()")
                    row = {"case": name, "state": state, "incremental_vs_fresh": pixels(updated, fresh),
                           "geometry_equal": geometry == fresh_geometry, "geometry": geometry, "fresh_geometry": fresh_geometry}
                    if args.control:
                        row["control_pixels"] = pixels((args.control / f"{name}-{state}-updated.png").read_bytes(), updated)
                        row["control_geometry_equal"] = old_rows[(name, state)]["geometry"] == geometry
                    result["cases"].append(row)
                    save()
                    print(json.dumps({k: v for k, v in row.items() if "geometry" not in k or isinstance(v, bool)}), flush=True)
        fcntl.flock(lock, fcntl.LOCK_UN)
    save()


if __name__ == "__main__":
    main()
