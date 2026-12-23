"""Replay Blitz on a clean checkout."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import textwrap

from setup import (BLITZ, CACHE, DATA, PINS, ROOT, TABLES, WPT, WPT_SUITES,
                   affected, cached, check_wpt, checkout, git)

# This URL never returned in the full run. Keep it visible as SKIP at every stage.
FULL_QUARANTINE = "webidl/ecmascript-binding/es-exceptions/exceptions.html"


def patch_stylo(engine, patch):
    """Use the locked crate in a disposable Cargo path override."""
    host = subprocess.check_output(["rustc", "--print", "host-tuple"], cwd=engine, text=True)
    metadata = subprocess.check_output(
        ["cargo", "metadata", "--locked", "--format-version", "1", "--filter-platform", host.strip()],
        cwd=engine)
    packages = [p for p in json.loads(metadata)["packages"] if p["name"] == "stylo"]
    if len(packages) != 1 or packages[0]["version"] != patch["stylo"]:
        raise SystemExit("Stylo version changed. Review the calc-size patches before replaying.")
    stylo = engine.parent / "stylo"
    shutil.copytree(Path(packages[0]["manifest_path"]).parent, stylo / "style")
    git(stylo, "init", "-q")
    git(stylo, "apply", "--whitespace=error-all", str(ROOT / "stylo/patches" / patch["file"]))
    # Cargo discovers this from the Blitz checkout, including for Clippy and --apply-only.
    config = engine.parent / ".cargo"
    config.mkdir()
    (config / "config.toml").write_text('paths = ["stylo/style"]\n')


def apply_patch(engine, patch, tracked):
    file = DATA / "patches" / patch["file"]
    print(f"Applying {file.name}", flush=True)
    git(engine, "apply", "--index", "--whitespace=error-all", str(file))
    git(engine, "diff", "--cached", "--check")
    tree = git(engine, "write-tree")
    if not tracked and tree != patch["tree"]:
        raise SystemExit(f"Unexpected tree for {file.name}: {tree}")
    return tree


def stages(engine, tracked):
    yield "upstream"
    # The new Stylo enum variants and the matching Blitz conversions build together.
    patch_stylo(engine, PINS["calc_size"])
    print("calc_size", apply_patch(engine, PINS["calc_size"], tracked), flush=True)
    for patch in PINS["patches"]:
        apply_patch(engine, patch, tracked)
        yield patch["stage"]


def suites_for(name):
    if name in WPT_SUITES:
        return {name: WPT_SUITES[name]}
    if name == "affected":
        return {"affected": affected()}
    samples = {"tables": TABLES, "related": (DATA / "related.txt").read_text().splitlines()}
    return samples if name == "all" else {name: samples[name]}


@contextmanager
def runner_quarantine(engine, meta):
    # Blitz compiles the quarantine into the runner. Restore it before applying the next patch.
    if "full" not in meta["suites"]:
        yield
        return
    file = engine / "wpt/runner/timeout-quarantine.txt"
    original = file.read_bytes()
    if any(line.startswith(FULL_QUARANTINE + " ") for line in original.decode().splitlines()):
        yield
        return
    entry = FULL_QUARANTINE + " unbounded-job-execution"
    meta["quarantine"] = [entry]
    try:
        file.write_bytes(original.rstrip(b"\n") + f"\n{entry}\n".encode())
        yield
    finally:
        file.write_bytes(original)


def replay(args, out, work):
    engine = work / "blitz"
    source = str(args.blitz_source.resolve()) if args.blitz_source else BLITZ
    if not args.blitz_source and not args.track:
        source = cached("blitz", BLITZ, PINS["blitz"])
    base = checkout(engine, source, "main" if args.track else PINS["blitz"])
    pin = (engine / "wpt/WPT_COMMIT").read_text().strip()
    if not args.track and (base != PINS["blitz"] or pin != PINS["wpt"]):
        raise SystemExit("Unexpected Blitz or WPT revision")
    revision = PINS["wpt"] if args.fixed_wpt else pin
    print(f"Blitz {base}  WPT {revision}", flush=True)
    if args.apply_only:
        for name in stages(engine, args.track):
            print(name, git(engine, "write-tree"))
        return

    full = args.suite in WPT_SUITES
    cache = "wpt-full" if full else "wpt"
    wpt = args.wpt_dir.resolve() if args.wpt_dir else cached(cache, WPT, revision)
    check_wpt(wpt, revision, full=full)
    env = dict(os.environ, WPT_DIR=str(wpt), RAYON_NUM_THREADS="8",
               CARGO_TARGET_DIR=str(CACHE / "target"), CARGO_PROFILE_RELEASE_OPT_LEVEL="1",
               CARGO_PROFILE_RELEASE_CODEGEN_UNITS="64", CARGO_PROFILE_RELEASE_INCREMENTAL="true")
    build = ["cargo", "build", "--release", "--locked", "-p", "wpt",
             "--no-default-features", "--features", "cpu"]
    suites = suites_for(args.suite)
    meta = {"blitz": base, "wpt": revision, "platform": platform.platform(),
            "rust": subprocess.check_output(["rustc", "-V"], text=True, cwd=engine).strip(),
            "calc_size": PINS["calc_size"], "trees": {}, "suites": suites, "renderer": "vello-cpu"}
    runner = [str(CACHE / "target/release/wpt"), "--renderer", meta["renderer"]]

    for stage in stages(engine, args.track):
        meta["trees"][stage] = git(engine, "write-tree")
        if stage != "upstream":
            files = git(engine, "diff", "--cached", "--name-only", "--", "*.rs").splitlines()
            subprocess.run(["rustfmt", "--edition", "2024", "--check", "--config",
                            "skip_children=true", *files], cwd=engine, check=True)
        print(f"Building {stage}", flush=True)
        with runner_quarantine(engine, meta):
            (out / "run.json").write_text(json.dumps(meta, indent=2) + "\n")
            subprocess.run(build, cwd=engine, env=env, check=True)
        for suite, paths in suites.items():
            dest = out / "reports" / suite
            dest.mkdir(parents=True, exist_ok=True)
            log = dest / (stage + ".log")
            print(f"Running {suite} ({log})", flush=True)
            with log.open("w") as stream:
                subprocess.run(runner + paths, cwd=engine, env=env, stdout=stream,
                               stderr=subprocess.STDOUT, check=True)
            # Blitz deletes wpt/output at the beginning of every invocation.
            output = engine / "wpt/output"
            shutil.copyfile(output / "wptreport.json", dest / (stage + ".json"))
            if args.images and suite in ("tables", "affected", *WPT_SUITES):
                output.rename(out / stage)
    if args.lint:
        lint(engine, env, files)
    compare = [sys.executable, str(ROOT / "scripts/compare.py"), str(out)]
    if args.exact:
        compare.append("--exact")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary:
        return subprocess.call(compare)
    result = subprocess.run(compare, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(result.stdout, end="")
    with open(summary, "a") as stream:
        print("### Blitz WPT comparison\n", file=stream)
        stream.write(textwrap.indent(result.stdout, "    "))
    return result.returncode


def lint(engine, env, files):
    # Blitz already has warnings outside the patch. Keep diagnostics on changed files strict.
    cmd = ["cargo", "clippy", "--release", "--locked", "--no-deps", "--no-default-features",
           "-p", "wpt", "-p", "blitz-dom", "-p", "blitz-paint", "-p", "stylo_taffy",
           "--features", "wpt/cpu", "--message-format=json"]
    result = subprocess.run(cmd, cwd=engine, env=env, stdout=subprocess.PIPE, text=True)
    warnings = []
    for line in result.stdout.splitlines():
        msg = json.loads(line).get("message")
        if msg and (msg["level"] == "error" or (msg["level"] == "warning" and
                any(span["file_name"] in files for span in msg["spans"] if span["is_primary"]))):
            warnings.append(msg["rendered"])
    if result.returncode or warnings:
        raise SystemExit("Clippy failed. " + "".join(warnings))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="new directory, defaults to .runs/<id>")
    parser.add_argument("--suite", choices=["affected", "tables", "related", "all", *WPT_SUITES],
                        default="affected", help="all runs both table samples, wpt runs CSS and SVG, "
                        "full runs Blitz's full WPT selection")
    parser.add_argument("--apply-only", action="store_true", help="leave a patched Blitz checkout")
    parser.add_argument("--blitz-source", type=Path, help="fetch from a local Git repo")
    parser.add_argument("--wpt-dir", type=Path, help="reuse a clean WPT checkout")
    parser.add_argument("--track", action="store_true", help="test Blitz main with its WPT pin")
    parser.add_argument("--fixed-wpt", action="store_true", help="keep the historical WPT on main")
    parser.add_argument("--lint", action="store_true", help="run Clippy on affected crates")
    parser.add_argument("--images", action="store_true", help="keep images except for the related sample")
    parser.add_argument("--exact", action="store_true", help="match all saved statuses")
    args = parser.parse_args()
    if args.fixed_wpt and not args.track:
        parser.error("--fixed-wpt requires --track")
    if args.track and args.exact:
        parser.error("Use --exact only for historical replay")
    if args.out:
        out = args.out.resolve()
        out.mkdir(parents=True, exist_ok=False)
    else:
        (ROOT / ".runs").mkdir(exist_ok=True)
        out = Path(tempfile.mkdtemp(dir=ROOT / ".runs"))
    print(f"Output {out}", flush=True)
    if args.apply_only:
        return replay(args, out, out)
    with tempfile.TemporaryDirectory(dir=out) as work:
        return replay(args, out, Path(work))


if __name__ == "__main__":
    sys.exit(main())
