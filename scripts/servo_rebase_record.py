"""Archive the old Servo series and install a complete, tested one in a clean checkout."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from replay_servo import CRATES, locked_crate
from servo_score import DATA, PINS, REBASES, full_revision, source_pins
from setup import ROOT, git


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_series(pins):
    """Keep every stage in place, including those whose last patch upstream now has."""
    if (not re.fullmatch("[0-9a-f]{40}", pins["servo"]) or
            pins["servo"] in {PINS["servo"], *(item["from"] for item in REBASES)}):
        raise ValueError("Expected a new Servo revision")
    expected = {**PINS, "servo": pins["servo"], "stylo": pins["stylo"], "patches": pins["patches"]}
    # Each moved crate needs both a new source revision and the lock entry checked by
    # the survey. Keep all other overrides, including ones from earlier rebases.
    patched = {name for stage in PINS["patches"] for name in stage["files"]}
    for name in patched & CRATES.keys():
        if pins.get(name) == PINS.get(name):
            continue
        crate = pins.get("crates", {}).get(name, {})
        old = locked_crate(name, PINS)
        if (name not in PINS or not re.fullmatch("[0-9a-f]{40}", pins.get(name, "")) or
                crate.keys() != {"version", "checksum"} or
                not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:[-+][0-9A-Za-z.+-]+)?", crate["version"]) or
                not re.fullmatch("[0-9a-f]{64}", crate["checksum"]) or
                crate["version"] == old.version or crate["checksum"] == old.checksum):
            raise ValueError(f"Invalid crate update for {name}")
        expected[name] = pins[name]
        expected["crates"] = {**expected.get("crates", {}), name: crate}
    if len(pins["patches"]) != len(PINS["patches"]) or pins != expected:
        raise ValueError("Incomplete series or unrelated pin changes")
    for before, after in zip(PINS["patches"], pins["patches"]):
        if (after != {**before, "trees": after["trees"], "files": after["files"]} or
                after["files"].items() - before["files"].items()):
            raise ValueError(f"Changed stage order, patch names or evidence at {before['name']}")


def archive(base, directory, new):
    """The commit holds the patch bytes. Keep their digests with the measured trees."""
    directory.mkdir()
    shutil.copyfile(DATA / "pins.json", directory / "pins.json")
    files = {file: {"sha256": digest(DATA / file)}
             for stage in PINS["patches"] for file in stage["files"].values()}
    index = {"pins_sha256": digest(directory / "pins.json"), "patches": files, "commit": base}
    (directory / "index.json").write_text(json.dumps(index, indent=1) + "\n")
    old = PINS["servo"]
    (directory / "README.md").write_text(
        f"# The series on Servo {old[:10]}\n\n"
        f"Before [the move to `{new[:10]}`](../../notes/rebase-{new[:10]}.md), "
        f"`{base}` held the patches listed in [the digest index](index.json). "
        "Replay checks them against [the archived pins](pins.json).\n\n"
        f"```sh\npython3 scripts/replay_servo.py --pin {old} --out .runs/servo-old\n```\n")
    return files


def record(series, report, notes, base):
    """Run once in a disposable checkout of the experiments commit used for the comparison."""
    if git(ROOT, "rev-parse", "HEAD") != base or git(ROOT, "status", "--porcelain", "--", "servo"):
        raise ValueError("Expected the clean Servo series from the comparison's base commit")
    pins = json.loads((series / "pins.json").read_text())
    check_series(pins)
    old, new = PINS["servo"], pins["servo"]
    last = pins["patches"][-1]["name"]
    compressed = report.read_bytes()
    raw = gzip.decompress(compressed)
    data = json.loads(raw)
    suite = "affected" + new[:10]
    sources = [source_pins(p)[stage] for p in (PINS, pins) for stage in ("base", last)]
    if (data["wpt"] != pins["wpt"] or data["sources"] != sources or
            data["suites"].keys() != {suite} or len(data["suites"][suite]) != 4 or
            not data["suites"][suite][0]):
        raise ValueError("Missing comparison or wrong sources for the rebased series")

    snapshot = "history/" + old[:10]
    filename = f"rebase-{new[:10]}.json.gz"
    note = f"notes/rebase-{new[:10]}.md"
    runs = json.loads((DATA / "results/full/runs.json").read_text())
    stages = dict.fromkeys(run["stage"] for run in runs)
    platform = data["platform"]
    system = {"mac": "macOS", "linux": "Linux"}.get(platform["os"], platform["os"])
    files = archive(base, DATA / snapshot, new)
    entry = {
        "from": old, "to": new, "archive": snapshot,
        "archive_sha256": digest(DATA / snapshot / "index.json"),
        "through": last, "comparison": last,
        "full_runs": [stage for stage in stages if full_revision(stage) == old],
        "report": filename, "report_sha256": hashlib.sha256(raw).hexdigest(),
        "platform": f"{system} {platform['processor']}",
        "suites": {suite: "Affected pages"},
        "notes": [f"See the [rebase notes](../{note})."],
    }
    with (DATA / "results" / filename).open("xb") as stream:
        stream.write(compressed)
    table = f"../results/progress.md#focused-rebase-comparison-{old[:10]}--{new[:10]}"
    with (DATA / note).open("x") as stream:
        stream.write(f"# The move to Servo {new[:10]}\n\n"
                     f"The [four builds]({table}) "
                     f"compare Servo `{old[:10]}` and `{new[:10]}` through `{last}` "
                     f"at WPT `{pins['wpt'][:10]}`.\n")
        if notes.strip():
            stream.write("\n" + notes.strip() + "\n")
    (DATA / "rebases.json").write_text(json.dumps([*REBASES, entry], indent=2) + "\n")
    for stage in pins["patches"]:
        for file in stage["files"].values():
            if digest(series / file) != files.pop(file)["sha256"]:
                shutil.copyfile(series / file, DATA / file)
    for dropped in files:
        (DATA / dropped).unlink()
    shutil.copyfile(series / "pins.json", DATA / "pins.json")
    readme = DATA / "README.md"
    link = "[current replay revision](https://github.com/servo/servo/tree/"
    readme.write_text(readme.read_text().replace(link + old, link + new))

    # Both readers load pins at import. Check archived sources and regenerate the tables
    # in fresh processes, before the caller can commit anything.
    for script in ("servo_score.py", "servo_results.py"):
        subprocess.run([sys.executable, "scripts/" + script], cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--series", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--notes", type=Path)
    parser.add_argument("--base", required=True, help="experiments commit that holds the old patches")
    args = parser.parse_args()
    record(args.series, args.report, args.notes.read_text() if args.notes else "", args.base)


if __name__ == "__main__":
    main()
