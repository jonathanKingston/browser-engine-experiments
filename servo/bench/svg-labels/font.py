"""Check a late local FontFace after SVG recolor against a font-first fresh page."""
import argparse
import base64
import fcntl
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("svg_label_probe", HERE / "run.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
digest, pixels, temporary_alias = probe.digest, probe.pixels, probe.temporary_alias


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--repo", type=Path, default=probe.default_repo())
    parser.add_argument("--identity", type=Path, required=True)
    parser.add_argument("--control", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.repo.resolve() / "scripts"))
    import servo_browser
    from replay_servo import process_flags
    servo_browser.WINDOW = (600, 200)
    binary = args.binary.resolve()
    args.out.mkdir(parents=True, exist_ok=False)
    for name in ("tmp", "cache", "config", "data"):
        (args.out / name).mkdir()
    font = HERE / "fonts/Ahem.ttf"
    source = json.loads((HERE / "fonts/source.json").read_text())
    if digest(font) != source["font_sha256"]:
        raise ValueError("Local font differs from recorded pinned source")
    encoded = base64.b64encode(font.read_bytes()).decode("ascii")
    result = {"binary": str(binary), "binary_sha256": digest(binary), "sources": json.loads(args.identity.read_text()),
              "helpers_sha256": digest(HERE / "run.py"),
              "font": source, "page_sha256": digest(HERE / "font.html"), "runner_sha256": digest(Path(__file__)),
              "states": []}
    old = json.loads((args.control / "font.json").read_text()) if args.control else None
    if old and (old["font"]["font_sha256"] != source["font_sha256"] or old["page_sha256"] != result["page_sha256"]):
        raise ValueError("Control used different font/fixture")
    env = {"XDG_CACHE_HOME": str((args.out / "cache").resolve()),
           "XDG_CONFIG_HOME": str((args.out / "config").resolve()),
           "XDG_DATA_HOME": str((args.out / "data").resolve())}
    flags = [*process_flags(binary, True), "--device-pixel-ratio=1", "--pref=layout_svg_direct_drawing_enabled=true"]
    with temporary_alias(args.out / "tmp") as short_tmp, open("/private/tmp/skim-perf-native-work.lock", "a") as lock:
        env["TMPDIR"] = str(short_tmp)
        print("Waiting for native lock: late SVG font control", flush=True)
        fcntl.flock(lock, fcntl.LOCK_EX)
        with servo_browser.Browser(binary, args=flags, log=args.out / "browser.log", env=env) as browser:
            def visit(fresh=False):
                browser.call("POST", "/url", {"url": (HERE / "font.html").as_uri() + ("?fresh=1" if fresh else "")})
                if not browser.run("return window.ready === true"):
                    raise RuntimeError("Font fixture did not initialize")
            def capture(name):
                png = base64.b64decode(browser.call("GET", "/screenshot"))
                (args.out / (name + ".png")).write_bytes(png)
                return png
            def install(color=None):
                value = browser.call("POST", "/execute/async", {"args": [encoded, color], "script": """
                    const done = arguments[arguments.length - 1];
                    const timer = setTimeout(() => done({error: "font load timeout"}), 10000);
                    installProbeFont(arguments[0], arguments[1]).then(
                        value => { clearTimeout(timer); done({value}); },
                        error => { clearTimeout(timer); done({error: String(error)}); });
                    """}, timeout=20)
                if "error" in value or value["value"]["status"] != "loaded":
                    raise RuntimeError("Local FontFace did not load: " + json.dumps(value))
            visit()
            capture("initial-fallback-blue")
            browser.run("recolor(arguments[0]); return true", "#bb3322")
            fallback = capture("recolored-fallback-red")
            install()
            states = []
            for name, color in (("red", "#bb3322"), ("green", "#22aa55")):
                if name == "green":
                    browser.run("recolor(arguments[0]); return true", color)
                updated = capture("loaded-" + name)
                geometry = browser.run("return fontProbeState()")
                states.append((name, color, updated, geometry))
            result["fallback_to_loaded"] = pixels(fallback, states[0][2])
            for name, color, updated, geometry in states:
                browser.call("POST", "/url", {"url": "about:blank"})
                visit(True)
                install(color)
                fresh = capture("fresh-" + name)
                fresh_geometry = browser.run("return fontProbeState()")
                row = {"state": name, "incremental_vs_fresh": pixels(updated, fresh),
                       "geometry_equal": geometry == fresh_geometry, "geometry": geometry, "fresh_geometry": fresh_geometry}
                if args.control:
                    old_row = next(r for r in old["states"] if r["state"] == name)
                    row["control_pixels"] = pixels((args.control / ("loaded-" + name + ".png")).read_bytes(), updated)
                    row["control_geometry_equal"] = old_row["geometry"] == geometry
                result["states"].append(row)
        fcntl.flock(lock, fcntl.LOCK_UN)
    result["font_changed_pixels"] = result["fallback_to_loaded"].get("changed_pixels", 0) > 0
    (args.out / "font.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    if not result["font_changed_pixels"]:
        raise SystemExit("Font arrived but did not alter pixels; this run does not prove font invalidation")


if __name__ == "__main__":
    main()
