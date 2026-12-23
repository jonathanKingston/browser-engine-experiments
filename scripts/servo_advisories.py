"""Count the RustSec advisories for the crates in Servo's Cargo.lock, with and without the series.

The lock file is Servo's at the pin. For the newest stage, the changes that the series makes to it are
applied in order. Nothing is built. This needs cargo-audit, GitHub and the crates.io index:

    cargo install cargo-audit --locked --root .runs/tools
    python3 scripts/servo_advisories.py --cargo-audit .runs/tools/bin/cargo-audit --save

C and C++ code inside a crate counts only if RustSec has an advisory for that crate.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import tempfile
import urllib.request

from servo_score import DATA, PINS, RESULTS

SAVED = RESULTS / "advisories.json"
RAW = "https://raw.githubusercontent.com/servo/servo"
FILES = ("Cargo.lock", "deny.toml")
BUILDS = ("base", "patched")


def prepare(out):
    """Write both files at the pin to `base`, and as the newest stage has them to `patched`."""
    for build in BUILDS:
        (out / build).mkdir()
    for name in FILES:
        with urllib.request.urlopen(f"{RAW}/{PINS['servo']}/{name}", timeout=60) as response:
            raw = response.read()
        for build in BUILDS:
            (out / build / name).write_bytes(raw)
    headers = [f"diff --git a/{name} b/{name}\n".encode() for name in FILES]
    for stage in PINS["patches"]:
        patch = DATA / stage["files"].get("servo", "")
        if patch.is_file() and any(header in patch.read_bytes() for header in headers):
            subprocess.run(["git", "apply", *(f"--include={name}" for name in FILES), patch],
                           cwd=out / "patched", check=True)


def reasons(deny):
    """Read the advisories that Servo's deny.toml ignores, with the comment above each one."""
    [block] = re.findall(r"^ignore = \[\n(.*?)^\]", deny, re.M | re.S)
    found, comment = {}, []
    for line in map(str.strip, block.splitlines()):
        if line.startswith("#"):
            comment.append(line[1:].strip())
        elif line:
            found[line.strip('",')] = " ".join(comment)
            comment = []
    return found


def audit(tool, lock, database):
    """Return cargo-audit's report and the severity it prints for each advisory."""
    command = [tool, "audit", "--color", "never", "--file", lock, "--db", database]
    texts = []
    for option in ("--json",), ("--no-fetch",):
        result = subprocess.run([*command, *option], capture_output=True, text=True)
        # Exit code 1 means that it found vulnerabilities. A crate it cannot look up is only logged.
        if result.returncode not in (0, 1) or "couldn't check" in result.stderr or not result.stdout:
            raise ValueError(f"cargo-audit failed: {result.stderr}")
        texts.append(result.stdout)
    severities = re.findall(r"^ID: +(\S+)\n(?:URL: .*\n)?Severity: +(.+)$", texts[1], re.M)
    return json.loads(texts[0]), dict(severities)


def rows(report, severities, ignored):
    """Keep one row per advisory and crate version. A yanked crate has no advisory."""
    found = [("vulnerability", item) for item in report["vulnerabilities"]["list"]]
    found += [(kind, item) for kind, items in report["warnings"].items() for item in items]
    for kind, item in found:
        name = (item["advisory"] or {}).get("id")
        yield {"kind": kind, "id": name, "crate": item["package"]["name"], "version": item["package"]["version"],
               "severity": severities.get(name), "fixed": (item["versions"] or {}).get("patched", []),
               "ignored": ignored.get(name)}


def collect(tool, out):
    prepare(out)
    data = {"servo": PINS["servo"], "stage": PINS["patches"][-1]["name"],
            "tool": subprocess.check_output([tool, "--version"], text=True).strip(), "crates": {}, "found": []}
    for build in BUILDS:
        folder = out / build
        report, severities = audit(tool, folder / "Cargo.lock", out / "database")
        database = {key: report["database"][key] for key in ("last-commit", "last-updated", "advisory-count")}
        if data.setdefault("database", database) != database:
            raise ValueError("The advisory database changed between the two builds")
        data["crates"][build] = report["lockfile"]["dependency-count"]
        for row in rows(report, severities, reasons((folder / "deny.toml").read_text())):
            same = next((old for old in data["found"] if {**old, "builds": None} == {**row, "builds": None}), None)
            if same:
                same["builds"].append(build)
            else:
                data["found"].append({**row, "builds": [build]})
    return data


def counts(data):
    """Count each kind in both builds. Only a vulnerability is a security advisory."""
    found = {build: Counter(row["kind"] for row in data["found"] if build in row["builds"]) for build in BUILDS}
    kinds = ["vulnerability", "unsound", "unmaintained", "yanked"]
    kinds += sorted(set().union(*found.values()) - set(kinds))
    return {kind: {build: found[build][kind] for build in BUILDS} for kind in kinds}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cargo-audit", type=lambda path: Path(path).resolve(),
                        help="count again with this binary instead of reading the saved result")
    parser.add_argument("--save", action="store_true", help="replace the saved result")
    args = parser.parse_args()
    if args.save and not args.cargo_audit:
        parser.error("--save needs --cargo-audit")
    if args.cargo_audit:
        with tempfile.TemporaryDirectory() as out:
            data = collect(args.cargo_audit, Path(out))
        if args.save:
            SAVED.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    else:
        data = json.loads(SAVED.read_text())
    print("Servo", data["servo"][:10], "through", data["stage"], "with advisories up to",
          data["database"]["last-updated"])
    for kind, row in counts(data).items():
        print(f"{kind}: {row['patched']} (unpatched {row['base']})")
    for row in data["found"]:
        print(" ", row["kind"], row["id"] or "-", row["crate"], row["version"], row["severity"] or "",
              "fixed in " + ", ".join(row["fixed"]) if row["fixed"] else "",
              "" if row["ignored"] is None else "ignored by Servo")


if __name__ == "__main__":
    main()
