"""Replay the combined Blitz patches, with optional focused and full WPT checks."""
import argparse
import csv
import gzip
import json
from pathlib import Path

from parity import RESULTS, batches
from replay_coverage import RESULTS as COVERAGE, runner, stages as coverage
from replay_interop import PATCHES, apply, prepare, status_digest
from setup import ROOT, copy_crate, git

# Only the listed files collide with earlier work on first-letter, replaced
# elements, captions and rowspans. Their replacements follow in the same step.
LAYOUT = "packages/blitz-dom/src/layout/"
EXCLUDE = {
    "0003-servo-rows.patch": [LAYOUT + "table.rs"],
    "0004-anonymous-tables.patch": [
        LAYOUT + name for name in ("construct.rs", "inline/build.rs", "table.rs")
    ],
    "tables/0004b-fragment-table-rows.patch": ["packages/blitz-paint/src/render.rs"],
}


def apply_step(engine, step):
    out = engine.parent
    crates = {"stylo": out / "stylo"}
    taffy = out / "taffy"
    if step.get("taffy") or taffy.exists():
        if not taffy.exists():
            copy_crate(engine, "taffy", "0.17.0", taffy)
            git(taffy, "init", "-q")
            paths = [str(crates["stylo"] / "style"), str(taffy)]
            (out / "stylo.toml").write_text("paths = " + json.dumps(paths) + "\n")
        crates["taffy"] = taffy
    for item in step["patches"].split():
        crate, _, patch = item.partition("/")
        if crate in crates:
            repo = crates[crate]
            path = ROOT / crate / "patches" / patch
            files = git(repo, "apply", "--numstat", path).splitlines()
            git(repo, "add", "--", *(line.split("\t", 2)[2] for line in files))
            apply(repo, path)
            continue
        name = item.lstrip("-")
        options = ["-R"] if item.startswith("-") else []
        options.extend("--exclude=" + f for f in EXCLUDE.get(name, []))
        if options:
            git(engine, "apply", "--index", "--whitespace=error-all", *options, PATCHES / name)
            git(engine, "diff", "--cached", "--check")
        else:
            apply(engine, PATCHES / name)
    for key, repo in [("tree", engine), *crates.items()]:
        if git(repo, "write-tree") != step.get(key):
            raise ValueError(f'Unexpected {key} at {step["stage"]}')


def select(out, group):
    paths = out / (group + ".txt")
    paths.write_bytes(gzip.decompress((RESULTS / "focus" / (group + ".txt.gz")).read_bytes()))
    return paths


def replay(out, through, focused, full):
    engine = prepare(out)
    for manifest in ("stages.csv", "fixes.csv"):
        list(coverage(engine, manifest))
    if focused or full:
        run = runner(out, engine, json.loads((COVERAGE / "run.json").read_text()))
    selected = list(batches())
    measured = [row["stage"] for row in selected if "digest" in row]
    if full and not through:
        through = measured[-1]
    if through and through not in {row["stage"] for row in selected}:
        raise ValueError(f"Unknown batch {through}")
    if full and through not in measured:
        raise ValueError(f"No full run recorded for {through}")

    previous = {}
    for batch in selected:
        name = batch["stage"]
        with (RESULTS / name / "stages.csv").open() as stream:
            steps = list(csv.DictReader(stream))
        for step in steps:
            label = name + "-" + step["stage"]
            if focused:
                selection = select(out, step["focus"])
                paths = set(selection.read_text().splitlines())
                if paths <= previous.keys():
                    before = {p: previous[p] for p in paths}
                    if status_digest(before) != step["before"]:
                        raise ValueError(f"Result mismatch before {label}")
                else:
                    before = run(label + "-before", step["before"], selection)
            apply_step(engine, step)
            print(label, step["tree"], flush=True)
            if focused:
                previous = run(label, step["after"], selection)
                if before.keys() != previous.keys() or len(previous) != len(paths):
                    raise ValueError(f"Different selections at {label}")
        if not steps or git(engine, "write-tree") != batch["tree"]:
            raise ValueError(f"Unexpected tree after {name}")
        if name == through:
            break
    if full:
        run(name + "-full", batch["digest"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new work directory")
    parser.add_argument("--through", help="last batch to include (default: latest, or the latest full run with --full)")
    parser.add_argument("--focused", action="store_true", help="check each step on its recorded URLs")
    parser.add_argument("--full", action="store_true", help="check the full suite after the last batch with a full run")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True)
    replay(out, args.through, args.focused, args.full)


if __name__ == "__main__":
    main()
