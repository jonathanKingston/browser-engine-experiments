"""Summarise two browsers in perfrun.py output by paired rounds.

For each metric this prints the median of each browser and the median of the per-round ratio
A/B, with a 95% bootstrap interval over the rounds. Run it from the repository root:

    python3 servo/bench/compare/paired.py RESULTS.jsonl A B [METRIC-REGEX]
"""
import json, sys, random, statistics, importlib.util, re
spec = importlib.util.spec_from_file_location("summ", "servo/bench/compare/summarize.py"); summ = importlib.util.module_from_spec(spec); spec.loader.exec_module(summ)
path, a, b = sys.argv[1:4]; want = re.compile(sys.argv[4]) if len(sys.argv) > 4 else None
rows = {}
for line in open(path):
    r = json.loads(line)
    for k, v in summ.metrics(r).items():
        rows.setdefault((r["job"], k), {}).setdefault(r["sample"], {})[r["browser"]] = v
rng = random.Random(1)
print(f"| Job | Metric | {a} | {b} | {a}/{b} (95% interval) | Rounds |\n|---|---|---:|---:|---:|---:|")
for (job, k), samples in rows.items():
    if want and not want.search(k): continue
    pairs = [(s[a], s[b]) for s in samples.values() if a in s and b in s and s[b] > 0]
    if not pairs: continue
    ratios = [x / y for x, y in pairs]
    boots = sorted(statistics.median(rng.choices(ratios, k=len(ratios))) for _ in range(2000))
    lo, hi = boots[49], boots[1949]
    f = lambda v: f"{v:.3g}"
    print(f"| {job} | {k} | {f(statistics.median(x for x,_ in pairs))} | {f(statistics.median(y for _,y in pairs))} | {f(statistics.median(ratios))} ({f(lo)}–{f(hi)}) | {len(pairs)} |")
