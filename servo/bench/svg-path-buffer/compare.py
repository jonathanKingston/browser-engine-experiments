"""Build two svgtypes sources, compare their exact output, then interleave timings.

Only parser work is timed. This does not measure browser layout or painting.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import statistics
import subprocess
import time

HERE = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def corpus():
    paths = [
        "", " ", "M", "L0 0", "M0 0 A", "M0 0 A1 1 0 2 0 1 1",
        "M0 0 L1", "M0 0 L1 2 rubbish", "M0 0 M1 2", "M-0 -0 L0 -0",
        "M10 20 L30 40 Z Z Z", "M10 20 L30 40 Z L50 60",
        "M10 20Z m1 2 l3 4 z h5 v6", "M0 0 C1 2 3 4 5 6 S7 8 9 10",
        "M0 0 Q1 2 3 4 T5 6 t7 8", "M1 5 A5 5 0 0 1 3 1 s3 2 8 2",
        "M1 5 A5 5 0 0 1 3 1 t8 2", "M0 0 A0 10 0 0 1 10 20",
        "M0 0 A10 0 0 0 1 10 20", "M10 20 A10 10 0 1 1 10 20",
        "M0 0 A-5 -8 30 1 1 20 30", "M0 0 A1e-300 1e-300 0 0 1 1e-300 0",
        "M0 0 A1e309 1 0 0 1 1 2", "M0 0 A1 1 NaN 0 0 1 2",
    ]
    for radius in ("1e-38", "1e-12", "1", "10", "1e6", "1e12", "1e18"):
        for large in (0, 1):
            for sweep in (0, 1):
                paths.append(f"M{radius} 0 A{radius} {radius} 0 {large} {sweep} -{radius} 0 l7 -11 s3 4 5 6 t7 8 z")
        paths.append(f"M0 0 a{radius} {radius} 45 1 1 1 2 a{radius} {radius} 90 0 0 -1 -2 Z a{radius} {radius} 0 0 1 2 3")
    rng = random.Random(0x5A6B0F)
    for _ in range(160):
        pieces = [f"M{rng.randrange(-100, 100)} {rng.randrange(-100, 100)}"]
        for _ in range(12):
            values = [rng.randrange(-100, 100) for _ in range(6)]
            kind = rng.choice("AaLlCcSsQqTtHhVvZ")
            if kind in "Aa":
                pieces.append(f"{kind}{rng.randrange(0, 1000)} {rng.randrange(0, 1000)} {rng.randrange(-360, 360)} {rng.randrange(2)} {rng.randrange(2)} {values[0]} {values[1]}")
            else:
                n = {"l": 2, "c": 6, "s": 4, "q": 4, "t": 2, "h": 1, "v": 1, "z": 0}[kind.lower()]
                pieces.append(kind + " ".join(map(str, values[:n])))
        paths.append(" ".join(pieces))
    # Cloning after MoveTo, after the first arc curve, and within a longer drain
    # exercises the backing buffer in states that whole-path checks miss.
    return "".join(f"case-{i:03d}-clone-{at}\t{at}\t{path}\n"
                   for i, path in enumerate(paths) for at in (0, 1, 2, 3, 7))


def build(source, out, label, cargo, config):
    project = out / "builds" / label
    project.mkdir(parents=True, exist_ok=True)
    manifest = project / "Cargo.toml"
    manifest.write_text(
        '[package]\nname = "svg-path-buffer"\nversion = "0.0.0"\nedition = "2024"\n'
        '[workspace]\n[dependencies]\n'
        f'svgtypes = {{ path = {json.dumps(str(source))} }}\n'
        'kurbo = "=0.13.1"\n'
        '[[bin]]\nname = "svg-path-buffer"\n'
        f'path = {json.dumps(str(HERE / "probe.rs"))}\n'
        '[profile.release]\ncodegen-units = 1\nincremental = false\n')
    command = [cargo, "build", "--offline", "--release", "--manifest-path", str(manifest),
               "--target-dir", str(project / "target")]
    if config:
        command.extend(["--config", str(config)])
    with (project / "build.log").open("w") as log:
        subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
    metadata_command = [cargo, "metadata", "--offline", "--format-version", "1", "--manifest-path", str(manifest)]
    if config:
        metadata_command.extend(["--config", str(config)])
    metadata = json.loads(subprocess.check_output(metadata_command, text=True))
    package = next(p for p in metadata["packages"] if p["name"] == "svgtypes")
    if Path(package["manifest_path"]).resolve() != source / "Cargo.toml":
        raise ValueError(f"{label} selected another svgtypes source: {package['manifest_path']}")
    binary = project / "target/release/svg-path-buffer"
    return binary, {"source": str(source), "manifest": str(manifest), "build_command": command,
                    "path_rs_sha256": digest(source / "src/path.rs"),
                    "lock_sha256": digest(project / "Cargo.lock"),
                    "binary_sha256": digest(binary),
                    "packages": [{"name": p["name"], "version": p["version"], "source": p["source"]}
                                 for p in metadata["packages"]]}


def run(binary, arguments, timeout):
    command = [str(binary), *arguments]
    started = time.monotonic()
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "timeout_s": timeout, "command": command}
    record = {"status": "ok" if result.returncode == 0 else "error", "command": command,
              "wall_s": time.monotonic() - started, "stderr": result.stderr}
    if result.returncode:
        record.update(returncode=result.returncode, stdout=result.stdout)
    else:
        record.update(json.loads(result.stdout))
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, required=True, help="svgtypes package directory")
    parser.add_argument("--after", type=Path, required=True, help="svgtypes package directory")
    parser.add_argument("--out", type=Path, required=True, help="new result directory")
    parser.add_argument("--cargo", default="cargo")
    parser.add_argument("--config", type=Path, help="optional Cargo configuration for both builds")
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--timeout", type=float, default=5, help="seconds per timed process")
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--radii", nargs="+", default=["1", "10", "1e6", "1e12", "1e18", "1e24", "1e30"])
    args = parser.parse_args()
    if args.rounds < 1 or args.timeout <= 0:
        parser.error("rounds and timeout must be positive")
    try:
        if any(not math.isfinite(float(radius)) or float(radius) <= 0 for radius in args.radii):
            raise ValueError
    except ValueError:
        parser.error("timed radii must be finite positive numbers")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    document = {"probe_sha256": digest(HERE / "probe.rs"),
                "driver_sha256": digest(Path(__file__)), "host": platform.platform(),
                "rustc": subprocess.check_output(["rustc", "-Vv"], text=True),
                "rustup_toolchain": os.environ.get("RUSTUP_TOOLCHAIN"), "builds": {}, "samples": []}
    binaries = {}
    for label in ("before", "after"):
        binaries[label], document["builds"][label] = build(
            getattr(args, label).resolve(), out, label, args.cargo, args.config and args.config.resolve())
    # Both builds must resolve exactly the same third-party dependencies.
    if document["builds"]["before"]["packages"] != document["builds"]["after"]["packages"]:
        raise ValueError("the two probes resolved different dependencies")
    cases = corpus().encode()
    (out / "corpus.tsv").write_bytes(cases)
    outputs = {}
    for label, binary in binaries.items():
        result = subprocess.run([str(binary), "check"], input=cases, capture_output=True, timeout=60)
        (out / f"{label}-check.stderr").write_bytes(result.stderr)
        result.check_returncode()
        outputs[label] = result.stdout
        (out / f"{label}.bin").write_bytes(result.stdout)
    if outputs["before"] != outputs["after"]:
        raise ValueError("parser output differs; compare before.bin and after.bin")
    document["validation"] = {"cases": len(cases.splitlines()), "exact_bytes": len(outputs["before"]),
                              "output_sha256": hashlib.sha256(outputs["before"]).hexdigest(), "equal": True}
    print(f"Exact output matches for {document['validation']['cases']} paths and clone positions.", flush=True)
    # Huge baseline cases may be too slow to compare directly. Independently
    # check all candidate curves against kurbo, with the original 0.1 tolerance.
    document["oracles"] = []
    for radius in ("1e24", "1e30", "1e38"):
        record = run(binaries["after"], ["oracle", radius], max(args.timeout, 30))
        document["oracles"].append({"radius": radius, **record})
        (out / "results.json").write_text(json.dumps(document, indent=2) + "\n")
        if record["status"] != "ok":
            raise ValueError(f"candidate curve oracle failed for {radius}; see results.json")
    if args.validate_only:
        return
    for radius in args.radii:
        size = float(radius)
        if size <= 1e6:
            iterations = 100_000
        elif size <= 1e12:
            iterations = 10_000
        elif size <= 1e18:
            iterations = 100
        elif size <= 1e24:
            iterations = 3
        else:
            iterations = 1
        completed = {}
        for round_number in range(args.rounds):
            order = ("before", "after") if round_number % 2 == 0 else ("after", "before")
            for label in order:
                record = run(binaries[label], ["bench", radius, str(iterations)], args.timeout)
                sample = {"label": label, "radius": radius, "round": round_number + 1, **record}
                document["samples"].append(sample)
                (out / "results.json").write_text(json.dumps(document, indent=2) + "\n")
                if record["status"] == "error":
                    raise ValueError(f"{label} probe failed; see results.json")
                if record["status"] == "ok":
                    completed.setdefault(label, []).append(record)
                print(label, radius, record["status"], record.get("elapsed_ns", ""), flush=True)
        if set(completed) == {"before", "after"}:
            records = completed["before"] + completed["after"]
            if len({(row["segments"], row["last"]) for row in records}) != 1:
                raise ValueError(f"timed processes did different work at {radius}")
            medians = {label: statistics.median(row["elapsed_ns"] / row["iterations"] for row in rows)
                       for label, rows in completed.items()}
            print(radius, "median ns per parse:", medians, flush=True)
    # Record the extreme's timeout as such, without inventing a speedup ratio.
    for label in ("before", "after"):
        record = run(binaries[label], ["bench", "1e38", "1"], args.timeout)
        document["samples"].append({"label": label, "radius": "1e38", "round": 1, **record})
        (out / "results.json").write_text(json.dumps(document, indent=2) + "\n")
        if record["status"] == "error":
            raise ValueError(f"{label} extreme probe failed; see results.json")


if __name__ == "__main__":
    main()
