"""Alternate fresh baseline/candidate browser launches for every label case.

This delegates each launch to run.py, which owns the native-work flock. Each
round reverses both the case order and which binary runs first. Host startup
time is outside run.py's in-browser and screenshot timing measurements.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
MODES = {"unchanged", "noop-fill", "text-one", "fill-one", "transform-one",
         "fill-all", "transform-all", "group-transform"}


def default_repo():
    for root in HERE.parents:
        if (root / "scripts/servo_browser.py").is_file() and (root / "servo/pins.json").is_file():
            return root
    return HERE.parent / "repo"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    temporary = path.with_suffix(path.suffix + ".partial")
    temporary.write_text(json.dumps(value, indent=2) + "\n")
    temporary.replace(path)


def schedule(sizes, modes, rounds):
    cases = [(n, mode) for n in sizes for mode in modes]
    result = []
    for round_index in range(rounds):
        sides = ("before", "after") if round_index % 2 == 0 else ("after", "before")
        for n, mode in cases[::1 if round_index % 2 == 0 else -1]:
            for side in sides:
                result.append({"round": round_index + 1, "n": n, "mode": mode, "side": side,
                               "position_in_pair": sides.index(side) + 1})
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("before", type=Path)
    p.add_argument("after", type=Path)
    p.add_argument("out", type=Path, help="new directory containing before/ and after/")
    p.add_argument("--before-identity", type=Path, required=True)
    p.add_argument("--after-identity", type=Path, required=True)
    p.add_argument("--repo", type=Path, default=default_repo())
    p.add_argument("--n", default="0,1,10,100,1000")
    p.add_argument("--modes", default="unchanged,noop-fill,text-one,fill-one,transform-one")
    p.add_argument("--variant", choices=["ascii", "bidi", "nested"], default="ascii")
    p.add_argument("--kind", choices=["text", "rect"], default="text")
    p.add_argument("--repeats", type=int, default=7)
    p.add_argument("--rounds", type=int, default=3)
    p.add_argument("--single-process", action="store_true")
    p.add_argument("--plan-only", action="store_true", help="print launch schedule without reading binaries or starting processes")
    args = p.parse_args()
    try:
        sizes = [int(n) for n in args.n.split(",")]
    except ValueError:
        p.error("--n must be a comma-separated list of integers")
    modes = args.modes.split(",")
    if not sizes or min(sizes) < 0 or len(sizes) != len(set(sizes)):
        p.error("--n must contain distinct nonnegative sizes")
    if set(modes) - MODES or len(modes) != len(set(modes)):
        p.error("--modes contains an unknown or repeated mode")
    if args.rounds < 1 or args.repeats < 1:
        p.error("--rounds and --repeats must be positive")
    launches = schedule(sizes, modes, args.rounds)
    if args.plan_only:
        print(json.dumps(launches, indent=2))
        return 0

    root = args.out.resolve()
    binaries = {side: getattr(args, side).resolve() for side in ("before", "after")}
    identity_files = {side: getattr(args, side + "_identity").resolve() for side in binaries}
    sources = {side: json.loads(path.read_text()) for side, path in identity_files.items()}
    common = {"page_sha256": digest(HERE / "labels.html"), "runner_sha256": digest(HERE / "run.py"),
              "pair_runner_sha256": digest(Path(__file__)), "command": sys.argv,
              "frame_metric": "Host elapsed through screenshot response, including WebDriver/capture overhead",
              "settings": {"sizes": sizes, "modes": modes, "rounds": args.rounds, "repeats": args.repeats,
                           "variant": args.variant, "kind": args.kind, "multiprocess": not args.single_process},
              "order": "Before/after for each case in odd rounds; after/before and reversed cases in even rounds"}
    identities = {side: {**common, "binary": str(binary), "binary_sha256": digest(binary),
                         "sources": sources[side], "source_identity_sha256": digest(identity_files[side])}
                  for side, binary in binaries.items()}
    # If the provided identity is a build.py record, reject a mismatched binary.
    for side in binaries:
        if "sha256" in sources[side] and sources[side]["sha256"] != identities[side]["binary_sha256"]:
            raise ValueError(f"{side} source identity records a different binary hash")
    root.mkdir(parents=True, exist_ok=False)
    (root / "launches").mkdir()
    collected = {side: {"identity": identity, "runs": []} for side, identity in identities.items()}
    for side, identity in identities.items():
        (root / side).mkdir()
        write(root / side / "identity.json", identity)
        write(root / side / "all.json", collected[side])
    ledger = {"identity": common, "binaries": identities, "schedule": launches, "completed": []}
    write(root / "pair.json", ledger)

    for index, launch in enumerate(launches, 1):
        side = launch["side"]
        # Refuse changing fixture/runner/source identities halfway through a pair.
        for path, expected in ((HERE / "labels.html", common["page_sha256"]),
                               (HERE / "run.py", common["runner_sha256"]),
                               (identity_files[side], identities[side]["source_identity_sha256"])):
            if digest(path) != expected:
                raise ValueError(f"Input changed during paired run: {path}")
        launch_out = root / "launches" / f"{index:04d}-{side}"
        command = [sys.executable, "-B", str(HERE / "run.py"), str(binaries[side]), str(launch_out),
                   "--repo", str(args.repo.resolve()), "--n", str(launch["n"]), "--modes", launch["mode"],
                   "--variant", args.variant, "--kind", args.kind, "--repeats", str(args.repeats),
                   "--rounds", "1", "--identity", str(identity_files[side])]
        if args.single_process:
            command.append("--single-process")
        log = root / "launches" / f"{index:04d}-{side}.runner.log"
        print(json.dumps({"launch": index, "total": len(launches), **launch}), flush=True)
        began = time.time()
        # run.py obtains/releases the lock. The orchestrator must not acquire it.
        with log.open("w") as output:
            outcome = subprocess.run(command, stdout=output, stderr=subprocess.STDOUT)
        ended = time.time()
        if outcome.returncode:
            write(root / "failed-launch.json", {**launch, "launch": index, "command": command,
                                                "returncode": outcome.returncode, "runner_log": str(log)})
            raise SystemExit(f"Launch {index} failed; inspect {log}")
        child = json.loads((launch_out / "all.json").read_text())
        for field in ("binary_sha256", "page_sha256", "runner_sha256", "sources"):
            if child["identity"][field] != identities[side][field]:
                raise ValueError(f"Launch {index} used different {field}")
        if len(child["runs"]) != 1:
            raise ValueError(f"Launch {index} did not produce exactly one case")
        row = child["runs"][0]
        wanted = (1, launch["n"], launch["mode"], args.variant, args.kind)
        if tuple(row[field] for field in ("round", "n", "mode", "variant", "kind")) != wanted:
            raise ValueError(f"Launch {index} produced a different case")
        row["round"] = launch["round"]
        row["pair_launch"] = index
        row["position_in_pair"] = launch["position_in_pair"]
        old_case = launch_out / f"r1-n{launch['n']}-{launch['mode']}"
        new_case = root / side / f"r{launch['round']}-n{launch['n']}-{launch['mode']}"
        shutil.move(str(old_case), str(new_case))
        write(new_case / "result.json", row)
        collected[side]["runs"].append(row)
        write(root / side / "all.json", collected[side])
        ledger["completed"].append({**launch, "launch": index, "command": command,
                                     "began_unix": began, "ended_unix": ended,
                                     "runner_log": str(log), "result": str(new_case / "result.json")})
        write(root / "pair.json", ledger)
    # run.py checks the actual binary on every launch; also guard against replacement
    # between the final measurement and completion of this orchestration.
    for side, binary in binaries.items():
        if digest(binary) != identities[side]["binary_sha256"]:
            raise ValueError(f"{side} binary changed during paired run")
    print(f"Completed {len(launches)} alternating launches; compare {root / 'before'} and {root / 'after'}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
