"""Convert two source-verified adjacent WPT runs into a standard focused pair.

Raw reports remain unchanged. The WPT wrapper may use an existing stage name to
select identical preferences; normalized copies name the measured source stages.
This records outcomes, including failures, and does not decide whether to land.
"""
import argparse
import copy
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
from parity import changes
from servo_results import encode, load_pair, save_pair
from servo_score import PINS, reference


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)


def verified_input(run_path, report_path, trees_path, build_path, stage):
    run = read_json(run_path)
    require(run.get("finished_at_unix") and run.get("valid_comparison_input") is True
            and run.get("wpt_postcheck_clean") is True and run.get("binary_postcheck") is True
            and not run.get("report_error"), f"{stage}: incomplete or unverified WPT run")
    require(run.get("exit_code") in (0, 1), f"{stage}: abnormal WPT runner exit")
    require(run.get("report_sha256") == digest(report_path), f"{stage}: raw report hash differs")
    trees = read_json(trees_path)
    require(trees and all(re.fullmatch("[0-9a-f]{40}", tree) for tree in trees.values()),
            f"{stage}: invalid source-tree manifest")
    require(run.get("source_trees") == trees, f"{stage}: run differs from expected source trees")
    build_path = build_path or Path(run["build_record"])
    build = read_json(build_path)
    require(build.get("kind") == "build" and build.get("exit_code") == 0
            and build.get("source_postcheck") == "pass" and build.get("finished_at_unix")
            and not build.get("error"), f"{stage}: build did not complete successfully")
    require(build.get("source_trees") == trees and build.get("binary_sha256") == run.get("binary_sha256"),
            f"{stage}: run and build identities differ")
    require(run.get("wpt_revision") == PINS["wpt"] and run.get("expectations") == "empty",
            f"{stage}: wrong WPT revision or expectation mode")
    require(run.get("prefs_mode") == "exact-build-matches-selected-stage"
            and run.get("prefs_source") == trees["servo"] + ":resources/wpt-prefs.json",
            f"{stage}: preferences are not verified against the exact build")
    report = read_json(report_path)
    info = report["run_info"]
    require(info.get("browser_version") == run.get("stage_label"), f"{stage}: raw stage label differs")
    require(info.get("product") == "servo" and info.get("revision") == PINS["wpt"],
            f"{stage}: raw product or WPT revision differs")
    selection = run.get("selection", [])
    require(selection and len(selection) == len(set(selection)), f"{stage}: missing or duplicate selection")
    selected_bytes = ("\n".join(selection) + "\n").encode()
    require(hashlib.sha256(selected_bytes).hexdigest() == run.get("selection_sha256"),
            f"{stage}: selection hash differs")
    urls = [row["test"] for row in report["results"]]
    require(len(urls) == len(selection) and set(urls) == set(selection),
            f"{stage}: missing, extra or duplicate page results")
    normalized = copy.deepcopy(report)
    normalized["run_info"]["browser_version"] = stage
    provenance = {"run": str(run_path.resolve()), "run_sha256": digest(run_path),
                  "report": str(report_path.resolve()), "report_sha256": digest(report_path),
                  "build": str(build_path.resolve()), "build_sha256": digest(build_path),
                  "trees": str(trees_path.resolve()), "trees_sha256": digest(trees_path),
                  "binary_sha256": run["binary_sha256"], "source_trees": trees,
                  "original_stage_label": info["browser_version"], "measured_stage": stage,
                  "runner_exit_code": run["exit_code"]}
    return run, normalized, provenance, build_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before-stage", required=True)
    parser.add_argument("--stage", required=True)
    for side in ("before", "after"):
        for kind in ("run", "report", "trees"):
            parser.add_argument(f"--{side}-{kind}", required=True, type=Path)
        parser.add_argument(f"--{side}-build", type=Path, help="Override a moved build-record path")
    parser.add_argument("--source", action="append", default=[], metavar="CRATE=REVISION",
                        help="Pin each crate introduced by this stage")
    parser.add_argument("--out", type=Path, required=True, help="Fresh directory; never writes active pins")
    args = parser.parse_args()
    require(sys.version_info >= (3, 11), "Use Python 3.11 or newer")
    require(args.before_stage != args.stage and all(re.fullmatch("[a-z]+", name)
                for name in (args.before_stage, args.stage)), "Use two distinct lowercase stage names")
    require(not args.out.exists(), "Output directory must be fresh")
    sides = {}
    for side, stage in (("before", args.before_stage), ("after", args.stage)):
        sides[side] = verified_input(getattr(args, side + "_run"), getattr(args, side + "_report"),
                                    getattr(args, side + "_trees"), getattr(args, side + "_build"), stage)
    before, after = sides["before"][0], sides["after"][0]
    for key in ("selection", "selection_sha256", "prefs_sha256", "runner_sha256", "wrapper_sha256",
                "manifest_sha256", "processes", "mode", "media", "webrtc", "wpt_revision"):
        require(before.get(key) is not None and before.get(key) == after.get(key),
                f"WPT configurations differ or omit {key}")
    sources = {}
    for value in args.source:
        name, revision = value.split("=", 1)
        require(name not in sources and re.fullmatch("[0-9a-f]{40}", revision), "Invalid or duplicate new source pin")
        sources[name] = revision
    require(set(before["source_trees"]) <= set(after["source_trees"]), "A stage cannot remove a source")
    require(set(sources) == set(after["source_trees"]) - set(before["source_trees"]),
            "--source must pin exactly the crates introduced by this stage")
    require(before["source_trees"] != after["source_trees"], "A stage must change source trees")
    args.out.mkdir(parents=True)
    for side, (run, normalized, provenance, build_path) in sides.items():
        directory = args.out / side
        directory.mkdir()
        for kind, path in (("run", getattr(args, side + "_run")),
                           ("report", getattr(args, side + "_report")),
                           ("trees", getattr(args, side + "_trees")), ("build", build_path)):
            shutil.copyfile(path, directory / ("original-" + kind + ".json" + (".gz" if path.suffix == ".gz" else "")))
        path = directory / "normalized-report.json"
        path.write_text(json.dumps(normalized, separators=(",", ":")) + "\n")
        provenance["normalized_report_sha256"] = digest(path)
    pair = save_pair(args.out / "before/normalized-report.json", args.out / "after/normalized-report.json",
                     [args.before_stage, args.stage])
    raw = encode(pair)
    focused = args.out / "focused.json.gz"
    focused.write_bytes(gzip.compress(raw, mtime=0))
    stage = {"after": args.before_stage, "before": before["source_trees"],
             "trees": after["source_trees"], "focused_sha256": hashlib.sha256(raw).hexdigest()}
    if sources:
        stage["sources"] = sources
    inventory, _ = reference()
    left, right = load_pair(args.before_stage, {**stage, "name": args.stage}, inventory, focused)
    (args.out / "stage.json").write_text(json.dumps(stage, indent=2) + "\n")
    evidence = {"scope": "Adjacent exact-source WPT comparison, not a full-browser score or landing approval.",
                "normalization": "Only run_info.browser_version changes in copied reports; raw inputs are preserved.",
                "stages": [args.before_stage, args.stage], "inputs": {side: value[2] for side, value in sides.items()},
                "converter_sha256": digest(Path(__file__)), "python": sys.version, "argv": sys.argv,
                "focused_sha256": stage["focused_sha256"], "focused_file_sha256": digest(focused),
                "page_count": len(left), "changed_outcomes": list(changes(left, right))}
    (args.out / "conversion.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps({"stages": evidence["stages"], "pages": len(left),
                      "focused_sha256": stage["focused_sha256"], "out": str(args.out.resolve())}))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Conversion failed: {error}", file=sys.stderr)
        raise SystemExit(2)
