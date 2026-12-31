"""Use the unchanged project WPT runner with an isolated pending-series snapshot."""
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
WORK = ROOT.parent / "work"
sys.path.insert(0, str(WORK / "scripts"))
import servo_score

servo_score.PINS.clear()
servo_score.PINS.update(json.loads((ROOT / "series/pins.json").read_text()))


def main():
    stage = sys.argv[1]
    label = sys.argv[2] if len(sys.argv) > 2 else stage
    urls = Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else ROOT / "urls.txt"
    if stage not in ("blankframecanvas", "svgpathbuffer"):
        raise ValueError(stage)
    for name in ("tmp", "cache", "config", "data"):
        (ROOT / name).mkdir(exist_ok=True)
    short_tmp = Path("$SHORT_TMP")
    if not short_tmp.is_symlink() or short_tmp.resolve() != ROOT / "tmp":
        raise ValueError("Missing short temporary-path alias")
    tempfile.tempdir = str(short_tmp)
    os.environ.update(TMPDIR=str(short_tmp), XDG_CACHE_HOME=str(ROOT / "cache"),
                      XDG_CONFIG_HOME=str(ROOT / "config"), XDG_DATA_HOME=str(ROOT / "data"),
                      PYTHONDONTWRITEBYTECODE="1")
    ports = json.loads((ROOT / "wpt/config.json").read_text())["ports"]
    for port in sorted({port for values in ports.values() for port in values}):
        for kind in (socket.SOCK_STREAM, socket.SOCK_DGRAM):
            with socket.socket(socket.AF_INET, kind) as sock:
                if kind == socket.SOCK_STREAM:
                    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.bind(("127.0.0.1", port))
    sys.argv[1:] = ["--out", str(ROOT), "--wpt", str(ROOT / "wpt"),
                    "--harness", "h2flow", "--series", str(ROOT / "series"),
                    "--stage", stage, "--urls", str(urls), "--processes", "2",
                    "--process-mode", "process-per-site", "--report", str(ROOT / (label + ".json")),
                    "--raw-log", str(ROOT / (label + ".raw.jsonl"))]
    import servo_wpt

    def observed_processes(binary):
        # The native supervisor can run macOS's setuid ps; the write-restricted
        # runner cannot. Keep the project's original per-runner PID checks.
        sample = json.loads((ROOT / "process-snapshot.json").read_text())
        if time.time() - sample["time"] > 3:
            raise RuntimeError("Stale native process sample")
        browsers = {}
        children = []
        for line in sample["lines"]:
            fields = line.split(None, 2)
            if len(fields) != 3 or not fields[2].startswith(f"{binary} "):
                continue
            pid, parent, command = fields
            arguments = command[len(str(binary)):].split()
            if parent == str(os.getpid()) and any(arg.startswith("--webdriver=") for arg in arguments):
                browsers[pid] = tuple(arg for arg in arguments if arg in ("--single-process", "--multiprocess", "-M"))
            elif "--content-process" in arguments:
                children.append(parent)
        return set(browsers.values()), sum(parent in browsers for parent in children)

    servo_wpt.browser_processes = observed_processes
    return servo_wpt.main()


if __name__ == "__main__":
    sys.exit(main())
