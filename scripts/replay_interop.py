"""Replay the Blitz candidates on URLs passed in full by at least two browsers."""
import argparse
from collections import Counter
from contextlib import contextmanager
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from compare import SAVED, outcomes, read_report
from interop import DATA, load_browsers, shared_results
from run import runner_quarantine
from setup import BLITZ, PINS, ROOT, WPT, cached, check_wpt, checkout, git

# Keep this comparison on the same branches of the table patches as the full 0020 report.
BASE = "9308f3d6ee47477c13f52f996d8a025b25218ff6"
STAGES = {
    "0020": ("0020-cyclic-counter-styles.patch", "aa42d1beca64e9b9a5dd969a6324d50f1ae7b90f"),
    "0021": ("0021-detached-stylesheets.patch", "bae4855ee1d12bbf49cc390299d309f9afa14fe7"),
    "0022": ("0022-font-synthesis-style.patch", "ae6317cceba5c8af3fbcbf47df7adf8f77689109"),
    "0023": ("0023-first-letter.patch", "3656eac2fa0c1d4238a3a50c87c60f57c21b133e"),
}
PATCHES = ROOT / "blitz/patches"


def selection(raw):
    baseline = read_report(SAVED / "full/0020.json.gz", PINS["blitz"], PINS["wpt"])
    inventory = baseline.keys() | set((SAVED / "full/omitted.txt").read_text().splitlines())
    browsers = load_browsers(raw, inventory)
    chosen = {}
    for test in sorted(inventory):
        voters, names = shared_results(browsers, test)
        if len(voters) >= 2:
            chosen[test] = voters, names
    return chosen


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


def stages(engine):
    for stage, (file, tree) in STAGES.items():
        if stage != "0020":
            apply(engine, PATCHES / file)
        if stage == "0021":
            # Only 0020 supplies the extra CSSOM setter for counter descriptors.
            apply(engine, PATCHES / "interop/0021-counter-descriptors.patch")
        if git(engine, "write-tree") != tree:
            raise ValueError(f"Unexpected tree after {file}")
        yield stage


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


def replay(out, chosen):
    engine = prepare(out)
    wpt = check_wpt(cached("wpt-full", WPT, PINS["wpt"]), PINS["wpt"], full=True)
    target = out / "target"
    urls = out / "urls.txt"
    urls.write_text("".join(test + "\n" for test in sorted(chosen)))
    env = dict(os.environ, WPT_DIR=str(wpt), CARGO_TARGET_DIR=str(target),
               RAYON_NUM_THREADS="8", RUST_LOG="warn,xml5ever=error", BLITZ_TEST_URLS=str(urls),
               CARGO_PROFILE_RELEASE_OPT_LEVEL="1", CARGO_PROFILE_RELEASE_INCREMENTAL="true",
               CARGO_PROFILE_RELEASE_CODEGEN_UNITS="64")
    for stage in stages(engine):
        dest = out / stage
        dest.mkdir()
        print(f"Running {stage} on {len(chosen)} URLs", flush=True)
        with filter_runner(engine):
            subprocess.run(["cargo", "--config", out / "stylo.toml", "build", "--release",
                            "--locked", "-p", "wpt", "--no-default-features", "--features", "cpu"],
                           cwd=engine, env=env, check=True)
        with (dest / "full.log").open("w") as log:
            subprocess.run([target / "release/wpt", "--renderer", "vello-cpu", "full", "--verbose"],
                           cwd=engine, env=env, check=True, stdout=log, stderr=subprocess.STDOUT)
        (engine / "wpt/output").rename(dest / "full")


def read_stage(folder, chosen):
    report = read_report(folder / "full/wptreport.json", PINS["blitz"], PINS["wpt"])
    # The runner logs a skip and omits the corresponding JSON row for non-UTF-8 tests.
    missing = chosen.keys() - report.keys()
    omitted = set((SAVED / "full/omitted.txt").read_text().splitlines()) & chosen.keys()
    if report.keys() - chosen.keys() or missing != omitted:
        raise ValueError(f"Unexpected report selection in {folder}")
    log = (folder / "full.log").read_text(errors="replace").partition("Ordered Results")[0]
    # The warning only names the source file. The progress line includes each query variant.
    skipped = set(re.findall(r"SKIP \(0/0\) (.+) \(\d+ms\)", log))
    if missing - skipped:
        raise ValueError(f"Missing logged skips in {folder}: {missing - skipped}")
    return report


def transitions(before, after, chosen):
    if before.keys() != after.keys():
        raise ValueError("Stage URL sets differ")
    for test in sorted(before):
        if before[test] == after[test]:
            continue
        voters, names = chosen[test]
        old = dict(outcomes(test, before[test]))
        new = dict(outcomes(test, after[test]))
        for key in sorted(old.keys() | new.keys()):
            _, name, instance = key
            if old.get(key) == new.get(key):
                continue
            if instance and (name, instance) not in names:
                # Never silently drop a regression just because a name lacked votes.
                raise ValueError(f"Review unconfirmed transition {key}: {old.get(key)} → {new.get(key)}")
            yield test, " ".join(voters), name, instance, old.get(key, ""), new.get(key, "")


def image_delta(previous, current, test):
    def pair(folder):
        return [(folder / "full" / (test + suffix)).read_bytes()
                for suffix in ("-test.png", "-ref.png")]
    old, ref = pair(previous)
    new, new_ref = pair(current)
    return [int(old != new), int(ref != new_ref), int(new == ref), int(new == new_ref)]


def save(path, header, rows):
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header.split())
        writer.writerows(rows)


def status_digest(report):
    # Ignore timestamps, diagnostics and run order. Preserve subtest order and duplicates.
    return hashlib.sha256(json.dumps(report, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def summarize(out, chosen):
    summary, changes, images = [], [], []
    previous = None
    # Recheck stable controls too, even if a trial regression has no status delta.
    with (DATA / "losses.csv").open() as stream:
        controls = {row["test"] for row in csv.DictReader(stream) if row["probe"] == "letter"}
    controls.update({
        "css/css-backgrounds/background-image-first-letter.html",
        "css/css-backgrounds/background-attachment-fixed-inline-scrolled.html",
        "css/css-backgrounds/background-clip/clip-border-area-box-decoration-break.html",
    })
    for stage, (file, tree) in STAGES.items():
        report = read_stage(out / stage, chosen)
        counts = Counter(status for status, _ in report.values())
        gains = Counter()
        if previous:
            visual = set(controls) if stage == "0023" else set()
            for row in transitions(before, report, chosen):
                test, _, _, instance, old, new = row
                changes.append([stage, *row])
                gains[bool(instance), "gained"] += new == "PASS"
                gains[bool(instance), "lost"] += old == "PASS"
                if not instance and (out / stage / "full" / (test + "-ref.png")).exists():
                    visual.add(test)
            for test in sorted(visual):
                images.append([stage, test, before[test][0], report[test][0],
                               *image_delta(out / previous, out / stage, test)])
        # Preserve a digest of every status and subtest in addition to the individual deltas.
        summary.append([stage, file, tree, len(chosen), len(report), counts["PASS"], counts["FAIL"],
                        counts["TIMEOUT"], counts["CRASH"], counts["SKIP"],
                        gains[False, "gained"], gains[False, "lost"],
                        gains[True, "gained"], gains[True, "lost"], status_digest(report)])
        previous, before = stage, report
    save(out / "omitted.csv", "test passers", (
        (test, " ".join(chosen[test][0])) for test in sorted(chosen.keys() - before.keys())))
    save(out / "stages.csv", "stage patch tree selected reported pass fail timeout crash skip "
         "urls_gained urls_lost named_gained named_lost statuses_sha256", summary)
    save(out / "changes.csv", "stage test passers subtest instance before after", changes)
    save(out / "images.csv", "stage test before after test_changed reference_changed "
         "matches_previous_reference matches_current_reference", images)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="new run directory")
    parser.add_argument("--raw", type=Path, default=ROOT / ".runs/interop",
                        help="directory with four compressed reports from interop/runs.json")
    parser.add_argument("--summarize", action="store_true", help="reuse an existing run")
    args = parser.parse_args()
    out = args.out.resolve()
    if not args.summarize:
        out.mkdir(parents=True)
    chosen = selection(args.raw)
    if not args.summarize:
        replay(out, chosen)
    summarize(out, chosen)
    print((out / "stages.csv").read_text(), end="")


if __name__ == "__main__":
    main()
