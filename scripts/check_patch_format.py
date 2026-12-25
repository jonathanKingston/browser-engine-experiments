"""Check each Servo and Stylo patch with the upstream rustfmt settings."""
import argparse
import csv
import difflib
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
import tomllib

from parity import batches
from replay_servo import SOURCES
from servo_score import DATA, PINS
from setup import DATA as BLITZ, PINS as TABLES, ROOT, cached

# .cargo_vcs_info.json in the Stylo 0.26.0 package used by Blitz.
BLITZ_STYLO = "f8f9c17694db43ca9fa87c167ff2b0e482ddc846"
# UNSTABLE_RUSTFMT_ARGUMENTS in Servo's python/servo/testing_commands.py.
SERVO_CONFIG = ["unstable_features=true", "binop_separator=Back",
                "imports_granularity=Module", "group_imports=StdExternalCrate"]


def lines(text):
    """Split where Git does. str.splitlines also splits on form feeds and other separators."""
    return re.findall(r"[^\n]*\n|[^\n]+", text)


def edits(source, formatted):
    """Return rustfmt replacements keyed by zero-based source line ranges."""
    if source == formatted:
        return {}
    left = lines(source)
    right = lines(formatted)
    diff = difflib.SequenceMatcher(None, left, right, autojunk=False)
    return {(i, j): ("".join(left[i:j]), "".join(right[k:l]))
            for tag, i, j, k, l in diff.get_opcodes() if tag != "equal"}


def introduced(before, after, patch):
    """Allow the same edit only on the same untouched lines, accounting for shifts."""
    hunks = re.findall(r"^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", patch, re.MULTILINE)
    for (start, end), change in after.items():
        shift = 0
        for removed, line, added in hunks:
            count = int(added or 1)
            first = int(line) - (1 if count else 0)
            if end <= first and start < first:
                break
            if start < first + count or start == end == first:
                # The patch changed part of the range rustfmt would rewrite.
                shift = None
                break
            shift += int(removed or 1) - count
        if shift is None or before.get((start + shift, end + shift)) != change:
            yield start, change


def crate_edition(path, manifest):
    """Return the edition `cargo fmt` passes for a file: its crate's, which a workspace can supply.

    `manifest` returns the text of a Cargo.toml in the tree, or nothing when there is none.
    """
    for directory in PurePosixPath(path).parents:
        text = manifest(str(directory / "Cargo.toml"))
        package = tomllib.loads(text).get("package") if text else None
        if package is None:
            continue
        edition = package.get("edition", "2015")
        if isinstance(edition, dict):
            edition = tomllib.loads(manifest("Cargo.toml"))["workspace"]["package"]["edition"]
        return edition
    return "2024"  # Outside any crate. Servo's own edition.


def format_source(code, directory, servo, edition):
    args = ["rustfmt", "--edition", edition, "--config", "skip_children=true", "--emit", "stdout"]
    if servo:
        for value in SERVO_CONFIG:
            args.extend(["--config", value])
    return subprocess.check_output(args, input=code, cwd=directory, text=True)


def check_series(repo, revision, patches, servo=False):
    """Use a private Git index. Check the post-image before applying the next patch."""
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index"))
        # Git loads the index, with its 200,000 files, even for commands that only read objects.
        unindexed = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "missing"))

        def git(*options, env=unindexed):
            # Each patch writes the index twice. Its checksum takes longer than the patch.
            return subprocess.check_output(["git", "-c", "index.skipHash=true", *options],
                                           cwd=repo, env=env, text=True)

        manifests = {}

        def manifest(path):
            if path not in manifests:
                found = subprocess.run(["git", "show", f"{tree}:{path}"], cwd=repo, env=unindexed,
                                       text=True, stdout=subprocess.PIPE,
                                       stderr=subprocess.DEVNULL)
                manifests[path] = found.stdout if found.returncode == 0 else None
            return manifests[path]

        def diagnostics(blob, path, patch):
            if not blob.strip("0"):
                return {}
            code = git("cat-file", "blob", blob)
            try:
                return edits(code, format_source(code, tmp, servo, crate_edition(path, manifest)))
            except subprocess.CalledProcessError as error:
                raise ValueError(f"rustfmt failed on {path} at {patch.name}") from error

        (Path(tmp) / "rustfmt.toml").write_text(git("show", revision + ":rustfmt.toml"))
        git("read-tree", revision, env=env)
        tree = revision
        failures = 0
        checked = 0
        for patch, expected in patches:
            git("apply", "--cached", "--whitespace=error-all", patch, env=env)
            manifests.clear()  # A patch can add a crate or change its edition.
            parent, tree = tree, git("write-tree", env=env).strip()
            changes = git("diff", "--raw", "--no-abbrev", "--no-renames", "--diff-filter=AM", "-z",
                          parent, tree, "--", "*.rs").split("\0")
            if expected and tree != expected:
                raise ValueError(f"Unexpected tree after {patch.name}")
            for meta, path in zip(changes[::2], changes[1::2]):
                if path.endswith(".mako.rs"):
                    continue  # Rust templates contain embedded Python.
                checked += 1
                _, _, before, after, _ = meta.split()
                issues = diagnostics(after, path, patch)
                if not issues:
                    continue
                prior = diagnostics(before, path, patch)
                diff = git("diff", "--unified=0", before, after) if prior else ""
                new = list(introduced(prior, issues, diff))
                if new:
                    failures += 1
                    for line, (old, formatted) in new:
                        print(f"{patch.name} introduces a rustfmt change in {path}:{line + 1}")
                        print("".join(difflib.unified_diff(lines(old), lines(formatted),
                                                          path, "rustfmt")), end="")
        print(f"{repo.name}: {checked} Rust file changes, {failures} failures")
        return failures


def parity_patches():
    def rows(filename):
        with (BLITZ / "results" / filename).open() as stream:
            return list(csv.DictReader(stream))

    for row in rows("candidates/stages.csv"):
        if row["stage"] == "stylo":
            yield row["patch"]
    for filename in ("stages.csv", "fixes.csv"):
        for row in rows("coverage/" + filename):
            if row["stylo_patch"]:
                yield row["stylo_patch"]
    for batch in batches():
        for row in rows("parity/" + batch["stage"] + "/stages.csv"):
            for item in row["patches"].split():
                if item.startswith("stylo/"):
                    yield item.removeprefix("stylo/")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, help="existing servo, stylo and blitz-stylo clones")
    parser.add_argument("--project", choices=["servo", "blitz"], help="default checks both")
    args = parser.parse_args()

    def source(name, revision):
        if args.sources:
            return args.sources / name
        return cached(name, SOURCES[name.removeprefix("blitz-")], revision)

    failures = 0
    if args.project != "blitz":
        for name in ("servo", "stylo"):
            patches = [(DATA / stage["files"][name], stage["trees"][name])
                       for stage in PINS["patches"] if name in stage["files"]]
            failures += check_series(source(name, PINS[name]), PINS[name], patches, name == "servo")
    if args.project != "servo":
        repo = source("blitz-stylo", BLITZ_STYLO)
        tables = [s["stylo_patch"] for s in TABLES["patches"] if "stylo_patch" in s]
        for series in (tables, parity_patches()):
            patches = [(ROOT / "stylo/patches" / name, None) for name in series]
            failures += check_series(repo, BLITZ_STYLO, patches)
    if failures:
        raise SystemExit(f"New rustfmt differences in {failures} file changes")


if __name__ == "__main__":
    main()
