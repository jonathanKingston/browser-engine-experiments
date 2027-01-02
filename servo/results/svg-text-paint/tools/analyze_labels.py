"""Summarize completed compare.py outputs without pooling different suites.

Usage: python work/analyze_labels.py [comparison.json ...] --out work/labels-analysis
With no inputs, check paired-smoke/scaling/redraw/rect/bidi/nested beside this
script. Missing inputs are recorded and skipped; no browser or build is run.
"""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent
SUITES = ("smoke", "scaling", "redraw", "rect", "bidi", "nested")
TIMINGS = ("setter_ms", "sync_flush_ms", "direct_us", "raster_us", "host_to_screenshot_ms")
INITIAL = ("initial_direct_us", "initial_raster_us", "initial_direct_calls", "initial_raster_calls")
PIXELS = ("before_fresh", "after_fresh", "pixels_between_builds")
GEOMETRY = ("before_geometry_fresh", "after_geometry_fresh", "geometry_between_builds")


def numeric(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def bounds(values):
    values = [value for value in values if value is not None]
    return ({"count": len(values), "median": statistics.median(values),
             "min": min(values), "max": max(values)} if values else
            {"count": 0, "median": None, "min": None, "max": None})


def metrics(row, side):
    result = {}
    for name in TIMINGS:
        value = row[side][name]
        if not numeric(value) or value < 0:
            raise ValueError(f"Invalid {side} {name}: {value!r}")
        result[name] = value
    initial = row.get(side + "_initial_preparation")
    for kind in ("direct", "raster"):
        logs = None if initial is None else initial.get(kind)
        if logs is not None and any(not numeric(log["us"]) or log["us"] < 0 for log in logs):
            raise ValueError(f"Invalid {side} initial {kind} log")
        result["initial_" + kind + "_us"] = None if logs is None else sum(log["us"] for log in logs)
        result["initial_" + kind + "_calls"] = None if logs is None else len(logs)
    return result


def pair_values(before, after):
    return {"before": before, "after": after,
            "delta_after_minus_before": None if before is None or after is None else after - before,
            "change_pct": None if before in (None, 0) or after is None else (after - before) / before * 100}


def summarize(pairs, name):
    return {field: bounds(pair["metrics"][name][field] for pair in pairs)
            for field in ("before", "after", "delta_after_minus_before", "change_pct")}


def label(group):
    return f'{group["suite"]} / {group["n"]} / {group["mode"]} / {group["kind"]}:{group["variant"]}'


def fmt(value):
    return "—" if value is None else f"{value:.4g}"


def interval(value):
    if value["median"] is None:
        return "—"
    return f'{fmt(value["median"])} [{fmt(value["min"])}, {fmt(value["max"])}]'


def cell(summary):
    change = summary["change_pct"]
    pct = "undefined" if change["median"] is None else f'{change["median"]:+.3g}%'
    if 0 < change["count"] < summary["before"]["count"]:
        pct += f' ({change["count"]} defined pairs)'
    return f'{interval(summary["before"])} → {interval(summary["after"])}; {pct}'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path, nargs="*")
    parser.add_argument("--out", type=Path, required=True, help="new output directory")
    args = parser.parse_args()
    inputs = args.inputs or [HERE / f"paired-{suite}/comparison.json" for suite in SUITES]
    inputs = [(path / "comparison.json" if path.is_dir() else path).resolve() for path in inputs]
    if len(inputs) != len(set(inputs)):
        parser.error("Duplicate comparison inputs")
    output = {"created_utc": datetime.now(timezone.utc).isoformat(),
              "analysis_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "method": "Per-suite median and range of launch medians; paired changes are after minus before. Percentages use each pair's baseline, excluding zero baselines. No whole-browser speedup inference.",
              "inputs": [], "missing_inputs": [], "groups": [], "mismatches": [], "unknown_checks": [],
              "identity_warnings": []}
    grouped = {}
    for path in inputs:
        if not path.is_file():
            output["missing_inputs"].append(str(path))
            continue
        raw = path.read_bytes()
        data = json.loads(raw)
        suite = path.parent.name if path.name == "comparison.json" else path.stem
        index = len(output["inputs"])
        output["inputs"].append({"path": str(path), "sha256": hashlib.sha256(raw).hexdigest(),
                                 "suite": suite, "before_identity": data["before_identity"],
                                 "after_identity": data["after_identity"]})
        for field in ("page_sha256", "runner_sha256", "settings"):
            a, b = data["before_identity"].get(field), data["after_identity"].get(field)
            if a != b:
                output["identity_warnings"].append({"input": index, "field": field, "before": a, "after": b})
        seen = set()
        for row in data["launch_medians"]:
            round_number, n, mode, kind, variant = row["case"]
            case = tuple(row["case"])
            if case in seen:
                raise ValueError(f"Duplicate case in {path}: {case}")
            seen.add(case)
            before, after = metrics(row, "before"), metrics(row, "after")
            pair = {"input": index, "round": round_number, "case": row["case"],
                    "metrics": {name: pair_values(before[name], after[name]) for name in (*TIMINGS, *INITIAL)},
                    "preparation_calls": {}, "initial_preparation": {}, "correctness": {}}
            for side in ("before", "after"):
                pair["preparation_calls"][side] = {}
                for name in ("direct_calls", "raster_calls"):
                    counts = row[side].get(name)
                    if counts is not None and any(not isinstance(count, int) or isinstance(count, bool) or count < 0 for count in counts):
                        raise ValueError(f"Invalid {side} {name}: {counts!r}")
                    pair["preparation_calls"][side][name] = counts
                pair["initial_preparation"][side] = row.get(side + "_initial_preparation")
            for name in (*PIXELS, *GEOMETRY):
                value = row.get(name)
                if name in PIXELS:
                    passed = (False if isinstance(value, dict) and value.get("same_size") is False else
                              value["changed_pixels"] == 0 if isinstance(value, dict) and
                              value.get("same_size") is True and numeric(value.get("changed_pixels")) else None)
                else:
                    passed = value if isinstance(value, bool) else None
                pair["correctness"][name] = {"passed": passed, "value": value}
                if passed is not True:
                    output["mismatches" if passed is False else "unknown_checks"].append(
                        {"input": index, "suite": suite, "case": row["case"], "check": name, "value": value})
            key = (index, n, mode, kind, variant)
            group = grouped.setdefault(key, {"input": index, "suite": suite, "n": n, "mode": mode,
                                            "kind": kind, "variant": variant, "pairs": []})
            group["pairs"].append(pair)
    for key in sorted(grouped):
        group = grouped[key]
        group["pairs"].sort(key=lambda pair: pair["round"])
        group["pair_count"] = len(group["pairs"])
        group["metrics"] = {name: summarize(group["pairs"], name) for name in (*TIMINGS, *INITIAL)}
        group["calls_per_sample"] = {name: {side: bounds(count for pair in group["pairs"]
            for count in (pair["preparation_calls"][side][name] or []))
            for side in ("before", "after")} for name in ("direct_calls", "raster_calls")}
        output["groups"].append(group)
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / "analysis.json").write_text(json.dumps(output, indent=2, allow_nan=False) + "\n")
    fields = ["suite", "n", "mode", "kind", "variant", "pairs", "metric"]
    fields += [f"{side}_{stat}" for side in ("before", "after", "delta", "change_pct")
               for stat in ("count", "median", "min", "max")]
    with (args.out / "metrics.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for group in output["groups"]:
            for name, summary in group["metrics"].items():
                row = {key: group[key] for key in ("suite", "n", "mode", "kind", "variant")}
                row.update(pairs=group["pair_count"], metric=name)
                for field, values in summary.items():
                    prefix = "delta" if field == "delta_after_minus_before" else field
                    row.update({prefix + "_" + key: value for key, value in values.items()})
                writer.writerow(row)
    lines = ["# Focused SVG label results", "", output["method"], "",
             "Cells show before → after median [minimum, maximum] across launches, followed by median paired percentage change. Negative changes are reductions; zero-baseline percentages are undefined. Separate suites are never pooled.", "",
             "Setter, synchronous flush, drawing preparation, raster and screenshot completion remain separate metrics. The screenshot metric includes WebDriver, capture and encoding; these are not whole-browser gains.", "",
             f'Completed comparisons: {len(output["inputs"])}. Missing inputs: {len(output["missing_inputs"])}. Correctness mismatches: {len(output["mismatches"])}. Unknown checks: {len(output["unknown_checks"])}. Identity warnings: {len(output["identity_warnings"])}.', "",
             "| Suite / labels / mode / kind:variant | Pairs | Setter ms | Sync flush ms | Direct µs | Raster µs | Host screenshot ms |",
             "|---|---:|---|---|---|---|---|"]
    for group in output["groups"]:
        lines.append(f'| {label(group)} | {group["pair_count"]} | ' + " | ".join(cell(group["metrics"][name]) for name in TIMINGS) + " |")
    lines += ["", "First-load preparation is measured through the first screenshot, before warmup mutations.", "",
              "| Case | Initial direct µs | Initial raster µs | Initial direct calls | Initial raster calls |",
              "|---|---|---|---|---|"]
    for group in output["groups"]:
        lines.append(f'| {label(group)} | ' + " | ".join(cell(group["metrics"][name]) for name in INITIAL) + " |")
    lines += ["", "Drawing call counts below summarize individual timed samples; each original array is retained in JSON. Missing arrays remain unknown; a recorded count of zero means no calls for that sample.", "",
              "| Case | Direct calls per sample (before → after) | Raster calls per sample (before → after) |",
              "|---|---|---|"]
    for group in output["groups"]:
        lines.append(f'| {label(group)} | ' + " | ".join(
            interval(group["calls_per_sample"][name]["before"]) + " → " + interval(group["calls_per_sample"][name]["after"])
            for name in ("direct_calls", "raster_calls")) + " |")
    for title, values in (("Correctness mismatches", output["mismatches"]), ("Unknown correctness checks", output["unknown_checks"]),
                          ("Identity warnings", output["identity_warnings"]), ("Missing comparison inputs", output["missing_inputs"])):
        lines += ["", f"## {title}", ""]
        lines += ["- `" + json.dumps(value, ensure_ascii=False).replace("`", "\\`") + "`" for value in values] or ["None."]
    (args.out / "analysis.md").write_text("\n".join(lines) + "\n")
    print(json.dumps({"out": str(args.out.resolve()), "comparisons": len(output["inputs"]),
                      "groups": len(output["groups"]), "mismatches": len(output["mismatches"]),
                      "unknown_checks": len(output["unknown_checks"]), "missing_inputs": len(output["missing_inputs"])}))


if __name__ == "__main__":
    main()
