"""Replay the first-letter, embedded image and counter candidates after Blitz 0020."""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess

from compare import SAVED, read_report
from replay_interop import PATCHES, apply, filter_runner, prepare, status_digest
from run import runner_quarantine
from setup import PINS, ROOT, WPT, cached, check_wpt, git

RESULTS = SAVED / "coverage"


def regressions():
    with (RESULTS / "changes.csv").open() as stream:
        return sorted(row["test"] for row in csv.DictReader(stream)
                      if row["instance"] == "0" and row["before"] == "PASS" and row["after"] != "PASS")


def stages(engine, manifest="stages.csv"):
    with (RESULTS / manifest).open() as stream:
        for row in csv.DictReader(stream):
            if row["stylo_patch"]:
                stylo = engine.parent / "stylo"
                git(stylo, "add", "style/properties/longhands.toml",
                    "style/properties/helpers/animated_properties.mako.rs",
                    "style/device/servo.rs", "style/counter_style/mod.rs")
                apply(stylo, ROOT / "stylo/patches" / row["stylo_patch"])
            if row["patch"]:
                apply(engine, PATCHES / row["patch"])
            if git(engine, "write-tree") != row["tree"]:
                raise ValueError(f'Unexpected tree at {row["stage"]}')
            yield row


def runner(out, engine, meta):
    """Build the staged engine and check exact filtered or full WPT results."""
    wpt = check_wpt(cached("wpt-full", WPT, PINS["wpt"]), PINS["wpt"], full=True)
    target = Path(os.environ.get("CARGO_TARGET_DIR", out / "target")).resolve()
    env = dict(os.environ, WPT_DIR=str(wpt), RAYON_NUM_THREADS="8", CARGO_TARGET_DIR=str(target),
               CARGO_PROFILE_RELEASE_OPT_LEVEL="1", CARGO_PROFILE_RELEASE_CODEGEN_UNITS="64",
               CARGO_PROFILE_RELEASE_INCREMENTAL="true", RUST_LOG="warn,xml5ever=error")
    env.pop("BLITZ_TEST_URLS", None)

    def run(name, expected, selection=None, paths=None):
        with filter_runner(engine) if selection else runner_quarantine(engine, meta):
            subprocess.run(["cargo", "--config", out / "stylo.toml", "build", "--release",
                            "--locked", "-p", "wpt", "--no-default-features", "--features", "cpu"],
                           cwd=engine, env=env, check=True)
        runner_env = dict(env, BLITZ_TEST_URLS=str(selection)) if selection else env
        with (out / f"{name}.log").open("w") as log:
            subprocess.run([target / "release/wpt", "--renderer", meta["renderer"],
                            *(paths or ["full", "--verbose"])],
                           cwd=engine, env=runner_env, stdout=log, stderr=subprocess.STDOUT, check=True)
        report = out / f"{name}.json"
        shutil.copyfile(engine / "wpt/output/wptreport.json", report)
        rows = read_report(report, meta["blitz"], meta["wpt"])
        print(name, sum(row[0] == "PASS" for row in rows.values()), "/", len(rows), flush=True)
        if status_digest(rows) != expected:
            raise ValueError(f"Results changed at {name}. Inspect {report}")
        return rows

    return run


def replay(out, focused, full, fixes, full_fixes=False):
    meta = json.loads((RESULTS / "run.json").read_text())
    # Share the historical table patches, 0020 tree and isolated Stylo override.
    engine = prepare(out)
    if focused or full or fixes or full_fixes:
        run = runner(out, engine, meta)

    for row in stages(engine):
        print(row["stage"], row["tree"], flush=True)
        if focused:
            run(row["stage"], row["digest"], RESULTS / "paths.txt")
    if full:
        run("full", meta["digest"])
    if fixes:
        # The saved full report and focused digests end before these fixes.
        paths = regressions()
        if not paths:
            raise ValueError("No regressions found")
        failed = {path: ("FAIL", []) for path in paths}
        run("before", status_digest(failed), paths=paths)
    for row in stages(engine, "fixes.csv"):
        print(row["stage"], row["tree"], flush=True)
        if fixes:
            run(row["stage"], row["digest"], paths=paths)
    if fixes:
        images = engine / "wpt/output"
        for path in paths:
            test = (images / (path + "-test.png")).read_bytes()
            reference = (images / (path + "-ref.png")).read_bytes()
            if test != reference:
                raise ValueError(f"Different rendered images for {path}")
    if full_fixes:
        with (SAVED / "parity/runs.csv").open() as stream:
            expected = next(row for row in csv.DictReader(stream) if row["stage"] == "fixes")
        if git(engine, "write-tree") != expected["tree"]:
            raise ValueError("Unexpected tree after coverage fixes")
        run("full-fixes", expected["digest"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new work directory")
    parser.add_argument("--focused", action="store_true", help="replay the original focused survey")
    parser.add_argument("--full", action="store_true", help="reproduce the original full survey before fixes")
    parser.add_argument("--full-fixes", action="store_true", help="run the full suite after all fixes")
    parser.add_argument("--regressions", action="store_true",
                        help="run only the five lost URLs before and after each follow-up patch")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True)
    replay(out, args.focused, args.full, args.regressions, args.full_fixes)


if __name__ == "__main__":
    main()
