#!/usr/bin/env python3
"""Compare two or three Servo builds using the adjacent offline HTML file."""

import argparse
import gzip
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import random
import shutil
from statistics import median
import subprocess
import tempfile
from urllib.parse import urlencode

PAGE = Path(__file__).resolve().with_suffix(".html")
ROOT = next((d for d in PAGE.parents if (d / "servo/pins.json").is_file()), Path.cwd())
CASES = ("all-desc", "quarter-direct", "quarter-desc", "plain-desc", "append-desc",
         "text-desc", "read-only", "quarter-bare", "reverse-desc", "adjacent-desc")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def schedule(slots, reps, seed):
    # For three builds, each group of six has all cyclic shifts and their reversals.
    rng = random.Random(seed)
    orders, cases = [], []
    for pair in range(1, reps + 1):
        if not orders:
            base = rng.sample(slots, len(slots))
            rotations = [base[i:] + base[:i] for i in range(3 if len(slots) == 3 else 1)]
            rng.shuffle(rotations)
            for order in rotations:
                orders.extend([order, order[::-1]])
        if not cases:
            base = rng.sample(CASES, len(CASES))
            cases = [base[i:] + base[:i] for i in range(len(CASES))]
            rng.shuffle(cases)
        yield dict(pair=pair, order=orders.pop(), cases=cases.pop())


def record(args):
    slots = list("ABC"[:len(args.builds)])
    random.SystemRandom().shuffle(slots)
    builds = []
    for slot, name in zip(slots, args.builds):
        path = Path(name).expanduser()
        if path.name == name:
            path = args.cwd / "target/release" / name
        path = path.resolve(strict=True)
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        builds.append(dict(slot=slot, label=name, path=str(path), sha256=digest.hexdigest()))
    args.out.mkdir(parents=True)
    page = Path(shutil.copyfile(PAGE, args.out / PAGE.name))
    settings = dict(rows=80, cycles=8, warmup=2, blocks=3, content="empty")
    pairs = list(schedule(sorted(slots), args.reps, args.seed))
    plan = dict(pairs=pairs, config=dict(settings, seed=args.seed), cwd=str(args.cwd),
                page=hashlib.sha256(page.read_bytes()).hexdigest())
    (args.out / "identity.json").write_text(json.dumps(builds, indent=2))
    (args.out / "plan.json").write_text(json.dumps(plan, indent=2))
    paths = {b["slot"]: b["path"] for b in builds}
    for pair in pairs:
        query = urlencode(dict(settings, order=",".join(pair["cases"])))
        for slot in pair["order"]:
            command = [paths[slot], "--headless", "--exit", "--temporary-storage", "--hard-fail",
                       "--layout-threads=1", page.as_uri() + "?" + query]
            with tempfile.TemporaryDirectory(dir=args.out) as tmp:
                env = dict(os.environ, RAYON_NUM_THREADS="1", TMPDIR=tmp)
                for key in ("XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_RUNTIME_DIR"):
                    env[key] = str(Path(tmp) / key)
                    os.mkdir(env[key], 0o700)
                proc = subprocess.run(command, cwd=args.cwd, env=env, timeout=45, check=True,
                                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            with gzip.open(args.out / f'{pair["pair"]:03d}-{slot}-00.log.gz', "wb") as log:
                log.write(proc.stdout)
        print(f'{pair["pair"]}/{args.reps} complete', flush=True)


def expected(case, n, added):
    if case in ("all-desc", "plain-desc", "append-desc"):
        return "1" * n
    if case == "adjacent-desc":
        return ("1" if added else "0") + "0" * (n - 1)
    shift = int(added and case not in ("text-desc", "read-only"))
    indices = range(n, 0, -1) if case == "reverse-desc" else range(1, n + 1)
    return "".join("1" if (i + shift) % 4 == 1 else "0" for i in indices)


def samples(path, order, cfg):
    with gzip.open(path, "rt", errors="replace") as stream:
        lines = stream.read().splitlines()
    rows = [json.loads(s.partition("SIBPERF ")[2]) for s in lines if "SIBPERF " in s]
    end = [json.loads(s.partition("SIBEND ")[2]) for s in lines if "SIBEND " in s]
    settings = {key: cfg[key] for key in ("rows", "cycles", "warmup", "blocks")}
    check(end == [dict(settings, order=order, withText=False)], f"Wrong settings in {path}")
    check([r["name"] for r in rows] == order and sorted(order) == sorted(CASES), f"Missing case in {path}")
    for r in rows:
        case, times, values = r["name"], r["times"], r["samples"]
        check(len(times) == len(values) == cfg["blocks"] + cfg["warmup"], f"Incomplete {path}")
        check(all(math.isfinite(t) and t > 0 for t in times), f"Invalid timing in {path}")
        base = expected(case, cfg["rows"], False)
        target = (expected(case, cfg["rows"], True) + base) * cfg["cycles"]
        valid = r["initial"] == base and all(v == target for v in values)
        yield case, median(times[cfg["warmup"]:]), valid


def report(directory, reveal):
    plan = json.loads((directory / "plan.json").read_text())
    check(hashlib.sha256(PAGE.read_bytes()).hexdigest() == plan["page"], "Benchmark HTML differs")
    builds = json.loads((directory / "identity.json").read_text())
    labels = {b["slot"]: b["label"] for b in builds}
    if not reveal:
        labels = {slot: slot for slot in sorted(labels)}
    times = {(case, slot): [] for case in CASES for slot in labels}
    wrong = set()
    for i, pair in enumerate(plan["pairs"], 1):
        check(pair["pair"] == i and sorted(pair["order"]) == sorted(labels), "Missing matched run")
        for slot in pair["order"]:
            log = directory / f"{i:03d}-{slot}-00.log.gz"
            for case, ms, valid in samples(log, pair["cases"], plan["config"]):
                times[case, slot].append(ms)
                if not valid:
                    wrong.add((case, slot))
    for case, slot in sorted(wrong):
        print(f"Incorrect colors for {labels[slot]} in {case}")
    for case in CASES:
        for a, b in itertools.combinations(labels, 2):
            print(f"{case:<15} {labels[a]} -> {labels[b]}", end="  ")
            if (case, a) in wrong or (case, b) in wrong:
                print("excluded (incorrect colors)")
                continue
            left, right = times[case, a], times[case, b]
            delta = [100 * (y / x - 1) for x, y in zip(left, right)]
            ci = "smoke only"
            if len(delta) >= 8:
                rng = random.Random(plan["config"]["seed"])
                bootstrap = sorted(median(rng.choices(delta, k=len(delta))) for _ in range(10_000))
                ci = f"95% CI [{bootstrap[250]:+.2f}, {bootstrap[9749]:+.2f}]"
            print(f"{median(left):.3f} -> {median(right):.3f} ms   {median(delta):+.2f}%   "
                  f"{ci}   slower {sum(x > 0 for x in delta)}/{len(delta)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("builds", nargs="*", help="Release names or paths to Servo executables")
    parser.add_argument("--cwd", type=Path, default=ROOT / ".runs/servo-current/servo")
    dest = parser.add_mutually_exclusive_group(required=True)
    dest.add_argument("--out", type=Path, help="Create a new recording directory")
    dest.add_argument("--replay", type=Path, help="Read an existing recording without starting Servo")
    parser.add_argument("--reveal", action="store_true", help="Show build names in argument order")
    parser.add_argument("--reps", type=int, default=36)
    parser.add_argument("--seed", type=int, default=5401)
    args = parser.parse_args()
    if args.out:
        if len(args.builds) not in (2, 3) or args.reps < 1:
            parser.error("Supply two or three builds and a positive number of matched runs")
        args.cwd, args.out = args.cwd.resolve(), args.out.resolve()
        record(args)
    elif args.builds:
        parser.error("Omit builds when replaying")
    report(args.out or args.replay, args.reveal)
