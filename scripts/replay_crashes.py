"""Replay three crash fixes on a focused WPT selection after Blitz 0020."""
import argparse
import csv
import os
from pathlib import Path
import shutil
import subprocess

from compare import SAVED, read_report
from replay_interop import PATCHES, apply, prepare, status_digest
from setup import PINS, WPT, cached, check_wpt, git

RESULTS = SAVED / "crashes"


def stages(engine):
    with (RESULTS / "stages.csv").open() as stream:
        for row in csv.DictReader(stream):
            if row["patch"]:
                apply(engine, PATCHES / "crashes" / row["patch"])
            if git(engine, "write-tree") != row["tree"]:
                raise ValueError(f'Unexpected tree at {row["stage"]}')
            yield row


def replay(out):
    engine = prepare(out)
    wpt = check_wpt(cached("wpt-full", WPT, PINS["wpt"]), PINS["wpt"], full=True)
    target = Path(os.environ.get("CARGO_TARGET_DIR", out / "target")).resolve()
    env = dict(os.environ, WPT_DIR=str(wpt), CARGO_TARGET_DIR=str(target), RAYON_NUM_THREADS="8",
               CARGO_PROFILE_RELEASE_OPT_LEVEL="1", CARGO_PROFILE_RELEASE_INCREMENTAL="true",
               CARGO_PROFILE_RELEASE_CODEGEN_UNITS="64", RUST_LOG="warn,xml5ever=error")
    paths = (RESULTS / "paths.txt").read_text().splitlines()
    for row in stages(engine):
        name = row["stage"]
        subprocess.run(["cargo", "--config", out / "stylo.toml", "build", "--release",
                        "--locked", "-p", "wpt", "--no-default-features", "--features", "cpu"],
                       cwd=engine, env=env, check=True)
        with (out / f"{name}.log").open("w") as log:
            subprocess.run([target / "release/wpt", "--renderer", "vello-cpu", *paths, "--verbose"],
                           cwd=engine, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        report = out / f"{name}.json"
        shutil.copyfile(engine / "wpt/output/wptreport.json", report)
        results = read_report(report, PINS["blitz"], PINS["wpt"])
        crashes = sum(result[0] == "CRASH" for result in results.values())
        print(name, len(results), "URLs,", crashes, "crashes", flush=True)
        if status_digest(results) != row["digest"]:
            raise ValueError(f"Results changed at {name}. Inspect {report}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new work directory")
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True)
    replay(out)
