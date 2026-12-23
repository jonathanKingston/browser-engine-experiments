"""Check the numbered Acid3 tests twice on one pinned Servo build."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile

from replay_servo import verify
from servo_score import PINS, source_pins
from setup import ROOT, check_wpt, git

NUMBERED = "/acid/acid3/numbered-tests.html"
VISUAL = "/acid/acid3/test.html"
REFERENCE = "/acid/acid3/reference.sub.html"


def read_report(report, stage, host):
    info = report["run_info"]
    if (info["product"], info["browser_version"], info["revision"]) != (
            "servo", stage, PINS["wpt"]):
        raise ValueError("Wrong product, stage or WPT revision")
    if (info["os"], info["processor"]) != host or info["debug"] is not False or not info["os_version"]:
        raise ValueError("Expected a release report from this platform")
    start, end = report["time_start"], report["time_end"]
    if not isinstance(start, int) or not isinstance(end, int) or start >= end:
        raise ValueError("Invalid run interval")

    rows = {row["test"]: row for row in report["results"]}
    if len(report["results"]) != 2 or set(rows) != {NUMBERED, VISUAL}:
        raise ValueError("Expected exactly the numbered and visual Acid3 results")
    numbered = rows[NUMBERED]
    tests = numbered["subtests"]
    names = [f"Test {i}" for i in range(100)]
    statuses = {test["name"]: test["status"] for test in tests}
    if numbered["status"] != "OK" or len(tests) != len(names) or set(statuses) != set(names):
        raise ValueError("Expected a complete harness with Test 0 through Test 99 exactly once")
    failed = [i for i, name in enumerate(names) if statuses[name] != "PASS"]
    visual = rows[VISUAL]
    if visual["status"] not in ("PASS", "FAIL"):
        raise ValueError("Visual comparison did not finish")
    return {
        "platform": {key: info[key] for key in ("os", "processor", "os_version", "debug")},
        "start": start, "end": end,
        "numbered_passed": len(names) - len(failed), "failed": failed,
        "visual": visual["status"], "screenshots": visual.get("screenshots", {}),
    }


def confirmed(runs):
    if len(runs) != 2 or runs[0]["end"] > runs[1]["start"]:
        raise ValueError("Expected two distinct sequential invocations")
    if runs[0]["platform"] != runs[1]["platform"]:
        raise ValueError("Platform changed between invocations")
    return all(not row["failed"] for row in runs)


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_sources(out, stage, wpt):
    for name, pin in source_pins()[stage].items():
        repo = out / name
        tree = git(repo, "rev-parse", pin + "^{tree}") if stage == "base" else pin
        try:
            verify(repo, PINS[name], tree)
        except ValueError as exc:
            raise ValueError(f"{exc}. Use a separate replay at {stage} if this one advanced.") from exc
    check_wpt(wpt, PINS["wpt"], full=True)
    for url in (NUMBERED, VISUAL, REFERENCE):
        path = url.removeprefix("/")
        expected = git(wpt, "rev-parse", PINS["wpt"] + ":" + path)
        if git(wpt, "hash-object", "--no-filters", path) != expected:
            raise ValueError(f"Changed WPT file {path}")


def run(out, stage, wpt, evidence):
    host_os = {"Darwin": "mac", "Linux": "linux"}.get(platform.system())
    if not host_os:
        raise ValueError("Run the pair on Linux or macOS")
    machine = platform.machine()
    host = host_os, "aarch64" if machine == "arm64" else machine
    engine = out / "servo"
    binary = engine / "target/release" / stage
    python = engine / ".venv/bin/python"
    if evidence.is_relative_to(out) or evidence.is_relative_to(wpt):
        raise ValueError("Keep evidence outside both checkouts")
    check_sources(out, stage, wpt)
    digest = sha256(binary)
    evidence.mkdir(parents=True)
    urls = evidence / "urls.txt"
    urls.write_text("".join(url.removeprefix("/") + "\n" for url in (NUMBERED, VISUAL)))
    # wptrunner discovers its revision after servo_wpt.py changes directory into Servo.
    env = dict(os.environ, GIT_DIR=git(wpt, "rev-parse", "--absolute-git-dir"),
               GIT_WORK_TREE=str(wpt), PYTHONDONTWRITEBYTECODE="1")
    runs = []
    # Build one fresh URL manifest. Each runner launches Servo with temporary storage.
    with tempfile.TemporaryDirectory(dir=evidence) as tmp:
        (Path(tmp) / "servo").symlink_to(engine, target_is_directory=True)
        for label in ("first", "second"):
            report = evidence / (label + ".json")
            if sha256(binary) != digest:
                raise ValueError("Binary changed before invocation")
            with report.with_suffix(".log").open("xb") as log:
                subprocess.run([python, ROOT / "scripts/servo_wpt.py", "--out", tmp, "--wpt", wpt,
                                "--stage", stage, "--urls", urls, "--report", report,
                                "--raw-log", report.with_suffix(".raw.log"),
                                "--processes", "2"], env=env, stdout=log, stderr=subprocess.STDOUT,
                               check=True)
            if sha256(binary) != digest:
                raise ValueError("Binary changed during invocation")
            check_sources(out, stage, wpt)
            report.with_suffix(".sha256").write_text(f"{digest}  {stage}\n")
            raw = report.read_bytes()
            row = read_report(json.loads(raw), stage, host)
            row["report_sha256"] = hashlib.sha256(raw).hexdigest()
            runs.append(row)
            print(label, row["platform"], f'{row["numbered_passed"]}/100', "visual", row["visual"])
    result = {"wpt": PINS["wpt"], "stage": stage, "sources": source_pins()[stage],
              "binary_sha256": digest, "numbered_confirmed": confirmed(runs), "runs": runs}
    (evidence / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    if not result["numbered_confirmed"]:
        raise SystemExit("Numbered tests did not all pass twice")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="existing replay_servo.py output")
    parser.add_argument("--stage", choices=source_pins(), required=True)
    parser.add_argument("--wpt", type=Path, required=True, help="clean full WPT checkout")
    parser.add_argument("--evidence", type=Path, required=True, help="new directory for both reports")
    args = parser.parse_args()
    try:
        run(args.out.resolve(), args.stage, args.wpt.resolve(), args.evidence.resolve())
    except (KeyError, TypeError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Acid3 pair could not be confirmed. {exc}\n")


if __name__ == "__main__":
    main()
