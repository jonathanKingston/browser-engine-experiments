"""Prepare the pinned 0020 candidate and replay exact WPT selections."""
from contextlib import contextmanager
import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from compare import SAVED
from run import runner_quarantine
from setup import BLITZ, PINS, ROOT, cached, checkout, git

# Keep this comparison on the same branches of the table patches as the full 0020 report.
BASE = "9308f3d6ee47477c13f52f996d8a025b25218ff6"
STAGES = {
    "0020": ("0020-cyclic-counter-styles.patch", "aa42d1beca64e9b9a5dd969a6324d50f1ae7b90f"),
}
PATCHES = ROOT / "blitz/patches"


def apply(repo, file):
    git(repo, "apply", "--index", "--whitespace=error-all", file)
    git(repo, "diff", "--cached", "--check")


def prepare(out):
    engine = out / "blitz"
    checkout(engine, cached("blitz", BLITZ, PINS["blitz"]), PINS["blitz"])
    if (engine / "wpt/WPT_COMMIT").read_text().strip() != PINS["wpt"]:
        raise ValueError("Unexpected WPT pin")
    # Use the historical 0001 and 0002 independently of the current default replay.
    with (SAVED / "candidates/stages.csv").open() as stream:
        for row in csv.DictReader(stream):
            patch = row["patch"]
            if not patch or row["stage"] == "stylo":
                continue
            file = PATCHES / patch
            if patch.startswith(("0001-", "0002-")):
                file = out / patch
                file.write_bytes(subprocess.check_output(
                    ["git", "show", f"{BASE}:blitz/patches/{patch}"], cwd=ROOT))
            apply(engine, file)
            if patch == STAGES["0020"][0]:
                break
    if git(engine, "write-tree") != STAGES["0020"][1]:
        raise ValueError("Unexpected 0020 tree")

    host = subprocess.check_output(["rustc", "--print", "host-tuple"], cwd=engine, text=True)
    meta = subprocess.check_output(["cargo", "metadata", "--locked", "--format-version", "1",
                                    "--filter-platform", host.strip()], cwd=engine)
    [stylo] = [p for p in json.loads(meta)["packages"]
               if p["name"] == "stylo" and p["version"] == "0.26.0"]
    repo = out / "stylo"
    shutil.copytree(Path(stylo["manifest_path"]).parent, repo / "style")
    git(repo, "init", "-q")
    parser = "style/stylesheets/rule_parser.rs"
    git(repo, "add", parser)
    apply(repo, ROOT / "stylo/patches/0001-enable-counter-style.patch")
    if git(repo, "rev-parse", ":" + parser) != "07f87b7af43491613632b77375c44d6223470f37":
        raise ValueError("Unexpected patched Stylo parser")
    (out / "stylo.toml").write_text("paths = " + json.dumps([str(repo / "style")]) + "\n")
    return engine


@contextmanager
def filter_runner(engine):
    # Filter manifest URLs, including query strings, after Blitz's normal exclusions.
    # Passing 53k paths as globs exceeds ARG_MAX and can select sibling variants.
    file = engine / "wpt/runner/src/main.rs"
    original = file.read_text()
    old = "    let test_paths = collect_tests(&wpt_dir, suites);"
    new = """    let mut test_paths = collect_tests(&wpt_dir, suites);
    if let Some(path) = env::var_os("BLITZ_TEST_URLS") {
        let list = fs::read_to_string(path).unwrap();
        let urls: std::collections::HashSet<_> = list.lines().collect();
        test_paths.retain(|t| urls.contains(t.url.as_str()));
        assert_eq!(test_paths.len(), urls.len());
    }"""
    if original.count(old) != 1:
        raise ValueError("Blitz test selection changed")
    with runner_quarantine(engine, {"suites": {"full": ["full"]}}):
        try:
            file.write_text(original.replace(old, new))
            yield
        finally:
            file.write_text(original)


def status_digest(report):
    # Ignore timestamps, diagnostics and run order. Preserve subtest order and duplicates.
    return hashlib.sha256(json.dumps(report, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
