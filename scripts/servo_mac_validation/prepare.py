"""Apply a reviewed overlay to the exact #177 tracker without dropping history."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


def descriptor(path):
    data = json.loads(path.read_bytes())
    if data["state"] != "ready":
        raise ValueError("Corrected kit identities have not been reviewed and pinned")
    for key, size in (("kit_revision", 40), ("private_commit", 40), ("private_tree", 40),
                      ("visual_revision", 40), ("tracker_tree", 40), ("overlay_sha256", 64),
                      ("wpt_revision", 40), ("kit_sha256sums", 64),
                      ("controls_sha256sums", 64),
                      ("visual_sha256sums", 64),
                      ("source_review_sha256", 64),
                      ("formatted_pins_sha256", 64)):
        if not re.fullmatch(f"[0-9a-f]{{{size}}}", data[key]):
            raise ValueError(f"Invalid pinned {key}")
    for key in ("kit_directory", "controls_directory", "visual_directory", "overlay_path", "source_review_path"):
        value = Path(data[key])
        if (value.is_absolute() or ".." in value.parts or value.as_posix() != data[key]
                or any(char in data[key] for char in "\r\n\0")):
            raise ValueError(f"Invalid {key}")
    if data["profile"] != "formatted" or data["baseline"] != "collectionattributes":
        raise ValueError("Unexpected source profile or baseline")
    if set(data["stage_trees"]) != {"collectionattributes", "wdcaret"}:
        raise ValueError("Expected both reviewed integration endpoints")
    if set(data["helpers_sha256"]) != {"replay_servo.py", "servo_acid3.py", "servo_wpt.py", "servo_score.py",
                                       "setup.py", "servo_results.py", "parity.py"}:
        raise ValueError("Expected the complete runner and reader identity set")
    for trees in data["stage_trees"].values():
        if not all(re.fullmatch("[0-9a-f]{40}", tree) for tree in trees.values()):
            raise ValueError("Invalid component tree identity")
    if not all(re.fullmatch("[0-9a-f]{64}", value) for value in data["helpers_sha256"].values()):
        raise ValueError("Invalid helper identity")
    if data["integration"]["count"] != 3185 or len(data["integration"]["inputs"]) != 3:
        raise ValueError("Unexpected integration selection scope")
    for row in [data["integration"], *data["integration"]["inputs"]]:
        path = Path(row["path"])
        if (path.is_absolute() or ".." in path.parts or path.as_posix() != row["path"]
                or not re.fullmatch("[0-9a-f]{64}", row["sha256"])):
            raise ValueError("Invalid integration selection identity")
    return data


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--descriptor", type=Path, required=True)
    parser.add_argument("--outputs", type=Path, help="Write only pinned GitHub checkout outputs")
    parser.add_argument("--kit-root", type=Path)
    parser.add_argument("--controls-root", type=Path)
    parser.add_argument("--visual-root", type=Path)
    parser.add_argument("--private-git", type=Path)
    parser.add_argument("--scratch", type=Path)
    args = parser.parse_args()
    data = descriptor(args.descriptor)
    plan = json.loads(args.descriptor.with_name("validation-plan.json").read_bytes())
    if plan["source_candidate"] != data["private_commit"] or plan["integration"]["counts_as_per_patch_validation"]:
        raise ValueError("Validation scope differs from the reviewed candidate")
    if plan["integration"]["urls"] != data["integration"]["count"]:
        raise ValueError("Validation plan and selection counts differ")
    for row in plan["per_patch"]:
        if row["original_pair"]["wpt"] != data["wpt_revision"]:
            raise ValueError("Historical control selection uses another WPT revision")
    if args.outputs:
        with args.outputs.open("a") as output:
            for key in ("kit_revision", "private_commit", "visual_revision", "kit_directory",
                        "controls_directory", "visual_directory"):
                output.write(f"{key}={data[key]}\n")
        return
    if not all((args.kit_root, args.controls_root, args.visual_root, args.private_git, args.scratch)):
        parser.error("Preparation needs --kit-root, --controls-root, --visual-root, --private-git and --scratch")
    root = args.kit_root.resolve()
    observed_kit = subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip()
    observed_base = subprocess.check_output(["git", "-C", args.private_git.resolve(), "rev-parse", "HEAD"], text=True).strip()
    observed_controls = subprocess.check_output(["git", "-C", args.controls_root.resolve(), "rev-parse", "HEAD"], text=True).strip()
    observed_visual = subprocess.check_output(["git", "-C", args.visual_root.resolve(), "rev-parse", "HEAD"], text=True).strip()
    observed_base_tree = subprocess.check_output(["git", "-C", args.private_git.resolve(), "rev-parse", "HEAD^{tree}"], text=True).strip()
    if (observed_kit, observed_base, observed_controls, observed_visual, observed_base_tree) != (
            data["kit_revision"], data["private_commit"], data["kit_revision"], data["visual_revision"], data["private_tree"]):
        raise ValueError("Checkout commits differ from the reviewed source descriptor")
    kit = root / data["kit_directory"]
    if checksum(kit / "SHA256SUMS") != data["kit_sha256sums"]:
        raise ValueError("Source kit checksum manifest differs from reviewed digest")
    subprocess.run(["shasum", "-a", "256", "-c", "SHA256SUMS"], cwd=kit, check=True)
    review_path = kit / data["source_review_path"]
    if checksum(review_path) != data["source_review_sha256"]:
        raise ValueError("Source review differs from its recorded identity")
    review = json.loads(review_path.read_bytes())
    if (review["base_commit"] != data["private_commit"]
            or review["status"] != "no_source_blocker_found_runtime_pending"):
        raise ValueError("Expected a completed source review for this frozen candidate")
    controls = args.controls_root.resolve() / data["controls_directory"]
    if checksum(controls / "SHA256SUMS") != data["controls_sha256sums"]:
        raise ValueError("Control kit checksum manifest differs from reviewed digest")
    subprocess.run(["shasum", "-a", "256", "-c", "SHA256SUMS"], cwd=controls, check=True)
    for row in plan["per_patch"]:
        if checksum(controls / row["original_selection"]) != row["original_selection_sha256"]:
            raise ValueError(f"Original selection changed for {row['stage']}")
    visual = args.visual_root.resolve() / data["visual_directory"]
    if checksum(visual / "SHA256SUMS") != data["visual_sha256sums"]:
        raise ValueError("Visual verifier manifest differs from reviewed digest")
    subprocess.run(["shasum", "-a", "256", "-c", "SHA256SUMS"], cwd=visual, check=True)
    scratch = args.scratch.resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    tracker = scratch / "tracker"
    if tracker.exists():
        raise ValueError("Use a new tracker output directory")
    overlay = kit / data["overlay_path"]
    if checksum(overlay) != data["overlay_sha256"]:
        raise ValueError("Overlay differs from the reviewed digest")
    subprocess.run(["git", "clone", "--shared", "--no-checkout", "--no-hardlinks",
                    args.private_git.resolve(), tracker], check=True)
    subprocess.run(["git", "-C", tracker, "checkout", "--detach", data["private_commit"]], check=True)
    subprocess.run(["git", "-C", tracker, "apply", "--index", "--whitespace=error-all", overlay], check=True)
    subprocess.run(["git", "-C", tracker, "diff", "--cached", "--check"], check=True)
    tree = subprocess.check_output(["git", "-C", tracker, "write-tree"], text=True).strip()
    if tree != data["tracker_tree"]:
        raise ValueError("Overlay produced a different tracker tree")
    if subprocess.check_output(["git", "-C", tracker, "diff", "--name-only"]).strip():
        raise ValueError("Unstaged tracker changes after overlay")
    if subprocess.check_output(["git", "-C", tracker, "ls-files", "--others", "--exclude-standard"]).strip():
        raise ValueError("Untracked tracker files after overlay")
    if checksum(tracker / "servo/pins.json") != data["formatted_pins_sha256"]:
        raise ValueError("Generated tracker pins differ from reviewed digest")
    for name, expected in data["helpers_sha256"].items():
        if checksum(tracker / "scripts" / name) != expected:
            raise ValueError(f"Tracker helper changed: {name}")
    sys.path.insert(0, str(tracker / "scripts"))
    from servo_score import PINS, source_pins
    from setup import WPT, check_wpt, checkout
    if PINS["wpt"] != data["wpt_revision"]:
        raise ValueError("WPT pin differs from descriptor")
    for stage, expected in data["stage_trees"].items():
        if source_pins()[stage] != expected:
            raise ValueError(f"Component source trees changed at {stage}")
    checkout(scratch / "wpt", WPT, PINS["wpt"])
    check_wpt(scratch / "wpt", PINS["wpt"], full=True)
    subprocess.run(["shasum", "-a", "256", "-c", str(controls / "WPT-SHA256SUMS")],
                   cwd=scratch / "wpt", check=True)
    lists = [controls / row["path"] for row in data["integration"]["inputs"]]
    selections = []
    for path, expected in zip(lists, data["integration"]["inputs"]):
        selected = {line.removeprefix("/") for line in path.read_text().splitlines() if line}
        if checksum(path) != expected["sha256"] or len(selected) != expected["count"]:
            raise ValueError(f"Original integration input changed: {path.name}")
        selections.append(selected)
    selected = sorted(set.union(*selections))
    raw = "".join("/" + url + "\n" for url in selected).encode()
    expected = data["integration"]
    if len(selected) != expected["count"] or hashlib.sha256(raw).hexdigest() != expected["sha256"]:
        raise ValueError("Reviewed deduplicated integration selection changed")
    if (controls / expected["path"]).read_bytes() != raw:
        raise ValueError("Sealed integration selection differs from its original inputs")
    selection = scratch / "controls.txt"
    with selection.open("xb") as output:
        output.write(raw)
    (scratch / "selection.json").write_text(json.dumps({
        "count": len(selected), "sha256": checksum(selection),
        "inputs": {path.name: checksum(path) for path in lists},
        "note": "The reviewed integration union, including original824 controls; original selections are unchanged.",
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
