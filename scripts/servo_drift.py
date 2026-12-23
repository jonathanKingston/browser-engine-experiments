"""Try the series on newer upstream sources and list the saved tests they changed, without building."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess

from replay_servo import CRATES, SOURCES
from servo_index import label, pairs, patched_files, patched_paths, test_urls, url_index
from servo_score import DATA, PINS, reference
from setup import WPT, git

BRANCHES = {"servo": "main", "wpt": "master"}
# Servo keeps an expectation file only for a test that does not fully pass.
META = "tests/wpt/meta/"
TESTS = "tests/wpt/tests/"
STYLO = re.compile(rb'"git\+https://github\.com/servo/stylo\?[^#"]*#([0-9a-f]{40})"')
CHANGES = {"A": "added", "D": "removed", "M": "changed", "T": "changed"}
ROWS = 30


def fetch(repo, url, *revisions, trees=False):
    """Fetch single commits. Nothing is ever checked out."""
    if not repo.exists():
        repo.mkdir(parents=True)
        git(repo, "init", "-q")
        git(repo, "remote", "add", "origin", str(url))
        if trees:
            git(repo, "config", "remote.origin.promisor", "true")
            git(repo, "config", "remote.origin.partialclonefilter", "blob:none")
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
        crate = CRATES[key]
        if lock.count(crate.header() + crate.source()) != 1:
            name = re.escape(crate.package.encode())
            moved[key] = [version.decode() for version in
                          re.findall(rb'\nname = "' + name + rb'"\nversion = "([^"]+)"\n', lock)]
    return revisions.pop().decode(), moved


def index_git(repo, index, *args, data=None):
    return subprocess.run(["git", *args], cwd=repo, input=data, capture_output=True,
                          env={**os.environ, "GIT_INDEX_FILE": str(index)})


def replay(repos, revisions, stages, work, read=lambda file: (DATA / file).read_bytes()):
    """Apply each stage to an index, without a working tree, and report how it went.

    A stage is clean, merged when it needs the three-way merge, or a conflict.
    A conflicting stage is left out. It names an earlier conflict that patched
    one of its files, which may be the cause.
    """
    work.mkdir(parents=True, exist_ok=True)
    indexes = {name: work / f"{name}.index" for name in repos}
    for name, repo in repos.items():
        indexes[name].unlink(missing_ok=True)
        if index_git(repo, indexes[name], "read-tree", revisions[name]).returncode:
            raise ValueError(f"Missing {name} revision {revisions[name]}")
    results = []
    broken = {}
    for position, stage in enumerate(stages):
        patches = {name: read(file) for name, file in stage["files"].items() if name in repos}
        paths = {(name, path) for name, raw in patches.items() for path in patched_paths(raw)}
        saved = {name: indexes[name].read_bytes() for name in patches}
        entry = {"name": stage["name"], "result": "clean"}
        conflicts = []
        for name, raw in patches.items():
            apply = ("apply", "--cached", "--whitespace=nowarn")
            if not index_git(repos[name], indexes[name], *apply, "-", data=raw).returncode:
                continue
            merge = index_git(repos[name], indexes[name], *apply, "--3way", "-", data=raw)
            if not merge.returncode:
                entry["result"] = "merged"
                continue
            unmerged = index_git(repos[name], indexes[name], "ls-files", "-u", "-z").stdout
            files = sorted({line.split("\t")[1] for line in unmerged.decode().split("\0") if line})
            # A missing file fails before any merge starts.
            error = merge.stderr.decode(errors="replace").strip().splitlines() or ["does not apply"]
            conflicts += [f"{name}:{file}" for file in files] or [f"{name}: {error[0]}"]
        if conflicts:
            entry.update(result="conflict", files=conflicts)
            earlier = [broken[path] for path in paths if path in broken]
            if earlier:
                entry["follows"] = stages[min(earlier)]["name"]
            for path in paths:
                broken.setdefault(path, position)
            for name, raw in saved.items():
                indexes[name].write_bytes(raw)
        results.append(entry)
    trees = {name: index_git(repo, indexes[name], "write-tree").stdout.decode().strip()
             for name, repo in repos.items()}
    return results, trees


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


def survey(out, revisions):
    """Compare the pins with the given upstream revisions and collect the report."""
    stages = PINS["patches"]
    servo, stylo, wpt = out / "servo", out / "stylo", out / "wpt"
    fetch(servo, SOURCES["servo"], PINS["servo"], revisions["servo"])
    crates = sorted({repo for stage in stages for repo in stage["files"]} & CRATES.keys())
    revisions["stylo"], moved = locked(show(servo, revisions["servo"], "Cargo.lock"), crates)
    fetch(stylo, SOURCES["stylo"], PINS["stylo"], revisions["stylo"])
    fetch(wpt, WPT, PINS["wpt"], revisions["wpt"], trees=True)

    repos = {"servo": servo, "stylo": stylo}
    # The merge needs every blob the patches were written against.
    pinned, trees = replay(repos, PINS, stages, out / "pinned")
    if any(entry["result"] != "clean" for entry in pinned) or trees != {
            name: stages[-1]["trees"][name] for name in repos}:
        raise ValueError("The series does not apply to its own pins")
    results, _ = replay(repos, revisions, stages, out / "upstream")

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
        "crates": {key: {"pinned": CRATES[key].version, "upstream": versions,
                         "stages": sum(key in stage["files"] for stage in stages)}
                   for key, versions in moved.items()},
        "stages": [{"position": position, **entry}
                   for position, entry in enumerate(results, 1) if entry["result"] != "clean"],
        "overlap": overlap,
        "expectations": saved_rows(expectation_changes(changes["servo"], tests), index),
        "tests": saved_rows(retested, index),
        "inventory": {"urls": len(inventory), "changed": len(retested)},
    }
    affected = {row["url"] for key in ("expectations", "tests") for row in report[key]}
    affected.update(url for url, entries in index.items()
                    if any(moved and touched.intersection(names) for names, _, _, moved in entries))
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
                  f"{' and '.join(crate['upstream']) or 'dropped it'}. {crate['stages']:,} stages "
                  "patch it and were not tried on the new version.", ""]

    stages = report["stages"]
    conflicts = [stage for stage in stages if stage["result"] == "conflict"]
    direct = [stage for stage in conflicts if "follows" not in stage]
    lines += [f"## The series on Servo `{heads['servo'][:10]}`", "",
              f"{total - len(stages):,} of {total:,} stages apply unchanged and "
              f"{len(stages) - len(conflicts):,} need a three-way merge. {len(direct):,} conflict "
              f"with upstream. {len(conflicts) - len(direct):,} more fail after them, on a file "
              "that a conflicting stage left out.", ""]
    if direct:
        lines += table(("Position", "Stage", "Conflicts in"),
                       [(str(stage["position"]), stage["name"], "<br>".join(stage["files"]))
                        for stage in direct])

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
    parser.add_argument("--servo", help="Servo revision to try instead of main")
    parser.add_argument("--wpt", help="WPT revision to compare instead of master")
    args = parser.parse_args()
    out = args.out.resolve()
    revisions = {name: getattr(args, name) or upstream(SOURCES.get(name, WPT), branch)
                 for name, branch in BRANCHES.items()}
    report, affected = survey(out, revisions)
    (out / "drift.json").write_text(json.dumps(report, indent=1) + "\n")
    (out / "affected.txt").write_text("".join(url + "\n" for url in affected))
    print(render(report, affected, len(PINS["patches"])), end="")


if __name__ == "__main__":
    main()
