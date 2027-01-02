"""Exercise the isolated startup path on a reviewed, locally built executable."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import uuid


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=Path)
    parser.add_argument("--reviewed-binary-sha256", required=True)
    parser.add_argument("--manager-only", action="store_true",
                        help="Check pre-spawn cancellation without launching JS or a WebView")
    args = parser.parse_args()
    command = "--check-owner-manager" if args.manager_only else "--check-owned-startup"
    binary = args.binary.resolve(strict=True)
    require(digest(binary) == args.reviewed_binary_sha256, "unexpected executable")
    fixture = binary.parents[2] / "components/servo/worker-owner"
    require(digest(fixture / "manifest.json") ==
            "d29d0fe189b0a723cbc077b06dc2045f8eb798786534188026b3b000a7a8d09e", "manifest")
    require(digest(fixture / "echo.js") ==
            "f4c04b5f7b516913e3de9f580e20ca9c8e5d7253a53bb968a4b0159594f3201c", "script")

    def run(mode=None, conflict=None, extra=()):
        with tempfile.TemporaryDirectory() as home:
            env = {"HOME": home, "TMPDIR": home, "PATH": os.defpath}
            if mode:
                env["SERVO_TEST_WORKER_OWNER"] = mode
            if conflict:
                env[conflict] = "1"
            result = subprocess.run(
                [binary, command, *extra], env=env, cwd=home,
                capture_output=True, text=True, timeout=15, stdin=subprocess.DEVNULL)
        lines = result.stderr.splitlines()
        if mode != "reviewed" or conflict or extra:
            require(result.returncode == 2 and lines == ["OWNED_START refused"], "gate")
            return
        if args.manager_only:
            require(result.returncode == 0 and not result.stdout and lines == [
                "OWNER_MANAGER denied=unapproved,revoked,stale,disabled removed=true",
                "OWNER_MANAGER authorized=cancelled-before-spawn channels=closed",
            ], "manager cancellation")
            return lines
        require(result.returncode == 0 and len(lines) == 3, f"startup exit {result.returncode}")
        require(lines[-1] == "OWNED_START refused revoked stale disabled", "held starts")
        boots = []
        for line in lines[:2]:
            match = re.fullmatch(r"OWNED_START joined generation=1 boot=([0-9a-f-]{36})", line)
            require(match and uuid.UUID(match[1]).version == 4, "execution")
            boots.append(match[1])
        return boots

    run()
    run("off")
    run("reviewed", extra=("--extra",))
    for key in ("SERVO_TEST_ECHO_PORT", "SERVO_TEST_FIXTURE_ROUTE", "SERVO_TEST_PINNED_PACKAGE"):
        run("reviewed", conflict=key)
    runs = [run("reviewed") for _ in range(3)]
    if args.manager_only:
        print(json.dumps(dict(sha256=args.reviewed_binary_sha256, gate_refusals=6,
                              cancellations=len(runs), checks=runs[0])))
        return
    require(len({boot for pair in runs for boot in pair}) == 6, "repeated execution")
    print(json.dumps(dict(sha256=args.reviewed_binary_sha256, gate_refusals=6,
                          generation=1, joined=runs, denied=["revoked", "stale", "disabled"])))


if __name__ == "__main__":
    main()
