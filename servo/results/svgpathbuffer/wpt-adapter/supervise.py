"""Collect native process evidence outside the browser's file-write sandbox."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
PYTHON = "$BASELINE/sources/servo/.venv/bin/python"


def sample():
    shown = subprocess.check_output(["/bin/ps", "-axww", "-o", "pid=,ppid=,command="], text=True)
    prefixes = tuple(str(ROOT / "servo/target/release" / name) + " "
                     for name in ("blankframecanvas", "svgpathbuffer"))
    # Retain only the two binaries being tested, never other applications' arguments.
    lines = [line for line in shown.splitlines()
             if len(line.split(None, 2)) == 3 and line.split(None, 2)[2].startswith(prefixes)]
    temporary = ROOT / "process-snapshot.tmp"
    temporary.write_text(json.dumps({"time": time.time(), "lines": lines}) + "\n")
    temporary.replace(ROOT / "process-snapshot.json")


if __name__ == "__main__":
    stage, label = sys.argv[1:3]
    if stage not in ("blankframecanvas", "svgpathbuffer") or Path(label).name != label:
        raise ValueError("Unexpected stage or report label")
    environment = dict(os.environ, TMPDIR="$SHORT_TMP", PYTHONDONTWRITEBYTECODE="1")
    sample()
    with (ROOT / (label + ".runner.log")).open("w") as log:
        process = subprocess.Popen(["sandbox-exec", "-f", str(ROOT / "sandbox.sb"), PYTHON,
                                    "-B", str(ROOT / "run_stage.py"), *sys.argv[1:]],
                                   cwd=ROOT, env=environment, stdout=log, stderr=subprocess.STDOUT)
        while process.poll() is None:
            sample()
            time.sleep(0.2)
    sys.exit(process.returncode)
