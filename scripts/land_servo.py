"""Park unmerged Servo stages in their own directories and land them on the series one at a time."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from check_patch_format import check_series
from replay_servo import CRATES, SOURCES, prepare, verify
from servo_dashboard import NOTE
from servo_pending import FOCUSED, PENDING, URLS, read_urls
from servo_results import comparisons, load_pair, render
from servo_score import DATA, PINS, reference
from setup import checkout, git

STAGE, TEXT = "stage.json", "note.md"


def notes(lines):
    return {int(match[1]): i for i, line in enumerate(lines) if (match := NOTE.match(line))}


def dump(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def park(first):
    """Move a stage and everything after it out of the shared files."""
    stages = PINS["patches"]
    start = [stage["name"] for stage in stages].index(first)
    if not start:
        raise ValueError("Keep the first stage in the series")
    previous, parked = stages[start - 1], stages[start:]
    if "batch" in previous and previous["batch"] == parked[0].get("batch"):
        raise ValueError(f"{first} was measured in a batch with {previous['name']}")
    readme = DATA / "README.md"
    lines = readme.read_text().splitlines(keepends=True)
    index = notes(lines)
    entries = []
    for number, stage in enumerate(parked, start + 1):
        name = stage["name"]
        if "recorded_sources" in stage:
            raise ValueError(f"{name} has already landed on another base")
        if (DATA / PENDING / name).exists():
            raise ValueError(f"{name} is already pending")
        entry = {"after": previous["name"], "before": previous["trees"], "trees": stage["trees"]}
        if added := {repo: PINS[repo] for repo in stage["trees"] if repo not in previous["trees"]}:
            entry["sources"] = added
        if "batch" in stage:
            entry["batch"] = stage["batch"]
        entries.append((stage, entry, lines[index[number]].split(". ", 1)[1]))
        previous = stage

    for stage, entry, note in entries:
        directory = DATA / PENDING / stage["name"]
        directory.mkdir(parents=True)
        dump(directory / STAGE, entry)
        (directory / TEXT).write_text(note)
        for repo, file in stage["files"].items():
            (DATA / file).rename(directory / (repo + ".patch"))
        if "focused_sha256" in stage:
            (DATA / "results/focused" / (stage["name"] + ".json.gz")).rename(directory / FOCUSED)
    dropped = {index[number] for number in range(start + 1, len(stages) + 1)}
    readme.write_text("".join(line for i, line in enumerate(lines) if i not in dropped))
    del stages[start:]
    for _, entry, _ in entries:
        for repo in entry.get("sources", {}):
            del PINS[repo]
    dump(DATA / "pins.json", PINS)
    (DATA / "results/focused.md").write_text(render())
    return [stage["name"] for stage, _, _ in entries]


def load(name):
    directory = DATA / PENDING / name
    entry = json.loads((directory / STAGE).read_text())
    files = {path.name for path in directory.iterdir()}
    patches = {repo: directory / (repo + ".patch") for repo in entry["trees"]
               if repo + ".patch" in files}
    if extra := files - {STAGE, TEXT, FOCUSED, URLS, *(path.name for path in patches.values())}:
        raise ValueError(f"Unexpected files in {name}: {', '.join(sorted(extra))}")
    added = entry["trees"].keys() - entry["before"].keys()
    if added != entry.get("sources", {}).keys() or added - patches.keys():
        raise ValueError(f"{name} must patch each source it adds and pin its revision under sources")
    note = (directory / TEXT).read_text()
    if not patches or not NOTE.match("1. " + note) or len(note.splitlines()) != 1:
        raise ValueError(f"{name} needs a patch and a note on one line, starting with a **title**")
    return {**entry, "name": name, "patches": patches, "note": note.strip(),
            "focused": directory / FOCUSED if FOCUSED in files else None,
            "urls": directory / URLS if URLS in files else None}


def ordered(entries, landed):
    """Follow each entry with those built on it. This also keeps a batch together."""
    result = []

    def add(entry):
        result.append(entry)
        for other in entries:
            if other["after"] == entry["name"]:
                add(other)

    for entry in entries:
        if entry["name"] in landed:
            raise ValueError(f"{entry['name']} is already in the series")
        if entry["after"] in landed:
            add(entry)
    for entry in entries:
        if entry not in result:
            raise ValueError(f"{entry['name']} was built on {entry['after']}, which has not landed")
    return result


def add_sources(out, entry, trees, pins, sources=None):
    """Fetch the sources an entry adds. The series can have gained one since it was measured."""
    for repo, revision in entry.get("sources", {}).items():
        if pins.setdefault(repo, revision) != revision:
            raise ValueError(f"{entry['name']} pins {repo} at {revision}, not {pins[repo]}")
        if repo in trees:
            continue
        if repo not in CRATES:
            raise ValueError(f"Add {repo} to CRATES in scripts/replay_servo.py")
        path = out / repo
        if not path.exists():
            checkout(path, sources / repo if sources else CRATES[repo].repo, revision)
        tree = git(path, "rev-parse", "HEAD^{tree}")
        verify(path, revision, tree)
        trees = {**trees, repo: tree}
    return trees


def apply(out, entry, trees, indexes):
    """Try the patches in a separate index, leaving the checkout at the end of the series."""
    trees = trees.copy()
    for repo, patch in entry["patches"].items():
        env = {**os.environ, "GIT_INDEX_FILE": str(indexes / repo)}

        def index(*args):
            return subprocess.run(["git", *args], cwd=out / repo, env=env, text=True, check=True,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.strip()

        try:
            index("read-tree", trees[repo])
            index("apply", "--cached", "--whitespace=error-all", patch)
            index("diff", "--cached", "--check", trees[repo])
        except subprocess.CalledProcessError as exc:
            raise ValueError(f"{entry['name']} does not apply to {repo}. "
                             f"Rebase this entry:\n{exc.stdout.strip()}") from None
        tree = index("write-tree")
        if tree == trees[repo]:
            raise ValueError(f"{entry['name']} does not change {repo}")
        trees[repo] = tree
    return trees


def plan(out, entries, sources=None, measured=True):
    """Build and check every new record before changing a file."""
    pins = PINS.copy()
    stages = PINS["patches"].copy()
    trees = stages[-1]["trees"]
    base, group = stages[-1], []
    inventory, _ = reference()
    for entry in entries:
        if entry["urls"]:
            read_urls(entry["urls"], inventory)
    with tempfile.TemporaryDirectory() as indexes:
        for entry in entries:
            name = entry["name"]
            trees = add_sources(out, entry, trees, pins, sources)
            trees = apply(out, entry, trees, Path(indexes))
            files = {repo: f"patches/{name}.patch" if repo == "servo" else f"patches/{name}-{repo}.patch"
                     for repo in entry["patches"]}
            stage = {"name": name, "trees": trees, "files": files}
            if "batch" in entry:
                stage["batch"] = entry["batch"]
            stages.append(stage)
            group.append(entry)
            if entry.get("batch", name) != name:
                continue
            if not entry["focused"]:
                if measured:
                    raise ValueError(f"{name} has no saved comparison")
                base, group = stage, []
                continue
            digest = hashlib.sha256(gzip.decompress(entry["focused"].read_bytes())).hexdigest()
            stage["focused_sha256"] = digest
            # Other stages may have landed since. Keep the builds that were measured.
            first = group[0]
            if (first["after"], first["before"], entry["trees"]) != (base["name"], base["trees"], trees):
                stage["recorded_sources"] = {
                    "sha256": digest, "stages": [first["after"], name],
                    "before": first["before"], "after": entry["trees"],
                }
            load_pair(base["name"], stage, inventory, entry["focused"])
            base, group = stage, []
    list(comparisons(stages))
    return stages


def check(out, names, sources=None):
    """Try entries at the end of the series, measured or not, without landing them."""
    landed = [stage["name"] for stage in PINS["patches"]]
    entries = {}
    names = list(names)
    for name in names:
        if name not in entries:
            entries[name] = load(name)
            # A dependency can be pending too.
            if (DATA / PENDING / entries[name]["after"]).exists():
                names.append(entries[name]["after"])
    entries = ordered(list(entries.values()), landed)
    prepare(out, sources)
    stages = plan(out, entries, sources, measured=False)[len(landed):]
    failures = 0
    for repo in SOURCES:
        patches = [(entry["patches"][repo], stage["trees"][repo])
                   for entry, stage in zip(entries, stages) if repo in entry["patches"]]
        if patches:
            failures += check_series(out / repo, PINS["patches"][-1]["trees"][repo], patches, repo == "servo")
    if failures:
        raise ValueError(f"New rustfmt differences in {failures} file changes")
    return [entry["name"] for entry in entries]


def land(out, names, sources=None):
    """Append pending entries to the series and replay the result."""
    landed = [stage["name"] for stage in PINS["patches"]]
    entries = ordered([load(name) for name in dict.fromkeys(names)], landed)
    prepare(out, sources)
    stages = plan(out, entries, sources)
    readme = DATA / "README.md"
    lines = readme.read_text().splitlines(keepends=True)
    end = notes(lines)[len(landed)] + 1
    lines[end:end] = [f"{number}. {entry['note']}\n"
                      for number, entry in enumerate(entries, len(landed) + 1)]

    for entry, stage in zip(entries, stages[len(landed):]):
        for repo, path in entry["patches"].items():
            path.rename(DATA / stage["files"][repo])
        if entry["focused"]:
            entry["focused"].rename(DATA / "results/focused" / (entry["name"] + ".json.gz"))
        directory = DATA / PENDING / entry["name"]
        (directory / STAGE).unlink()
        (directory / TEXT).unlink()
        (directory / URLS).unlink(missing_ok=True)
        directory.rmdir()
    readme.write_text("".join(lines))
    PINS["patches"][:] = stages
    for entry in entries:
        PINS.update(entry.get("sources", {}))
    dump(DATA / "pins.json", PINS)
    (DATA / "results/focused.md").write_text(render())
    prepare(out, sources)
    return [entry["name"] for entry in entries]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", metavar="NAME", nargs="*", help="pending entries to land")
    parser.add_argument("--park", metavar="STAGE",
                        help="move this stage and all later ones to servo/pending")
    parser.add_argument("--check", action="store_true",
                        help="only check that the entries apply and are formatted, measured or not")
    parser.add_argument("--out", type=Path, help="replay directory, at or before the end of the series")
    parser.add_argument("--sources", type=Path, help="read pins from local source clones")
    args = parser.parse_args()
    if bool(args.park) == bool(args.names) or args.park and args.check:
        parser.error("Pass either --park STAGE or the entries to land or check")
    if args.park:
        if args.park not in [stage["name"] for stage in PINS["patches"]]:
            parser.error(f"Unknown stage {args.park}")
        print("Parked", *park(args.park))
        return
    if not args.out:
        parser.error("Pass the replay directory with --out")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    sources = args.sources.resolve() if args.sources else None
    if args.check:
        print("Checked", *check(out, args.names, sources))
    else:
        print("Landed", *land(out, args.names, sources))


if __name__ == "__main__":
    main()
