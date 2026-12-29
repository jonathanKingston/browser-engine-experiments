"""Isolated adapter for the unchanged project WPT runner and custom label builds.

prepare clones a private WPT checkout and applies the pinned h2flow harness.
run registers the measured source trees in a private runtime pins snapshot,
then invokes servo_wpt.main without changing repository scripts or score files.
"""
import argparse
from collections import Counter
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import sys
import tempfile

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[1]


def owned(path):
    path = path.resolve()
    path.relative_to(WORKSPACE)
    return path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def link(path, target):
    target = target.resolve()
    if path.is_symlink():
        if path.resolve() != target:
            raise ValueError(f"Unexpected alias at {path}")
    elif path.exists():
        raise ValueError(f"Unexpected file at {path}")
    else:
        path.symlink_to(target, target_is_directory=target.is_dir())


def prepare(args):
    out, repo, replay = map(owned, (args.out, args.repo, args.replay))
    out.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(repo / "scripts"))
    from replay_servo_harness import prepare as prepare_harness, manifest
    prepare_harness(out / "wpt", source=args.source.resolve(), name="h2flow")
    for name in ("tmp", "cache", "config", "data", "meta", "servo", "series"):
        (out / name).mkdir()
    for name in (".git", "python", "resources"):
        link(out / "servo" / name, replay / "servo" / name)
    (out / "servo/target/release").mkdir(parents=True)
    (out / "urls.txt").write_bytes((HERE / "wpt-controls.txt").read_bytes())
    pins = json.loads(args.pins.read_text())
    if pins["wpt"] != manifest("h2flow")["wpt"]:
        raise ValueError("Baseline and harness WPT pins differ")
    write(out / "series/pins.json", pins)
    if args.manifest:
        shutil.copy2(args.manifest, out / "meta/MANIFEST.json")
    base = args.port_base
    ports = {"http": [base, base + 1], "http-local": [base + 2], "http-public": [base + 3],
             "https": [base + 4, base + 5], "https-local": [base + 6], "https-public": [base + 7],
             "ws": [base + 8], "wss": [base + 9], "h2": [base + 10],
             "webtransport-h3": [base + 11], "websocket-h3": [base + 12],
             "websocket-h3-https": [base + 12], "dns": [base + 13]}
    write(out / "wpt/config.json", {"ports": ports})
    short = Path("/private/tmp/skim-label-wpt-" + hashlib.sha256(str(out).encode()).hexdigest()[:8])
    link(short, out / "tmp")
    write(out / "adapter.json", {"repo": str(repo), "replay": str(replay), "short_tmp": str(short),
                                 "harness": manifest("h2flow"), "ports": ports,
                                 "baseline_pins_sha256": digest(args.pins),
                                 "urls_sha256": digest(out / "urls.txt"),
                                 "copied_manifest_sha256": digest(args.manifest) if args.manifest else None})
    print(f"Prepared private WPT harness at {out}")


def register(out, config, stage, build_path):
    if not stage.startswith("labels-") or not stage.endswith("-optimized") or Path(stage).name != stage:
        raise ValueError("Use a custom stage like labels-before-optimized")
    build = json.loads(build_path.read_text())
    binary = owned(Path(build["binary"]))
    if not build["optimized"] or digest(binary) != build["sha256"]:
        raise ValueError("Build identity does not match optimized binary")
    if build["media"] != "dummy" or build["webrtc"] != "libwebrtc":
        raise ValueError("Expected dummy media/libwebrtc, matching the parent baseline")
    link(out / "servo/target/release" / stage, binary)
    pins = json.loads((out / "series/pins.json").read_text())
    entry = {"name": stage, "trees": build["trees"], "files": {}}
    existing = [p for p in pins["patches"] if p["name"] == stage]
    if existing and existing != [entry]:
        raise ValueError("Stage already records different source trees")
    if not existing:
        pins["patches"].append(entry)
        write(out / "series/pins.json", pins)
    write(out / (stage + ".identity.json"), {**build, "stage": stage, "build_record_sha256": digest(build_path),
                                             "harness": config["harness"], "urls_sha256": digest(out / "urls.txt")})
    return pins


def run(args):
    out = owned(args.out)
    config = json.loads((out / "adapter.json").read_text())
    if Path(args.label).name != args.label:
        raise ValueError("Report label must be a filename")
    pins = register(out, config, args.stage, args.build)
    sys.path.insert(0, str(Path(config["repo"]) / "scripts"))
    import servo_score
    servo_score.PINS.clear()
    servo_score.PINS.update(pins)
    short = Path(config["short_tmp"])
    if not short.is_symlink() or short.resolve() != out / "tmp":
        raise ValueError("Missing private short temporary-path alias")
    tempfile.tempdir = str(short)
    os.environ.update(TMPDIR=str(short), XDG_CACHE_HOME=str(out / "cache"),
                      XDG_CONFIG_HOME=str(out / "config"), XDG_DATA_HOME=str(out / "data"),
                      PYTHONDONTWRITEBYTECODE="1")
    with open("/private/tmp/skim-perf-native-work.lock", "a") as lock:
        print("Waiting for native lock: " + args.stage, flush=True)
        fcntl.flock(lock, fcntl.LOCK_EX)
        for port in sorted({v for values in config["ports"].values() for v in values}):
            for kind in (socket.SOCK_STREAM, socket.SOCK_DGRAM):
                with socket.socket(socket.AF_INET, kind) as sock:
                    if kind == socket.SOCK_STREAM:
                        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                    sock.bind(("127.0.0.1", port))
        sys.argv[1:] = ["--out", str(out), "--wpt", str(out / "wpt"), "--harness", "h2flow",
                        "--series", str(out / "series"), "--stage", args.stage, "--urls", str(out / "urls.txt"),
                        "--processes", "2", "--process-mode", "process-per-site",
                        "--report", str(out / (args.label + ".json")),
                        "--raw-log", str(out / (args.label + ".raw.jsonl"))]
        import servo_wpt
        status = servo_wpt.main()
        fcntl.flock(lock, fcntl.LOCK_UN)
        return status


def compare(args):
    out = owned(args.out)
    config = json.loads((out / "adapter.json").read_text())
    sys.path.insert(0, str(Path(config["repo"]) / "scripts"))
    import servo_score
    servo_score.PINS.clear()
    servo_score.PINS.update(json.loads((out / "series/pins.json").read_text()))
    from servo_results import read, save_pair
    from parity import changes
    expected = {url.lstrip("/") for url in (out / "urls.txt").read_text().splitlines()}
    results = []
    for label in (args.before, args.after):
        path = out / (label + ".json")
        report = json.loads(path.read_text())
        stage = report["run_info"]["browser_version"]
        rows, platform = read([path], stage, "process-per-site")
        if set(rows) != expected:
            raise ValueError(f"Missing/extra URLs in {path}")
        failures = [{"url": url, "status": row[0], "assertions": row[1]} for url, row in rows.items() if row[0] != "PASS"]
        results.append((path, stage, rows, platform, {"pages": dict(Counter(row[0] for row in rows.values())),
                        "assertions": dict(Counter(sub[1] for row in rows.values() for sub in row[1])),
                        "failures": failures, "report_sha256": digest(path)}))
    a, b = results
    if a[3] != b[3]:
        raise ValueError("Different effective settings")
    diff = list(changes(a[2], b[2]))
    write(out / "comparison.json", {"before": a[4], "after": b[4], "platform": a[3], "differences": diff})
    write(out / "focused-pair.json", save_pair(a[0], b[0], [a[1], b[1]]))
    print(json.dumps({"before": a[4]["pages"], "after": b[4]["pages"], "differences": diff}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("prepare")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--repo", type=Path, default=HERE.parent / "repo")
    p.add_argument("--replay", type=Path, default=HERE.parent / "replay")
    p.add_argument("--source", type=Path, required=True, help="read-only local full WPT clone")
    p.add_argument("--pins", type=Path, default=HERE.parent / "baseline-pins.json")
    p.add_argument("--manifest", type=Path, help="optional manifest from the identical pinned harness")
    p.add_argument("--port-base", type=int, default=45120)
    p = commands.add_parser("run")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--stage", required=True)
    p.add_argument("--build", type=Path, required=True)
    p.add_argument("--label", required=True)
    p = commands.add_parser("compare")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--before", default="before")
    p.add_argument("--after", default="after")
    args = parser.parse_args()
    return {"prepare": prepare, "run": run, "compare": compare}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
