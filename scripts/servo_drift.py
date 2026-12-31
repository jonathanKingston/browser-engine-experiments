"""Carry the series onto newer upstream sources and list the saved tests they changed, without building."""
import argparse
from collections import Counter
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
import tomllib
from urllib.request import urlopen

from replay_servo import CRATES, SOURCES, locked_crate
from servo_index import label, pairs, patched_files, patched_paths, test_urls, url_index
from servo_score import DATA, PINS, reference
from setup import WPT, git

BRANCHES = {"servo": "main", "wpt": "master"}
# Servo keeps an expectation file only for a test that does not fully pass.
META = "tests/wpt/meta/"
TESTS = "tests/wpt/tests/"
STYLO = re.compile(rb'"git\+https://github\.com/servo/stylo\?[^#"]*#([0-9a-f]{40})"')
CHANGES = {"A": "added", "D": "removed", "M": "changed", "T": "changed"}
POSITIONS = re.compile(rb"^(index [0-9a-f]+\.\.[0-9a-f]+|@@ -\d+(,\d+)? \+\d+(,\d+)? @@).*$", re.M)
MARKERS = re.compile(rb"^\+(<<<<<<<|>>>>>>>) ", re.M)
ROWS = 30
# A rebase in progress: target.json names the Servo and WPT revisions, and
# patches holds the stages resolved against them. If Servo moved to another
# version of a patched crate, target.json also has its revision, version and checksum.
REBASE = DATA / "rebase"


def read_patch(file):
    return (DATA / file).read_bytes()


def rebase_target():
    return json.loads((REBASE / "target.json").read_text())


def fetch(repo, url, *revisions, trees=False):
    """Fetch single commits. Nothing is ever checked out."""
    if not repo.exists():
        repo.mkdir(parents=True)
        git(repo, "init", "-q")
        git(repo, "remote", "add", "origin", str(url))
        # The merges read trees and blobs that no commit refers to.
        git(repo, "config", "gc.auto", "0")
        if trees:
            git(repo, "config", "remote.origin.promisor", "true")
            git(repo, "config", "remote.origin.partialclonefilter", "blob:none")
    # A survey runs after every resolution. An unreferenced shallow commit would
    # otherwise be downloaded again for every stop, even when its ID is unchanged.
    if all(re.fullmatch("[0-9a-f]{40}", rev) and
           not run(repo, "cat-file", "-e", rev + "^{commit}").returncode for rev in revisions):
        return
    options = ["--filter=blob:none"] if trees else []
    git(repo, "fetch", "-q", "--depth=1", *options, "origin", *revisions)


def upstream(url, branch):
    return git(".", "ls-remote", url, f"refs/heads/{branch}").split()[0]


def changed(repo, old, new):
    """Map each path that differs between two commits to its status letter."""
    fields = git(repo, "diff", "--no-renames", "--name-status", "-z", old, new).split("\0")
    return dict(zip(fields[1::2], fields[::2]))


def show(repo, revision, path):
    result = subprocess.run(["git", "show", f"{revision}:{path}"], cwd=repo, capture_output=True)
    return result.stdout if result.returncode == 0 else b""


def toolchain(repo, revision):
    match = re.search(rb'channel\s*=\s*"([^"]+)"', show(repo, revision, "rust-toolchain.toml"))
    return match[1].decode() if match else ""


def locked(lock, crates):
    """Read the locked Stylo commit, and the versions of patched crates that have moved."""
    revisions = set(STYLO.findall(lock))
    if len(revisions) != 1:
        raise ValueError("Unexpected locked Stylo crates")
    moved = {}
    for key in crates:
        crate = locked_crate(key)
        if lock.count(crate.header() + crate.source()) != 1:
            name = re.escape(crate.package.encode())
            moved[key] = [version.decode() for version in
                          re.findall(rb'\nname = "' + name + rb'"\nversion = "([^"]+)"\n', lock)]
    return revisions.pop().decode(), moved


def upstream_lock(servo, revision):
    fetch(servo, SOURCES["servo"], PINS["servo"], revision)
    crates = sorted({repo for stage in PINS["patches"] for repo in stage["files"]} & CRATES.keys())
    # Some stages add the crate that they patch, so Servo does not lock it on either side.
    _, added = locked(show(servo, PINS["servo"], "Cargo.lock"), crates)
    lock = show(servo, revision, "Cargo.lock")
    stylo, moved = locked(lock, crates)
    return lock, stylo, {key: versions for key, versions in moved.items() if key not in added}


def crate_revision(crate):
    """Read the original commit from the exact package Cargo selected, without unpacking it."""
    name = f"{crate.package}-{crate.version}"
    with urlopen(f"https://static.crates.io/crates/{crate.package}/{name}.crate", timeout=120) as response:
        raw = response.read()
    if hashlib.sha256(raw).hexdigest() != crate.checksum:
        raise ValueError(f"Unexpected checksum for {name}")
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as archive:
        members = [m for m in archive if m.name == f"{name}/.cargo_vcs_info.json"]
        if len(members) != 1 or not members[0].isfile():
            raise ValueError(f"Expected one .cargo_vcs_info.json for {name}")
        info = json.load(archive.extractfile(members[0]))
    source = info.get("git", {})
    revision = source.get("sha1", "")
    directory = "" if crate.directory == "." else crate.directory
    if (source.get("dirty", False) is not False or info.get("path_in_vcs") != directory or
            not re.fullmatch("[0-9a-f]{40}", revision) or revision == "0" * 40):
        raise ValueError(f"Unexpected source revision or path for {name}")
    return revision


def crate_targets(out: Path, servo_revision: str) -> dict[str, dict]:
    """Identify unambiguous moves of patched crates in Servo's lockfile."""
    lock, _, moved = upstream_lock(out / "servo", servo_revision)
    targets = {}
    if not moved:
        return targets
    packages = tomllib.loads(lock.decode())["package"]
    for key, versions in moved.items():
        crate = locked_crate(key)
        matches = [item for item in packages if item["name"] == crate.package]
        if len(matches) != 1 or versions != [matches[0]["version"]]:
            raise ValueError(f"Expected one locked version of {crate.package}")
        crate = crate._replace(version=versions[0], checksum=matches[0].get("checksum", ""))
        if (not re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+(?:[-+][a-zA-Z0-9.+-]+)?", crate.version) or
                not re.fullmatch("[0-9a-f]{64}", crate.checksum) or
                lock.count(crate.header() + crate.source()) != 1):
            raise ValueError(f"Expected a checksummed crates.io package for {crate.package}")
        targets[key] = {"revision": crate_revision(crate), "version": crate.version,
                        "checksum": crate.checksum}
    return targets


def run(repo, *args, index=None, data=None):
    env = {**os.environ, "GIT_INDEX_FILE": str(index.resolve())} if index else None
    return subprocess.run(["git", *args], cwd=repo, input=data, capture_output=True, env=env)


def pinned_tree(repo, pins, stage, name):
    """The tree of a stage. A crate has none before the first stage that patches it."""
    return stage["trees"].get(name) or tree(repo, pins[name])


def tree(repo, revision):
    result = run(repo, "rev-parse", "--verify", "-q", revision + "^{tree}")
    if result.returncode:
        raise ValueError(f"Missing {repo.name} revision {revision}")
    return result.stdout.decode().strip()


def apply(repo, index, raw, before=None):
    """Apply a patch through an index, without a working tree, and return the new tree."""
    if before and run(repo, "read-tree", before, index=index).returncode:
        return None
    if run(repo, "apply", "--cached", "--whitespace=nowarn", "-", index=index, data=raw).returncode:
        return None
    return run(repo, "write-tree", index=index).stdout.decode().strip()


def materialize(repos, pins, work, read=read_patch):
    """Write the tree after each pinned stage. The merges start from these trees."""
    stages = pins["patches"]
    work.mkdir(parents=True, exist_ok=True)
    for name, repo in repos.items():
        base = tree(repo, pins[name])
        wanted = "".join(stage["trees"].get(name, base) + "\n" for stage in stages).encode()
        if b" missing" not in run(repo, "cat-file", "--batch-check", data=wanted).stdout:
            continue
        index = work / f"{name}.index"
        index.unlink(missing_ok=True)
        run(repo, "read-tree", base, index=index)
        for stage in stages:
            if name in stage["files"] and apply(
                    repo, index, read(stage["files"][name])) != pinned_tree(repo, pins, stage, name):
                raise ValueError(f"The series does not apply to its own pins at {stage['name']}")


def diff(repo, before, after):
    return run(repo, "diff-tree", "-p", "--full-index", "--binary", before, after).stdout


def same_hunks(left, right):
    """Compare two diffs apart from their blob names and line numbers."""
    return POSITIONS.sub(b"", left) == POSITIONS.sub(b"", right)


def already_replaced(repo, base, patch, upstream):
    """Recognize a crate fix upstream prefixed with additional lines, such as an assertion.

    Only accept an ordinary edit to one file. Every replacement must remove the same
    original lines at the same position and end with the complete local replacement.
    """
    def replacements(revision, *paths):
        raw = run(repo, "diff", "--no-renames", "--unified=0", base, revision, "--", *paths)
        lines = raw.stdout.splitlines()
        if (raw.returncode or len(lines) < 5 or not lines[2].startswith(b"--- a/") or
                lines[3] != b"+++ b/" + lines[2][6:]):
            return None, {}
        hunks = {}
        for line in lines[4:]:
            if line.startswith(b"@@ -"):
                position = line.split()[1]
                hunks[position] = ([], [])
            elif hunks and line.startswith(b"-"):
                hunks[position][0].append(line[1:])
            elif hunks and line.startswith(b"+"):
                hunks[position][1].append(line[1:])
            else:
                return None, {}
        return lines[2][6:], hunks

    path, ours = replacements(patch)
    if not ours:
        return False
    source, theirs = replacements(upstream, path)
    if source != path:
        return False
    for pos, (removed, added) in ours.items():
        if not removed or not any(line.strip() for line in added) or pos not in theirs:
            return False
        before, after = theirs[pos]
        if before != removed or after[-len(added):] != added:
            return False
    return True


def replay(repos, pins, revisions, work, moved=(), resolved=None, read=read_patch):
    """Carry each pinned stage onto newer revisions with a three-way merge of its trees.

    A stage is clean when its hunks are unchanged, merged when their context
    moved, landed when the newer revision already has all of one patch, or
    a conflict. A stage can instead use resolved patches with its file names.
    A conflicting stage is left out. It names an earlier conflict that patched
    one of its files, which may be the cause. A resolved patch with no diff
    drops that file from the stage.
    """
    stages = pins["patches"]
    trees = {name: tree(repo, revisions[name]) for name, repo in repos.items()}
    pinned = {name: tree(repo, pins[name]) for name, repo in repos.items()}
    results = []
    broken = {}
    for position, stage in enumerate(stages):
        entry = {"name": stage["name"], "result": "clean"}
        patches = {name: read(file) for name, file in stage["files"].items()}
        failures = [f"{name}: {CRATES[name].package} {locked_crate(name).version} is no longer locked"
                    for name in patches if name in moved]
        after = {}
        landed = []
        for name in [] if failures else [name for name in repos if name in patches]:
            repo, base = repos[name], pinned[name]
            target = pinned_tree(repo, pins, stage, name)
            replacement = resolved / Path(stage["files"][name]).name if resolved else None
            if replacement and replacement.exists():
                entry["result"] = "resolved"
                raw = replacement.read_bytes()
                if b"diff --git" not in raw:
                    entry.setdefault("dropped", []).append(name)
                    continue
                merged = None if MARKERS.search(raw) else apply(
                    repo, work / f"{name}.index", raw, trees[name])
                if merged:
                    after[name] = merged
                else:
                    failures.append(f"{name}: {replacement.name} " + (
                        "still has conflict markers" if MARKERS.search(raw) else "does not apply"))
                continue
            merge = run(repo, "merge-tree", "--write-tree", "--name-only", "--no-messages",
                        f"--merge-base={base}", trees[name], target)
            if merge.returncode not in (0, 1):
                raise ValueError(merge.stderr.decode(errors="replace").strip())
            # After a conflict the tree holds the markers, and the files follow it.
            after[name], *files = merge.stdout.decode().splitlines()
            if files and name in CRATES and already_replaced(repo, base, target, trees[name]):
                after[name], files = trees[name], []
            failures += [f"{name}:{file}" for file in files]
            if after[name] == trees[name]:
                landed.append(name)
            elif not files and entry["result"] == "clean" and not same_hunks(
                    diff(repo, trees[name], after[name]), diff(repo, base, target)):
                entry["result"] = "merged"
        if failures:
            paths = {(name, path) for name, raw in patches.items() for path in patched_paths(raw)}
            entry.update(result="conflict", files=failures, marked=after)
            earlier = [broken[path] for path in paths if path in broken]
            if earlier:
                entry["follows"] = stages[min(earlier)]["name"]
            for path in paths:
                broken.setdefault(path, position)
        else:
            if landed:
                entry.update(result="landed", files=landed)
            trees = {**trees, **after}
            entry["trees"] = trees
        pinned.update({name: stage["trees"][name] for name in repos.keys() & stage["trees"].keys()})
        results.append(entry)
    return results


def write_series(series, repos, pins, revisions, results, read=read_patch, crates=None):
    """Save the stages before the first conflict or landed stage, on the new revisions.

    Each patch keeps its header, with the credits and license notices. A stage
    that conflicts is saved beside the series with its conflict markers.
    """
    def save(directory, file, name, after):
        raw = read(file)
        if name in repos:
            raw = raw[:raw.index(b"diff --git")] + diff(repos[name], trees[name], after[name])
        (directory / file).parent.mkdir(parents=True, exist_ok=True)
        (directory / file).write_bytes(raw)

    shutil.rmtree(series, ignore_errors=True)
    series.mkdir(parents=True)
    trees = {name: tree(repo, revisions[name]) for name, repo in repos.items()}
    kept = []
    for stage, entry in zip(pins["patches"], results):
        if entry["result"] in ("conflict", "landed"):
            for name in entry.get("marked", {}):
                save(series / "conflict", stage["files"][name], name, entry["marked"])
            break
        files = {name: file for name, file in stage["files"].items()
                 if name not in entry.get("dropped", ())}
        for name, file in files.items():
            save(series, file, name, entry["trees"])
        trees = entry["trees"]
        kept.append({**stage, "files": files, "trees": {
            **stage["trees"], **{name: trees[name] for name in stage["trees"].keys() & trees}}})
    refreshed = {**pins, **{name: revisions[name] for name in repos}, "patches": kept}
    if crates:
        refreshed["crates"] = pins.get("crates", {}).copy()
        for name, crate in crates.items():
            refreshed["crates"][name] = {key: crate[key] for key in ("version", "checksum")}
    (series / "pins.json").write_text(json.dumps(refreshed, indent=2) + "\n")
    return len(kept)


def save_resolved(checkout, stage, directory, read=read_patch):
    """Save a replayed checkout's unstaged changes as the stage's resolved patches.

    Each patch keeps the stage's header. A repository without changes gives a
    patch with no diff.
    """
    patches = {}
    for name in stage["files"]:
        repo, file = checkout / name, stage["files"][name]
        with tempfile.TemporaryDirectory() as work:
            # Stage new and removed files too, without touching the checkout's index.
            index = Path(work) / "index"
            shutil.copy2(run(repo, "rev-parse", "--absolute-git-dir").stdout.decode().strip()
                         + "/index", index)
            run(repo, "add", "-A", index=index)
            after = run(repo, "write-tree", index=index).stdout.decode().strip()
        raw = read(file)
        body = diff(repo, run(repo, "write-tree").stdout.decode().strip(), after)
        if MARKERS.search(body):
            raise ValueError(f"{name} still has conflict markers")
        patches[Path(file).name] = raw[:raw.index(b"diff --git")] + body
    directory.mkdir(parents=True, exist_ok=True)
    for file, raw in patches.items():
        (directory / file).write_bytes(raw)
    return sorted(patches)


def changed_urls(changes, tests):
    """Yield each inventory URL whose test file is among the changed paths."""
    for path, status in sorted(changes.items()):
        for url in tests.get(path, []):
            yield url, CHANGES.get(status, status)


def expectation_changes(changes, tests):
    """Yield URLs whose Servo expectation file changed. A removed file means a full pass."""
    for path, status in sorted(changes.items()):
        if not path.startswith(META) or not path.endswith(".ini"):
            continue
        file = path[len(META):-len(".ini")]
        change = CHANGES.get(status, status)
        if status == "D":
            change = "test removed" if changes.get(TESTS + file) == "D" else "now passes"
        for url in tests.get(file, []):
            yield url, change


def saved_rows(found, index):
    """Describe the changed URLs that a saved comparison ran."""
    return [{"url": url, "change": change, "status": index[url][-1][2],
             "stages": [label(names) for names, _, _, moved in index[url] if moved]}
            for url, change in found if url in index]


def pin_watch(lock, changes):
    """Add review hints to the existing survey. Never change the series or its test set."""
    from servo_releases import RELEASE, SERVO, tags

    try:
        names = [tag for tag in tags(SERVO) if RELEASE.fullmatch(tag)]
    except subprocess.CalledProcessError:
        names = []  # A tag lookup failure should not discard the replay.
    release = max(names, key=lambda tag: tuple(map(int, tag[1:].split("."))), default=None)

    # Include keys that move together, even when the crate was added by a local stage.
    trees = PINS["patches"][-1]["trees"]
    crates = {}
    for key in sorted(trees.keys() & CRATES.keys()):
        crate = locked_crate(key)
        crates[key] = {"revision": PINS[key], "tree": trees[key], "package": crate.package,
                       "version": crate.version, "checksum": crate.checksum,
                       "exact_in_upstream_lock": lock.count(crate.header() + crate.source()) == 1}

    pending = {}
    unexamined = {}
    for file in sorted((DATA / "pending").glob("*/*.patch")):
        key, name = file.stem, file.parent.name
        if key not in changes:
            unexamined.setdefault(key, []).append(name)
            continue
        for path in sorted(patched_paths(file.read_bytes()).intersection(changes[key])):
            pending.setdefault(key, {}).setdefault(path, []).append(name)

    library = json.loads((DATA / "mozjs-library.json").read_text())
    harness = json.loads((DATA / "harness/h2flow.json").read_text())
    return {"release": release, "crates": crates, "mozjs_library": library,
            "harness": harness, "inventory_sha256": PINS["inventory_sha256"],
            "pending_overlap": pending, "pending_unexamined": unexamined}


def survey(out, revisions, resolved=None, targets=None, *, watch_pins=False):
    """Compare the pins with the given upstream revisions and collect the report.

    `targets` has the new version of each patched crate that moves with Servo.
    """
    targets = targets or {}
    stages = PINS["patches"]
    servo, stylo, wpt = out / "servo", out / "stylo", out / "wpt"
    lock, revisions["stylo"], moved = upstream_lock(servo, revisions["servo"])
    fetch(stylo, SOURCES["stylo"], PINS["stylo"], revisions["stylo"])
    fetch(wpt, WPT, PINS["wpt"], revisions["wpt"], trees=True)

    repos = {"servo": servo, "stylo": stylo}
    # A resolution may fix a patch on the crate we already pin. Without its
    # checkout, replay would silently copy the original patch and tree IDs.
    crates = set(targets)
    if resolved:
        files = {path.name for path in resolved.glob("*.patch") if path.is_file()}
        crates.update(key for stage in stages for key, file in stage["files"].items()
                      if key in CRATES and key not in moved and Path(file).name in files)
    for key in sorted(crates):
        crate = locked_crate(key)
        revision = PINS[key]
        if key in targets:
            target = targets[key]
            crate = crate._replace(version=target["version"], checksum=target["checksum"])
            revision = target["revision"]
        if lock.count(crate.header() + crate.source()) != 1:
            raise ValueError(f"Servo does not lock {crate.package} {crate.version}")
        repos[key], revisions[key] = out / key, revision
        fetch(repos[key], crate.repo, *dict.fromkeys((PINS[key], revision)))
        moved.pop(key, None)
    materialize(repos, PINS, out / "index")
    results = replay(repos, PINS, revisions, out / "index", moved, resolved)
    kept = write_series(out / "series", repos, PINS, revisions, results, crates=targets)

    changes = {name: changed(repo, PINS[name], revisions[name])
               for name, repo in {**repos, "wpt": wpt}.items()}
    patched = patched_files()
    overlap = {name: {path: patched[name][path] for path in sorted(changes[name])
                      if path in patched[name]} for name in repos}
    inventory, _ = reference()
    index = url_index(pairs(inventory))
    tests = test_urls(inventory)
    retested = list(changed_urls(changes["wpt"], tests))
    touched = {name for paths in overlap.values() for names in paths.values() for name in names}
    report = {
        "pins": {name: PINS[name] for name in changes},
        "upstream": revisions,
        "files": {name: len(paths) for name, paths in changes.items()},
        "toolchain": [toolchain(servo, PINS["servo"]), toolchain(servo, revisions["servo"])],
        "crates": {key: {"pinned": locked_crate(key).version, "upstream": versions,
                         "stages": sum(key in stage["files"] for stage in stages)}
                   for key, versions in moved.items()},
        "stages": [{"position": position, **{key: value for key, value in entry.items()
                                             if key not in ("trees", "marked")}}
                   for position, entry in enumerate(results, 1) if entry["result"] != "clean"],
        "series": {"stages": kept, "conflict": (out / "series/conflict").exists()},
        "overlap": overlap,
        "expectations": saved_rows(expectation_changes(changes["servo"], tests), index),
        "tests": saved_rows(retested, index),
        "inventory": {"urls": len(inventory), "changed": len(retested)},
    }
    if watch_pins:
        report["pin_watch"] = pin_watch(lock, changes)
    affected = {row["url"] for key in ("expectations", "tests") for row in report[key]}
    affected.update(url for url, entries in index.items()
                    if any(differs and touched.intersection(names)
                           for names, _, _, differs in entries))
    return report, sorted(affected)


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(row) + " |" for row in rows[:ROWS]]
    if len(rows) > ROWS:
        lines.append(f"\n{len(rows) - ROWS:,} more rows are in `drift.json`.")
    return lines + [""]


def url_table(rows):
    return table(("URL", "Upstream", "Saved status", "Changed by"),
                 [(f"`{row['url']}`", row["change"], row["status"], ", ".join(row["stages"]))
                  for row in rows])


def render_watch(report):
    watch = report["pin_watch"]
    release = watch["release"]
    latest = (f"[{release}](https://github.com/servo/servo/releases/tag/{release})"
              if release else "unavailable")
    old, new = report["toolchain"]
    lines = ["## Coordinated pins", "", f"Highest numbered Servo tag: {latest}. "
             f"Survey target: `{report['upstream']['servo']}`. Rust: `{old or 'unknown'}` → "
             f"`{new or 'unknown'}`.", ""]
    lines += table(("Patched package", "Pinned version", "Pinned commit", "Exact upstream lock entry"),
                   [(entry["package"], entry["version"], f"`{entry['revision'][:10]}`",
                     "yes" if entry["exact_in_upstream_lock"] else "no")
                    for entry in watch["crates"].values()])
    library = watch["mozjs_library"]
    harness = watch["harness"]
    library_match = library["tree"] == watch["crates"]["mozjs"]["tree"]
    harness_match = harness["wpt"] == report["pins"]["wpt"]
    lines += [f"SpiderMonkey library ({library['system']}) for `{library['tree']}` "
              f"({'matches' if library_match else 'differs from'} the local patched tree). "
              f"h2flow on `{harness['wpt']}` "
              f"({'matches' if harness_match else 'differs from'} the WPT pin). Check both before reuse.",
              "", "### Pending patches touching changed files", ""]
    rows = [(key, f"`{path}`", ", ".join(names))
            for key, files in watch["pending_overlap"].items() for path, names in files.items()]
    lines += table(("Source", "Changed path", "Pending entries"), rows) if rows else [
        "No overlap in the sources compared.", ""]
    if watch["pending_unexamined"]:
        lines += ["No path comparison for " + ", ".join(watch["pending_unexamined"]) +
                  ". See `drift.json` for their pending entries.", ""]
    lines += ["These are review leads. No new browser results. Keep WPT fixed for the four-way "
              "compatibility comparison. Resolve conflicts and verify the complete replay and "
              "matched results before proposing a coordinated move. A WPT update also needs "
              "a new inventory and harness check.", ""]
    return lines


def render(report, affected, total):
    pins, heads = report["pins"], report["upstream"]
    lines = ["# Servo drift", "", "| Source | Pinned | Upstream | Files changed | Patched by us |",
             "|---|---|---|---:|---:|"]
    for name in pins:
        ours = f"{len(report['overlap'][name]):,}" if name in report["overlap"] else ""
        lines.append(f"| {name} | `{pins[name][:10]}` | `{heads[name][:10]}` | "
                     f"{report['files'][name]:,} | {ours} |")
    lines.append("")
    old, new = report["toolchain"]
    if old != new:
        lines += [f"The Rust toolchain moved from `{old}` to `{new}`.", ""]
    for key, crate in report["crates"].items():
        lines += [f"`{CRATES[key].package}` {crate['pinned']} is no longer locked. Upstream has "
                  f"{' and '.join(crate['upstream']) or 'dropped it'}. The {crate['stages']:,} "
                  "stages that patch it were left out.", ""]

    if "pin_watch" in report:
        lines += render_watch(report)

    stages = report["stages"]
    count = Counter(stage["result"] for stage in stages)
    direct = [stage for stage in stages if stage["result"] == "conflict" and "follows" not in stage]
    lines += [f"## The series on Servo `{heads['servo'][:10]}`", "",
              f"{total - len(stages):,} of {total:,} stages apply unchanged and "
              f"{count['merged']:,} need a three-way merge. " +
              f"{count['resolved']:,} use a resolved patch. " * bool(count["resolved"]) +
              f"Upstream already has {count['landed']:,}. " * bool(count["landed"]) +
              f"{len(direct):,} conflict with upstream. {count['conflict'] - len(direct):,} more "
              "fail after them, on a file that a conflicting stage left out.", ""]
    for result, title in (("landed", "Already upstream in"), ("conflict", "Conflicts in")):
        rows = [stage for stage in stages if stage["result"] == result and "follows" not in stage]
        if rows:
            lines += table(("Position", "Stage", title),
                           [(str(stage["position"]), stage["name"], "<br>".join(stage["files"]))
                            for stage in rows])
    kept = report["series"]["stages"]
    if kept == total:
        lines += [f"`series` holds all {total:,} stages on the new revisions.", ""]
    else:
        stop = next(stage for stage in stages if stage["position"] == kept + 1)
        lines += [f"`series` holds the first {kept:,} stages on the new revisions. It stops before "
                  f"`{stop['name']}`." + " `series/conflict` holds that stage with its conflict "
                  "markers." * report["series"]["conflict"], ""]

    rows = report["expectations"]
    if rows:
        passing = sum(row["change"] == "now passes" for row in rows)
        lines += ["## Servo expectations", "",
                  f"Servo changed its expectations for {len(rows):,} saved URLs. It removed the "
                  f"expectation file for {passing:,}, so it expects them to pass in full.", "",
                  *url_table(sorted(rows, key=lambda row: (row["change"] != "now passes",
                                                           not row["stages"])))]
    inventory = report["inventory"]
    lines += ["## WPT", "",
              f"{inventory['changed']:,} of the {inventory['urls']:,} inventory URLs have a changed "
              f"or removed test file. Saved comparisons ran {len(report['tests']):,} of them.", ""]
    if report["tests"]:
        lines += url_table(sorted(report["tests"], key=lambda row: not row["stages"]))
    lines += [f"`affected.txt` lists {len(affected):,} URLs to run again. They are the URLs above "
              "and those changed by a stage that patches a file upstream also changed."]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True,
                        help="directory for the fetched sources and the report")
    parser.add_argument("--watch-pins", action="store_true",
                        help="include release, build inputs and pending patch overlaps in the survey")
    parser.add_argument("--servo", help="Servo revision to try instead of main")
    parser.add_argument("--wpt", help="WPT revision to compare instead of master")
    parser.add_argument("--resolved", type=Path,
                        help="directory of patches to use in place of a stage's own, by file name")
    parser.add_argument("--rebase", action="store_true",
                        help="use the revisions and resolved patches recorded in servo/rebase")
    parser.add_argument("--save", type=Path, metavar="CHECKOUT",
                        help="first save a replayed checkout's unstaged changes as the resolved "
                             "patches of the stage that stopped the last run")
    args = parser.parse_args()
    out = args.out.resolve()
    targets = {}
    if args.rebase:
        if args.servo or args.wpt or args.resolved:
            parser.error("--rebase takes its revisions and patches from servo/rebase")
        target = rebase_target()
        args.servo, args.wpt, args.resolved = target["servo"], target["wpt"], REBASE / "patches"
        targets = target.get("crates", {})
    if args.save:
        if not args.resolved:
            parser.error("--save needs --rebase or --resolved")
        if not (out / "drift.json").exists():
            parser.error("--save needs the report of an earlier run in --out")
        kept = json.loads((out / "drift.json").read_text())["series"]["stages"]
        stage = PINS["patches"][kept]
        saved = save_resolved(args.save.resolve(), stage, args.resolved.resolve())
        print(f"Saved {', '.join(saved)} for {stage['name']}.\n")
    revisions = {name: getattr(args, name) or upstream(SOURCES.get(name, WPT), branch)
                 for name, branch in BRANCHES.items()}
    report, affected = survey(out, revisions, args.resolved and args.resolved.resolve(), targets,
                              watch_pins=args.watch_pins)
    (out / "drift.json").write_text(json.dumps(report, indent=1) + "\n")
    (out / "affected.txt").write_text("".join(url + "\n" for url in affected))
    print(render(report, affected, len(PINS["patches"])), end="")


if __name__ == "__main__":
    main()
