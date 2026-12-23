"""Replay the scroll and image fixes or the subsequent focused crash checks."""
import argparse
from collections import defaultdict
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from compare import SAVED, label, outcomes, read_report
from run import runner_quarantine, stages
from setup import BLITZ, DATA, PINS, ROOT, WPT, cached, check_wpt, checkout, git

FULL = SAVED / "full"
RESULTS = FULL / "recovery"


def apply(repo, patch):
    git(repo, "apply", "--index", "--whitespace=error-all", patch)
    git(repo, "diff", "--cached", "--check")


def prepare(out):
    engine = out / "blitz"
    checkout(engine, cached("blitz", BLITZ, PINS["blitz"]), PINS["blitz"])
    if (engine / "wpt/WPT_COMMIT").read_text().strip() != PINS["wpt"]:
        raise ValueError("Unexpected WPT pin")
    # The default series supplies the sizing prerequisites and both table patches.
    list(stages(engine, tracked=False))
    with (SAVED / "candidates/stages.csv").open() as stream:
        for row in csv.DictReader(stream):
            if row["stage"] in ("upstream", "calc_size", "columns", "borders"):
                continue
            if row["stage"] == "stylo":
                stylo = out / "stylo"
                git(stylo, "add", "style/stylesheets/rule_parser.rs")
                apply(stylo, ROOT / "stylo/patches" / row["patch"])
            else:
                apply(engine, DATA / "patches" / row["patch"])
            if row["patch"].startswith("0020-"):
                return engine
    raise ValueError("Missing 0020 candidate")


def changes(before, after):
    """Compare individual URL variants and repeated assertions, including partial passes."""
    if before.keys() != after.keys():
        raise ValueError("WPT selection changed")
    for path in sorted(before):
        if before[path] == after[path]:
            continue
        old = dict(outcomes(path, before[path]))
        new = dict(outcomes(path, after[path]))
        if [key for key in new if key in old] != list(old):
            raise ValueError(f"Subtest list changed for {path}")
        for key in sorted(new):
            left, right = old.get(key, ""), new.get(key, "")
            if left != right:
                # A previously crashing harness can reach assertions and time out.
                reached_timeout = before[path][0] == "CRASH" and right == "TIMEOUT"
                if left == "PASS" or (right not in ("PASS", "FAIL") and not reached_timeout):
                    raise ValueError(f"{label(key)} {left} -> {right}")
                yield [key[0], key[1], str(key[2]), left, right]


def replay(out, full, crashes=False):
    engine = prepare(out)
    wpt = check_wpt(cached("wpt-full", WPT, PINS["wpt"]), PINS["wpt"], full=True)
    target = out / "target"
    env = dict(os.environ, WPT_DIR=str(wpt), CARGO_TARGET_DIR=str(target),
               RAYON_NUM_THREADS="8", CARGO_PROFILE_RELEASE_OPT_LEVEL="1",
               CARGO_PROFILE_RELEASE_INCREMENTAL="true", CARGO_PROFILE_RELEASE_CODEGEN_UNITS="64")

    def run(name, paths):
        with (out / (name + ".log")).open("w") as log:
            subprocess.run([target / "release/wpt", "--renderer", "vello-cpu", *paths, "--verbose"],
                           cwd=engine, env=env, check=True, stdout=log, stderr=subprocess.STDOUT)
        report = out / (name + ".json")
        shutil.copyfile(engine / "wpt/output/wptreport.json", report)
        return read_report(report, PINS["blitz"], PINS["wpt"])

    if crashes:
        # Rebuild the exact tree that produced the three recorded crashes.
        with (RESULTS / "stages.csv").open() as stream:
            for stage in csv.DictReader(stream):
                if stage["patch"]:
                    apply(engine, DATA / "patches/recovery" / stage["patch"])
        results = FULL / "crashes"
        base = "recovered"
        baseline_file = FULL / "recovered.json.gz"
        expected_file = results / "fixed.json.gz"
    else:
        results = RESULTS
        base = "0020"
        meta = json.loads((FULL / "run.json").read_text())
        baseline_file = FULL / meta["candidate_reports"][base]
        expected_file = FULL / "recovered.json.gz"
    baseline = read_report(baseline_file, PINS["blitz"], PINS["wpt"])
    paths = (results / "paths.txt").read_text().splitlines()
    actual = {p: baseline[p] for p in paths}
    expected_changes = defaultdict(list)
    with (results / "replay.csv").open() as stream:
        rows = csv.reader(stream)
        next(rows)
        for patch, *change in rows:
            expected_changes[patch].append(change)
    with (results / "stages.csv").open() as stream:
        for i, stage in enumerate(csv.DictReader(stream)):
            patch = stage["patch"]
            if patch:
                apply(engine, DATA / "patches" / results.name / patch)
            if git(engine, "write-tree") != stage["tree"]:
                raise ValueError(f"Unexpected tree at {patch or base}")
            with runner_quarantine(engine, {"suites": {"full": ["full"]}}):
                subprocess.run(["cargo", "build", "--release",
                                "--locked", "-p", "wpt", "--no-default-features", "--features", "cpu"],
                               cwd=engine, env=env, check=True)
            previous, actual = actual, run(f"step-{i}", paths)
            delta = list(changes(previous, actual))
            if delta != expected_changes[patch]:
                raise ValueError(f"Different from the saved changes at {patch or base}")
            print(patch or base, len(delta), "changed outcomes", flush=True)
    if full:
        listing = subprocess.check_output(
            [target / "release/wpt", "--renderer", "vello-cpu", "full", "--list"],
            cwd=engine, env=env, text=True,
        ).splitlines()[1:]
        selected = baseline.keys() | set((FULL / "omitted.txt").read_text().splitlines())
        if len(listing) != len(selected) or set(listing) != selected:
            raise ValueError("Full WPT selection changed")
        actual = run("recovered", ["full"])
        delta = list(changes(baseline, actual))
        print("Full run", len(delta), "changed outcomes")
    expected = read_report(expected_file, PINS["blitz"], PINS["wpt"])
    for path, result in actual.items():
        if expected[path] != result:
            raise ValueError(f"Different from the saved recovery for {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--full", action="store_true", help="also verify the final full WPT run")
    mode.add_argument("--crashes", action="store_true", help="only replay the crash fixes and nearby tests")
    args = parser.parse_args()
    runs = ROOT / ".runs"
    runs.mkdir(exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=runs, prefix="recovery-"))
    print(out, flush=True)
    replay(out, args.full, args.crashes)
