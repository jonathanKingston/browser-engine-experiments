"""Run identical SVG text probes on isolated Servo binaries under the native-work lock.

Example:
  python3 run.py --binary before=/path/before --binary after=/path/after \
    --font /path/to/pinned/wpt/fonts/Ahem.ttf --out /path/to/results
"""
import argparse
import fcntl
import functools
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
from pathlib import Path
import re
import signal
import statistics
import subprocess
import threading
import time

ROOT = Path(__file__).resolve().parent
LOCK = Path("/private/tmp/skim-perf-native-work.lock")
CONTROL_MODES = ("warmed_nested", "changed_plain", "changed_nested")


def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def parse_binary(value):
    label, separator, path = value.partition("=")
    if not separator or not re.fullmatch(r"[A-Za-z0-9_-]+", label):
        raise argparse.ArgumentTypeError("Expected a simple label=/absolute/path/to/binary")
    binary = Path(path).resolve()
    if not binary.is_file():
        raise argparse.ArgumentTypeError(f"No binary: {binary}")
    return label, binary


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, font, **kwargs):
        self.font = font
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def translate_path(self, path):
        if path.partition("?")[0] == "/font.ttf" and self.font:
            return str(self.font)
        return super().translate_path(path)

    def log_message(self, *_args):
        pass


def launch(binary, url, out, timeout, binary_args):
    out.mkdir()
    for name in ("tmp", "cache", "config", "data"):
        (out / name).mkdir()
    command = [str(binary), "--headless", "--multiprocess", "--temporary-storage",
               "--enable-experimental-web-platform-features", "--window-size=800x600",
               "--pref=layout_svg_direct_drawing_enabled=true", *binary_args,
               "--exit", "--output", str(out / "page.png"), url]
    # macOS Unix-domain sockets cannot use the full workspace path. Keep their
    # storage within the run directory, reached through a short private alias.
    short_tmp = Path("/private/tmp") / ("svgtm-" + hashlib.sha256(str(out).encode()).hexdigest()[:12])
    short_tmp.symlink_to(out / "tmp", target_is_directory=True)
    env = dict(os.environ, TMPDIR=str(short_tmp), XDG_CACHE_HOME=str(out / "cache"),
               XDG_CONFIG_HOME=str(out / "config"), XDG_DATA_HOME=str(out / "data"))
    queued = time.monotonic()
    print(json.dumps({"waiting_for_native_lock": str(out)}), flush=True)
    with LOCK.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        start = time.monotonic()
        load = os.getloadavg()
        timed_out = False
        print(json.dumps({"launching": str(out), "lock_wait_s": start - queued}), flush=True)
        with (out / "browser.log").open("wb") as log:
            proc = subprocess.Popen(command, env=env, stdout=log, stderr=subprocess.STDOUT,
                                    start_new_session=True)
            try:
                code = proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                os.killpg(proc.pid, signal.SIGKILL)
                code = proc.wait()
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait()
        elapsed = time.monotonic() - start
        fcntl.flock(lock, fcntl.LOCK_UN)
    short_tmp.unlink()
    log = (out / "browser.log").read_text(errors="replace")
    records, parse_errors = [], []
    for line in re.findall(r"SKIM_PERF_RESULT (.*)", log):
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as error:
            parse_errors.append(str(error))
    row = {"command": command, "exit_code": code, "timed_out": timed_out,
           "lock_wait_s": start - queued, "wall_s": elapsed, "load_average_before": load,
           "png_exists": (out / "page.png").is_file(), "records": records,
           "parse_errors": parse_errors, "result_directory": str(out)}
    write_json(out / "result.json", row)
    return row


def semantic_output(kind, record):
    """Keep computed results and counts; elapsed time is deliberately excluded."""
    if kind == "positions":
        result = {key: record.get(key) for key in ("ok", "n", "repetitions", "queries_per_sample",
                  "checked_queries", "checks")}
        for mode in ("all_positions", "repeated_middle_position"):
            result[mode] = {"checksum": record.get(mode, {}).get("checksum")}
    elif kind == "controls":
        result = {key: record.get(key) for key in ("ok", "n", "operations", "repetitions",
                  "checked_queries", "checked_mutations", "checks")}
        for mode in CONTROL_MODES:
            result[mode] = {key: record.get(mode, {}).get(key)
                            for key in ("reference_positions", "checksum", "mutations_per_sample")}
    elif kind == "changes":
        result = {key: record.get(key) for key in ("ok", "assertions", "passed", "failed", "cases")}
        result["assertion_status"] = [{key: row.get(key) for key in ("case", "check", "ok")}
                                      for row in record.get("rows", [])]
    else:
        raise ValueError(f"Unknown fixture kind: {kind}")
    if "error" in record:
        result["error"] = record["error"]
    return result


def output_differences(before, after, path="output"):
    """List every semantic mismatch using the fixture's scale-aware tolerance."""
    differences = []

    def visit(a, b, current):
        if type(a) in (int, float) and type(b) in (int, float):
            # Counts and UTF-16 offsets remain exact. Geometry/checksum floats
            # allow only the same 1e-6 relative-or-absolute tolerance as the page.
            equal = a == b if type(a) is int and type(b) is int else (
                math.isfinite(a) and math.isfinite(b) and
                abs(a - b) <= 1e-6 * max(1, abs(a), abs(b)))
            if not equal:
                differences.append({"path": current, "before": a, "after": b})
        elif isinstance(a, dict) and isinstance(b, dict):
            for key in sorted(set(a) | set(b)):
                if key not in a or key not in b:
                    differences.append({"path": f"{current}.{key}",
                        "before_present": key in a, "after_present": key in b,
                        "before": a.get(key), "after": b.get(key)})
                else:
                    visit(a[key], b[key], f"{current}.{key}")
        elif isinstance(a, list) and isinstance(b, list):
            if len(a) != len(b):
                differences.append({"path": f"{current}.length", "before": len(a), "after": len(b)})
            for index, (left, right) in enumerate(zip(a, b)):
                visit(left, right, f"{current}[{index}]")
        elif type(a) is not type(b) or a != b:
            differences.append({"path": current, "before": a, "after": b})

    visit(before, after, path)
    return differences


def compare_outputs(rows, binaries):
    """Pair each launch by fixture, size and round, independent of launch order."""
    labels = list(binaries)
    result = {"output_comparisons": [], "output_comparisons_pending": [],
              "output_differences": [], "outputs_equivalent": None}
    if len(labels) < 2:
        return result
    inventory = {}
    for row in rows:
        key = (row["kind"], row["n"], row["round"])
        inventory.setdefault(key, {})[row["label"]] = row
    for (kind, size, round_number), launches in sorted(inventory.items()):
        for other in labels[1:]:
            context = {"kind": kind, "n": size, "round": round_number,
                       "before_label": labels[0], "after_label": other}
            before, after = launches.get(labels[0]), launches.get(other)
            if before is None or after is None:
                result["output_comparisons_pending"].append(context)
                continue
            if len(before["records"]) != 1 or len(after["records"]) != 1:
                changes = [{"path": "record_count", "before": len(before["records"]),
                            "after": len(after["records"])}]
            else:
                changes = output_differences(semantic_output(kind, before["records"][0]),
                                             semantic_output(kind, after["records"][0]))
            result["output_comparisons"].append({**context, "equal": not changes,
                                                  "difference_count": len(changes)})
            result["output_differences"].extend({**context, **change} for change in changes)
    if result["output_comparisons"] and not result["output_comparisons_pending"]:
        result["outputs_equivalent"] = not result["output_differences"]
    return result


def summarize(rows, binaries):
    result = {"timings": {}, "controls": {}, "correctness": {}, "assertion_changes": [],
              **compare_outputs(rows, binaries)}
    for label in binaries:
        selected = [row for row in rows if row["label"] == label]
        timing = {}
        for size in sorted({row["n"] for row in selected if row["kind"] == "positions"}):
            runs = [row["records"][0] for row in selected if row["kind"] == "positions" and
                    row["n"] == size and len(row["records"]) == 1 and row["records"][0].get("ok")]
            timing[str(size)] = {"launches": len(runs),
                                "checked_queries": sum(run["checked_queries"] for run in runs)}
            for mode in ("all_positions", "repeated_middle_position"):
                values = [run[mode]["median_ms"] for run in runs]
                timing[str(size)][mode] = {"launch_medians_ms": values,
                    "median_ms": statistics.median(values) if values else None}
        result["timings"][label] = timing
        controls = {}
        for size in sorted({row["n"] for row in selected if row["kind"] == "controls"}):
            runs = [row["records"][0] for row in selected if row["kind"] == "controls" and
                    row["n"] == size and len(row["records"]) == 1 and row["records"][0].get("ok")]
            controls[str(size)] = {"launches": len(runs),
                                  "checked_queries": sum(run["checked_queries"] for run in runs),
                                  "checked_mutations": sum(run["checked_mutations"] for run in runs)}
            for mode in CONTROL_MODES:
                values = [run[mode]["median_ms"] for run in runs]
                controls[str(size)][mode] = {"launch_medians_ms": values,
                    "median_ms": statistics.median(values) if values else None}
        result["controls"][label] = controls
        correctness = [row["records"][0] for row in selected if row["kind"] == "changes" and len(row["records"]) == 1]
        result["correctness"][label] = [{"ok": run.get("ok"), "assertions": run.get("assertions"),
            "passed": run.get("passed"), "failed": run.get("failed"),
            "failures": [item for item in run.get("rows", []) if not item["ok"]]} for run in correctness]
    if len(binaries) == 2:
        labels = list(binaries)
        reports = []
        for label in labels:
            candidates = [row["records"][0] for row in rows if row["label"] == label and
                          row["kind"] == "changes" and len(row["records"]) == 1]
            reports.append(candidates[0] if candidates else {})
        maps = [{(row["case"], row["check"]): row for row in report.get("rows", [])} for report in reports]
        for key in sorted(set(maps[0]) | set(maps[1])):
            before, after = maps[0].get(key), maps[1].get(key)
            if (before or {}).get("ok") != (after or {}).get("ok"):
                result["assertion_changes"].append({"case": key[0], "check": key[1],
                    labels[0]: before, labels[1]: after})
        result["time_ratios"] = {}
        for size in sorted(set(result["timings"][labels[0]]) & set(result["timings"][labels[1]]), key=int):
            if int(size) == 0:
                continue
            ratios = {}
            for mode in ("all_positions", "repeated_middle_position"):
                before = result["timings"][labels[0]][size][mode]["median_ms"]
                after = result["timings"][labels[1]][size][mode]["median_ms"]
                ratios[mode] = before / after if before and after else None
            result["time_ratios"][size] = ratios
        result["control_time_ratios"] = {}
        for size in sorted(set(result["controls"][labels[0]]) & set(result["controls"][labels[1]]), key=int):
            ratios = {}
            for mode in CONTROL_MODES:
                before = result["controls"][labels[0]][size][mode]["median_ms"]
                after = result["controls"][labels[1]][size][mode]["median_ms"]
                ratios[mode] = before / after if before and after else None
            result["control_time_ratios"][size] = ratios
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", action="append", type=parse_binary, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--font", type=Path, help="Pinned WPT Ahem.ttf, served read-only for the font load case")
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--sizes", type=int, nargs="+", default=[0, 1, 64, 256, 512, 2048])
    parser.add_argument("--control-sizes", type=int, nargs="+", default=[64, 512, 2048],
                        help="Label sizes for preparation/fallback controls")
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument("--only", choices=("all", "changes", "positions", "controls"), default="all")
    parser.add_argument("--binary-arg", action="append", default=[])
    parser.add_argument("--source-identity", type=Path, help="Optional JSON with exact source trees/build identities")
    args = parser.parse_args()
    binaries = dict(args.binary)
    if len(binaries) != len(args.binary):
        parser.error("Binary labels must be unique")
    if args.rounds < 1 or any(n not in (0, 1, 64, 128, 256, 512, 2048) for n in args.sizes):
        parser.error("Use at least one round and the supported fixture sizes")
    if any(n not in (64, 512, 2048) for n in args.control_sizes):
        parser.error("Control sizes must be 64, 512 or 2048")
    if args.only in ("all", "changes") and (not args.font or not args.font.is_file()):
        parser.error("The changes fixture requires --font pointing to pinned WPT Ahem.ttf")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    font = args.font.resolve() if args.font else None
    identity = {"binaries": {label: {"path": str(path), "sha256": digest(path)} for label, path in binaries.items()},
                "fixtures": {name: digest(ROOT / name) for name in ("positions.html", "changes.html", "controls.html", "empty.html", "run.py")},
                "font": {"path": str(font), "sha256": digest(font)} if font else None,
                "scope": "Focused warmed SVG text geometry API timings and mutation/fresh correctness; no whole-browser score claim.",
                "native_lock": str(LOCK), "source_identity": json.loads(args.source_identity.read_text()) if args.source_identity else None}
    write_json(out / "identity.json", identity)
    handler = functools.partial(Handler, font=font)
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    origin = f"http://127.0.0.1:{server.server_port}"
    rows = []
    try:
        for round_number in range(args.rounds):
            labels = list(binaries)
            if round_number % 2:
                labels.reverse()
            jobs = []
            if args.only in ("all", "changes") and round_number == 0:
                jobs.append(("changes", None))
            if args.only in ("all", "positions"):
                sizes = args.sizes if round_number % 2 == 0 else list(reversed(args.sizes))
                jobs.extend(("positions", size) for size in sizes)
            if args.only in ("all", "controls"):
                sizes = args.control_sizes if round_number % 2 == 0 else list(reversed(args.control_sizes))
                jobs.extend(("controls", size) for size in sizes)
            for kind, size in jobs:
                for label in labels:
                    name = f"round-{round_number + 1}-{label}-{kind}" + (f"-{size}" if size is not None else "")
                    url = f"{origin}/{kind}.html" + (f"?n={size}" if size is not None else "")
                    row = launch(binaries[label], url, out / name, args.timeout, args.binary_arg)
                    row.update(label=label, kind=kind, n=size, round=round_number + 1)
                    rows.append(row)
                    write_json(out / "all.json", {"identity": identity, "runs": rows})
                    write_json(out / "summary.json", summarize(rows, binaries))
                    records = row["records"]
                    print(json.dumps({"finished": name, "exit_code": row["exit_code"],
                        "records": len(records), "ok": records[0].get("ok") if len(records) == 1 else None,
                        "wall_s": row["wall_s"]}), flush=True)
                    if row["exit_code"] or len(records) != 1 or not row["png_exists"]:
                        raise SystemExit(f"Incomplete browser run: {out / name}")
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
    summary = summarize(rows, binaries)
    if summary["output_differences"]:
        raise SystemExit("Before/after output differences found; inspect summary.json output_differences")
    if summary["output_comparisons_pending"]:
        raise SystemExit("Before/after output comparison incomplete; inspect summary.json")
    if any(not row["records"][0].get("ok") for row in rows):
        raise SystemExit("Probe assertions failed; inspect summary.json and individual rows")


if __name__ == "__main__":
    main()
