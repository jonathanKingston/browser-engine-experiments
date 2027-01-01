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

from setup import (BLITZ, CACHE, DATA, PINS, ROOT, TABLES, WPT, WPT_PATHS, WPT_STAGES,
                   affected, cached, check_wpt, checkout, copy_stylo, git)

# This URL never returned in the full run. Keep it visible as SKIP at every stage.
FULL_QUARANTINE = "webidl/ecmascript-binding/es-exceptions/exceptions.html"


def apply_table_style(engine, patch):
    repo = copy_stylo(engine, engine.parent)
    file = ROOT / "stylo/patches" / patch["stylo_patch"]
    # Verify only the patched files, independent of registry metadata.
    paths = [line.split("\t", 2)[2] for line in git(repo, "apply", "--numstat", file).splitlines()]
    git(repo, "add", "--", *paths)
    git(repo, "apply", "--index", "--whitespace=error-all", file)
    if git(repo, "write-tree") != patch["stylo_tree"]:
        raise ValueError(f"Unexpected Stylo tree for {file.name}")
    # Put this beside the scratch checkout so builds and Clippy see the
    # same dependency without editing Blitz's manifest or lockfile.
    config = engine.parent / ".cargo/config.toml"
    config.parent.mkdir()
    config.write_text("paths = " + json.dumps([str(repo / "style")]) + "\n")


def stages(engine, tracked, suite="affected"):
    yield "upstream"
    for patch in PINS["patches"]:
        if suite == "wpt" and patch["stage"] not in WPT_STAGES:
            break
        if "stylo_patch" in patch:
            apply_table_style(engine, patch)
        for name in [patch["file"], *patch.get("fixes", [])]:
            file = DATA / "patches" / name
            print(f"Applying {file.name}", flush=True)
            git(engine, "apply", "--index", "--whitespace=error-all", str(file))
        git(engine, "diff", "--cached", "--check")
        tree = git(engine, "write-tree")
        if not tracked and tree != patch["tree"]:
            raise SystemExit(f"Unexpected tree for {file.name}: {tree}")
        yield patch["stage"]


def suites_for(name):
    if name == "wpt":
        return {"wpt": WPT_PATHS}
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
        for name in stages(engine, args.track, args.suite):
            print(name, git(engine, "write-tree"))
        return

    full = args.suite == "wpt"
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
            "trees": {}, "suites": suites, "renderer": "vello-cpu"}
    runner = [str(CACHE / "target/release/wpt"), "--renderer", meta["renderer"]]

    for stage in stages(engine, args.track, args.suite):
        meta["trees"][stage] = git(engine, "write-tree")
        (out / "run.json").write_text(json.dumps(meta, indent=2) + "\n")
        if stage != "upstream":
            files = git(engine, "diff", "--cached", "--name-only", "--", "*.rs").splitlines()
            subprocess.run(["rustfmt", "--edition", "2024", "--check", "--config",
                            "skip_children=true", *files], cwd=engine, check=True)
        print(f"Building {stage}", flush=True)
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
            if args.images and suite in ("tables", "affected", "wpt"):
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
    parser.add_argument("--suite", choices=["affected", "tables", "related", "all", "wpt"],
                        default="affected", help="all runs both table samples, wpt runs CSS and SVG")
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
