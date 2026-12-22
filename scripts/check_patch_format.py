"""Check each Servo and Stylo patch with the upstream rustfmt settings."""
import argparse
import csv
import difflib
import os
from pathlib import Path
import re
import subprocess
import tempfile

from parity import batches
from replay_servo import SOURCES
from servo_score import DATA, PINS
from setup import DATA as BLITZ, PINS as TABLES, ROOT, cached

# .cargo_vcs_info.json in the Stylo 0.26.0 package used by Blitz.
BLITZ_STYLO = "f8f9c17694db43ca9fa87c167ff2b0e482ddc846"
# UNSTABLE_RUSTFMT_ARGUMENTS in Servo's python/servo/testing_commands.py.
SERVO_CONFIG = ["unstable_features=true", "binop_separator=Back",
                "imports_granularity=Module", "group_imports=StdExternalCrate"]


def edits(source, formatted):
    """Return rustfmt replacements keyed by zero-based source line ranges."""
    if source == formatted:
        return {}
    left = source.splitlines(keepends=True)
    right = formatted.splitlines(keepends=True)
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


def format_source(code, directory, servo):
    args = ["rustfmt", "--edition", "2024", "--config", "skip_children=true", "--emit", "stdout"]
    if servo:
        for value in SERVO_CONFIG:
            args.extend(["--config", value])
    return subprocess.check_output(args, input=code, cwd=directory, text=True)


def check_series(repo, revision, patches, servo=False):
    """Use a private Git index. Check the post-image before applying the next patch."""
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index"))

        def git(*options):
            return subprocess.check_output(["git", *options], cwd=repo, env=env, text=True)

        def diagnostics(blob):
            if not blob.strip("0"):
                return {}
            code = git("cat-file", "blob", blob)
            return edits(code, format_source(code, tmp, servo))

        (Path(tmp) / "rustfmt.toml").write_text(git("show", revision + ":rustfmt.toml"))
        git("read-tree", revision)
        tree = revision
        failures = 0
        checked = 0
        for patch, expected in patches:
            git("apply", "--cached", "--whitespace=error-all", patch)
            changes = git("diff", "--cached", "--raw", "--no-abbrev", "--no-renames",
                          "--diff-filter=AM", "-z", tree, "--", "*.rs").split("\0")
            tree = git("write-tree").strip()
            if expected and tree != expected:
                raise ValueError(f"Unexpected tree after {patch.name}")
            for meta, path in zip(changes[::2], changes[1::2]):
                if path.endswith(".mako.rs"):
                    continue  # Rust templates contain embedded Python.
                checked += 1
                _, _, before, after, _ = meta.split()
                issues = diagnostics(after)
                if not issues:
                    continue
                prior = diagnostics(before)
                diff = git("diff", "--unified=0", before, after) if prior else ""
                new = list(introduced(prior, issues, diff))
                if new:
                    failures += 1
                    for line, (old, formatted) in new:
                        print(f"{patch.name} introduces a rustfmt change in {path}:{line + 1}")
                        print("".join(difflib.unified_diff(old.splitlines(True), formatted.splitlines(True),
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
