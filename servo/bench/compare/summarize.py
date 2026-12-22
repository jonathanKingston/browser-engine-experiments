#!/usr/bin/env python3
"""Summarise perfrun.py JSONL output as per-metric medians across browsers."""
import argparse
import json
import re
import statistics
from collections import defaultdict

SKIP = {"run", "kind", "wall", "t", "sink", "scroll_frames", "elements", "height", "msg"}


def metrics(result):
    out = {}
    if result["status"] != "ok":
        return out
    out["wall_total_s"] = result["wall_total"]
    if result.get("wall_first_request") is not None:
        out["wall_first_request_s"] = result["wall_first_request"]
    if result.get("idle_cpu_pct") is not None:
        out["idle_cpu_pct"] = result["idle_cpu_pct"]
    if result.get("rss_mb"):
        out["rss_mb"] = result["rss_mb"]
    for e in result["events"]:
        if e["kind"] == "log":
            m = re.match(r"(\w+_TIME) (\[.*\])$", e.get("msg", ""))
            if m:
                times = json.loads(m.group(2))[2][1:]
                out[m.group(1).lower() + "_ms"] = statistics.median(times)
            m = re.match(r"CANVAS_ELAPSED_MS ([\d.]+)", e.get("msg", ""))
            if m:
                out["canvas_elapsed_ms"] = float(m.group(1))
        if e["kind"] in ("load", "probe"):
            for k, v in e.items():
                if k not in SKIP and isinstance(v, (int, float)):
                    out[("" if e["kind"] == "load" else "probe.") + k] = v
        elif e["kind"] == "done":
            data = e.get("data") or {}
            if "log" in data:  # WebKit PerformanceTests
                for line in data["log"].splitlines():
                    m = re.match(r"(.*?) -> \[(.*)\] (\S+)", line)
                    if m and m.group(2).strip():
                        vals = [float(x) for x in m.group(2).split(",")]
                        out[f"wk:{m.group(1).split(':', 1)[-1]} ({m.group(3)})"] = statistics.median(vals)
                if "Got an exception" in data["log"] or "FAIL" in data["log"]:
                    out["wk_error"] = 1
            else:
                for k, v in data.items():
                    # bench-lib stores the warm-up sample of NAME as NAME_first.
                    warmup = k.endswith("_first") and k[:-6] in data
                    if isinstance(v, dict) and "mean" in v:
                        out[f"sp:{k} ({v.get('unit')})"] = v["mean"]
                    elif isinstance(v, (int, float)) and k not in SKIP and not warmup:
                        out[k] = v
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+")
    parser.add_argument("--browsers", required=True,
                        help="comma-separated names; ratios compare the first with each of the rest")
    parser.add_argument("--only", help="regex on metric name")
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args()
    data = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    status = defaultdict(lambda: defaultdict(list))
    for f in args.files:
        for line in open(f):
            r = json.loads(line)
            status[r["job"]][r["browser"]].append(r["status"])
            for k, v in metrics(r).items():
                data[r["job"]][k][r["browser"]].append(v)
    browsers = args.browsers.split(",")
    first, others = browsers[0], browsers[1:]
    head = ["job", "metric", *browsers, *[f"{first}/{b}" for b in others]]
    rows = []
    for job in data:
        for metric, per in data[job].items():
            if args.only and not re.search(args.only, metric):
                continue
            med = {b: statistics.median(per[b]) if per.get(b) else None for b in browsers}

            def ratio(a, b):
                if med.get(a) is None or med.get(b) is None or med[b] == 0:
                    return ""
                return f"{med[a] / med[b]:.2f}"
            rows.append([job, metric, *[("" if med[b] is None else f"{med[b]:.3g}") for b in browsers],
                         *[ratio(first, b) for b in others]])
    for job in status:
        bad = {b: s for b, s in status[job].items() if any(x != "ok" for x in s)}
        if bad:
            rows.append([job, "STATUS", *[",".join(status[job].get(b, [])) for b in browsers], *[""] * len(others)])
    if args.markdown:
        print("| " + " | ".join(head) + " |")
        print("|" + "---|" * len(head))
        for r in rows:
            print("| " + " | ".join(r) + " |")
    else:
        widths = [max(len(str(r[i])) for r in rows + [head]) for i in range(len(head))]
        widths[1] = min(widths[1], 48)
        for r in [head] + rows:
            print("  ".join(str(c)[:widths[i]].ljust(widths[i]) for i, c in enumerate(r)))


if __name__ == "__main__":
    main()
