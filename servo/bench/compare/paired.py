"""Summarise two browsers in perfrun.py output by paired rounds.

For each metric this prints the median of each browser and the median of the per-round ratio
A/B, with a 95% bootstrap interval over the rounds. Use one run per file. For each job,
both browsers must report the same sample IDs exactly once. Run from the repository root:

    python3 servo/bench/compare/paired.py RESULTS.jsonl A B [METRIC-REGEX]
"""
import importlib.util
import json
import math
import random
import re
import statistics
import sys

spec = importlib.util.spec_from_file_location("summ", "servo/bench/compare/summarize.py")
summ = importlib.util.module_from_spec(spec)
spec.loader.exec_module(summ)


def read_pairs(lines, a, b, want):
    if a == b:
        raise ValueError("choose two distinct browsers")
    rounds = {}
    fields = {}
    for line in lines:
        row = json.loads(line)
        browser = row["browser"]
        if browser not in (a, b):
            continue
        job, sample = row["job"], row["sample"]
        where = f"{job} sample {sample!r} for {browser}"
        if not isinstance(job, str) or not job:
            raise ValueError(f"invalid job in {where}")
        # Archived runs also use names such as "trial-1" as sample IDs.
        if type(sample) not in (int, str) or sample == "":
            raise ValueError(f"invalid sample ID in {where}")
        pair = rounds.setdefault((job, sample), {})
        if browser in pair:
            raise ValueError(f"duplicate {where}")
        if row["status"] != "ok":
            raise ValueError(f"{where} failed with {row['status']}")

        values = {k: v for k, v in summ.metrics(row).items() if not want or want.search(k)}
        expected = fields.setdefault(job, values.keys())
        if values.keys() != expected:
            raise ValueError(f"inconsistent coverage of {min(expected ^ values.keys())} at {where}")
        for k, v in values.items():
            if type(v) not in (int, float) or not math.isfinite(v) or v < 0:
                raise ValueError(f"invalid {k} at {where}")
        pair[browser] = values

    results = {}
    for (job, sample), pair in rounds.items():
        if len(pair) != 2:
            missing = b if a in pair else a
            raise ValueError(f"missing {job} sample {sample!r} for {missing}")
        for k, x in pair[a].items():
            results.setdefault((job, k), []).append((x, pair[b][k]))

    # Some optional counters are zero throughout. Never drop individual rounds.
    for (job, k), pairs in list(results.items()):
        if all(y == 0 for _, y in pairs):
            del results[job, k]
        elif any(y == 0 for _, y in pairs):
            raise ValueError(f"zero denominator for {job} {k} in {b}")
    if not results:
        raise ValueError("no paired measurements")
    return results


path, a, b = sys.argv[1:4]
want = re.compile(sys.argv[4]) if len(sys.argv) > 4 else None
try:
    with open(path) as lines:
        rows = read_pairs(lines, a, b, want)
except (ValueError, KeyError, TypeError, OverflowError) as error:
    sys.exit(f"Invalid comparison: {error}")

rng = random.Random(1)
print(f"| Job | Metric | {a} | {b} | {a}/{b} (95% interval) | Rounds |\n|---|---|---:|---:|---:|---:|")
for (job, k), pairs in rows.items():
    ratios = [x / y for x, y in pairs]
    boots = sorted(statistics.median(rng.choices(ratios, k=len(ratios))) for _ in range(2000))
    lo, hi = boots[49], boots[1949]
    f = lambda v: f"{v:.3g}"
    print(f"| {job} | {k} | {f(statistics.median(x for x,_ in pairs))} | {f(statistics.median(y for _,y in pairs))} | {f(statistics.median(ratios))} ({f(lo)}–{f(hi)}) | {len(pairs)} |")
