"""Measure the five production library apps on one replay of the current series."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile

import replay_servo
from servo_score import DATA, PINS
from setup import ROOT, git

LIBRARIES = DATA / "libraries"
SAVED = LIBRARIES / "series.json"

# Use the harness's own list. Avoid shadowing scripts/run.py.
sys.path.insert(0, str(LIBRARIES))
from steps import ALL, STEPS  # noqa: E402
sys.path.pop(0)


def summary(report):
    """Missing steps stay unmeasured. Only the first failure triggers two more tries."""
    expected = {app: {s["name"] for s in STEPS if app in s["libraries"]} for app in ALL}
    measured = {app: {} for app in ALL}
    build = None
    if report is not None:
        build = report["build"]
        if (not all(re.fullmatch("[0-9a-f]{40}", s) for s in
                    (build["commit"], build["tree"], build["pin"], build["trees"]["servo"]))
                or not re.fullmatch("[0-9a-f]{64}", build["sha256"])):
            raise ValueError("Expected full Git IDs and a binary SHA-256")
        for app, step, tries, failures in report["steps"]:
            if app not in expected or step not in expected[app] or step in measured[app]:
                raise ValueError(f"Unknown or duplicate library step: {app} {step}")
            if (type(tries) is not int or type(failures) is not int or
                    (tries, failures) not in ((1, 0), (3, 1), (3, 2), (3, 3))):
                raise ValueError(f"Unexpected tries or failures: {app} {step}")
            measured[app][step] = failures
    rows = []
    for app, steps in measured.items():
        rows.append({"name": "jQuery" if app == "jquery" else app.capitalize(),
                     "total": len(expected[app]), "missing": len(expected[app]) - len(steps),
                     "passed": sum(n == 0 for n in steps.values()),
                     "failed": [name for name, n in steps.items() if n == 3],
                     "flaky": {name: n for name, n in steps.items() if 0 < n < 3},
                     "svg": steps.get("svg-geometry")})
    current = (build is not None and build["pin"] == PINS["servo"]
               and build["trees"] == PINS["patches"][-1]["trees"])
    return {"build": build, "current": current, "apps": rows}


def load():
    return summary(json.loads(SAVED.read_text()) if SAVED.exists() else None)


def digest(path):
    with path.open("rb") as stream:
        sha = hashlib.sha256()
        for part in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(part)
        return sha.hexdigest()


def run(out, jobs):
    """Build from verified trees and capture one run.py invocation, never a union of runs."""
    out.mkdir(parents=True, exist_ok=True)
    git(ROOT, "diff", "--exit-code", "HEAD", "--", "servo/pins.json", "servo/patches",
        "scripts/replay_servo.py", "servo/libraries", ":(exclude)servo/libraries/series.json")
    commit, tree = git(ROOT, "log", "-1", "--format=%H %T").split()
    subprocess.run(["node", LIBRARIES / "build.mjs", "--install", *ALL], check=True)
    stage = replay_servo.prepare(out)
    replay_servo.build(out, stage, jobs, webrtc="rtc")
    binary = out / "servo/target/release" / replay_servo.binary_name(stage, "rtc")
    checksum = digest(binary)
    raw = out / "library-steps.json"
    # Even with --temporary-storage, Servo reads and creates its configuration under HOME.
    with tempfile.TemporaryDirectory(dir=out) as home:
        subprocess.run([sys.executable, LIBRARIES / "run.py", "--browser", f"servo={binary}",
                        "--apps", *ALL, "--repeat", "3", "--out", raw],
                       check=True, env=dict(os.environ, HOME=home))
    if digest(binary) != checksum:
        raise ValueError("Servo changed during the library run")
    steps = json.loads(raw.read_text())["servo"]
    if any("could not start:" in (row["reason"] or "") for row in steps):
        raise ValueError(f"Browser startup failed. See {raw}")
    report = {"build": {"date": datetime.now(timezone.utc).date().isoformat(),
                        "commit": commit, "tree": tree, "pin": PINS["servo"],
                        "stage": stage, "number": len(PINS["patches"]),
                        "trees": PINS["patches"][-1]["trees"], "sha256": checksum,
                        "platform": f"{platform.system()} {platform.machine()}"},
              "steps": [[r["app"], r["step"], r["tries"], r["failures"]] for r in steps]}
    if any(row["missing"] for row in summary(report)["apps"]):
        raise ValueError(f"Incomplete library run. See {raw}")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="dedicated replay and build directory")
    parser.add_argument("--jobs", type=int, default=4, help="build jobs")
    parser.add_argument("--save", action="store_true", help="replace the dashboard's saved run")
    args = parser.parse_args()
    report = run(args.out.resolve(), args.jobs)
    # One line per step makes changed outcomes visible in review.
    rows = ",\n".join("  " + json.dumps(row) for row in report["steps"])
    path = SAVED if args.save else args.out / SAVED.name
    path.write_text('{"build": ' + json.dumps(report["build"], indent=1) + ',\n "steps": [\n' + rows + '\n ]\n}\n')
    print(path)


if __name__ == "__main__":
    main()
