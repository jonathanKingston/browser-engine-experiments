"""Park unmerged Servo stages in their own directories and land them on the series one at a time."""
import argparse
from contextlib import ExitStack, contextmanager
from itertools import count
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from check_patch_format import check_series
from parity import changes
from replay_servo import CRATES, SOURCES, lint, prepare, verify
from servo_dashboard import NOTE
from servo_pending import FOCUSED, PENDING, STAGE, URLS, metadata, read_urls
from servo_results import comparisons, load_pair, render, warn_replay
from servo_score import DATA, PINS, reference
from setup import checkout, git

TEXT = "note.md"


def notes(lines):
    return {int(match[1]): i for i, line in enumerate(lines) if (match := NOTE.match(line))}


@contextmanager
def edit_series():
    """Keep every original until the table and replay have both succeeded."""
    with tempfile.TemporaryDirectory(dir=DATA.parent) as tmp, ExitStack() as undo:
        serial = count()
        # Preserve the list object as well as the top-level source pins.
        undo.callback(PINS.update, PINS.copy())
        undo.callback(PINS.clear)
        undo.callback(PINS["patches"].__setitem__, slice(None), PINS["patches"].copy())

        def move(source, target=None):
            # Moving into the temporary directory defers deletion until commit.
            if target is None:
                target = Path(tmp) / str(next(serial))
            if target.exists() or target.is_symlink():
                raise ValueError(f"Destination already exists: {target}")
            missing = []
            parent = target.parent
            while not parent.exists():
                missing.append(parent)
                parent = parent.parent
            for parent in reversed(missing):
                parent.mkdir()
                undo.callback(parent.rmdir)
            source.rename(target)
            undo.callback(target.rename, source)

        def write(path, text):
            temporary = Path(tmp) / str(next(serial))
            temporary.write_text(text)
            if path.exists():
                move(path)
            move(temporary, path)

        yield move, write
        undo.pop_all()


def update_series(write, stages, lines):
    PINS["patches"][:] = stages
    write(DATA / "README.md", "".join(lines))
    write(DATA / "pins.json", json.dumps(PINS, indent=2) + "\n")
    write(DATA / "results/focused.md", render())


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

    inventory, _ = reference()
    names = {stage["name"] for stage in parked}
    for base, group in comparisons(stages):
        stage = group[-1]
        if stage["name"] in names and "focused_sha256" in stage:
            path = DATA / "results/focused" / (stage["name"] + ".json.gz")
            load_pair(base, stage, inventory, path)

    with edit_series() as (move, write):
        for stage, entry, note in entries:
            directory = DATA / PENDING / stage["name"]
            for repo, file in stage["files"].items():
                move(DATA / file, directory / (repo + ".patch"))
            if "focused_sha256" in stage:
                entry["focused_sha256"] = stage["focused_sha256"]
                move(DATA / "results/focused" / (stage["name"] + ".json.gz"), directory / FOCUSED)
            write(directory / STAGE, json.dumps(entry, indent=2) + "\n")
            write(directory / TEXT, note)
            for repo in entry.get("sources", {}):
                del PINS[repo]
        dropped = {index[number] for number in range(start + 1, len(stages) + 1)}
        update_series(write, stages[:start], [line for i, line in enumerate(lines) if i not in dropped])
    return [stage["name"] for stage, _, _ in entries]


def load(name):
    if not name or name in (".", "..") or Path(name).name != name:
        raise ValueError(f"Invalid pending entry name: {name}")
    directory = DATA / PENDING / name
    entry = metadata(directory)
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
    """Follow each entry with those built on it. This also keeps a batch together.

    An entry measured on one stage can need another one first, which lands_after names.
    """
    result = []
    placed = set(landed)

    def parents(entry):
        return {entry["after"], entry.get("lands_after", entry["after"])}

    def add(entry):
        result.append(entry)
        placed.add(entry["name"])
        batch = entry.get("batch", entry["name"])
        # An entry can be built on the middle of a batch. Finish the batch first.
        for other in sorted(entries, key=lambda other: other.get("batch", other["name"]) != batch):
            if other["name"] not in placed and entry["name"] in parents(other) <= placed:
                add(other)

    for entry in entries:
        if entry["name"] == "base" or entry["name"] in landed:
            raise ValueError(f"{entry['name']} is already in the series")
    for entry in entries:
        if entry["name"] not in placed and parents(entry) <= set(landed):
            add(entry)
    for entry in entries:
        if entry not in result:
            missing = " and ".join(sorted(parents(entry) - placed))
            raise ValueError(f"{entry['name']} was built on {missing}, which has not landed")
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


def destinations(entries):
    """Check the whole set before moving anything, including names shared across repos."""
    used = {path.casefold() for stage in PINS["patches"] for path in stage["files"].values()}
    for entry in entries:
        name = entry["name"]
        files = {repo: f"patches/{name}.patch" if repo == "servo" else f"patches/{name}-{repo}.patch"
                 for repo in entry["patches"]}
        targets = list(files.values())
        if entry["focused"]:
            targets.append(f"results/focused/{name}.json.gz")
        for path in targets:
            if path.casefold() in used or (DATA / path).exists() or (DATA / path).is_symlink():
                raise ValueError(f"Destination already exists or is used twice: {path}")
            used.add(path.casefold())
        yield files


def plan(out, entries, sources=None, measured=True):
    """Build and check every new record before changing a file."""
    pins = PINS.copy()
    stages = PINS["patches"].copy()
    inventory, _ = reference()
    files = list(destinations(entries))
    group = []
    with tempfile.TemporaryDirectory() as indexes:
        for entry, paths in zip(entries, files):
            name = entry["name"]
            if entry["urls"]:
                read_urls(entry["urls"], inventory)
            previous = stages[-1]
            trees = add_sources(out, entry, previous["trees"], pins, sources)
            trees = apply(out, entry, trees, Path(indexes))
            stage = {"name": name, "trees": trees, "files": paths}
            if "batch" in entry:
                stage["batch"] = entry["batch"]
            stages.append(stage)
            group.append((entry, previous, trees))
            if entry.get("batch", name) != name:
                continue
            if entry["focused"]:
                for item, parent, result in group:
                    if item["before"] == parent["trees"] and item["trees"] != result:
                        raise ValueError(f"{item['name']} changed on the same base. Remeasure {name}")
                for (prior, _, _), (item, _, _) in zip(group, group[1:]):
                    if (prior["name"], prior["trees"]) != (item["after"], item["before"]):
                        raise ValueError(f"Unexpected predecessor for {item['name']} in batch {name}")
                first, base, _ = group[0]
                stage["focused_sha256"] = entry["focused_sha256"]
                # A clean replay on a different base is not the original measurement.
                if "recorded_sources" in entry:
                    stage["recorded_sources"] = entry["recorded_sources"]
                elif (first["after"], first["before"], entry["trees"]) != (base["name"], base["trees"], trees):
                    stage["recorded_sources"] = {
                        "sha256": stage["focused_sha256"], "stages": [first["after"], name],
                        "before": first["before"], "after": entry["trees"],
                    }
                before, after = load_pair(base["name"], stage, inventory, entry["focused"])
                warn_replay(base["name"], stage, base["trees"])
                for change in changes(before, after):
                    if not change[4] or change[3] == "PASS" or change[4] in (
                            "CRASH", "TIMEOUT", "ERROR", "SKIP", "NOTRUN", "PRECONDITION_FAILED"):
                        print(name, json.dumps(change, ensure_ascii=False), file=sys.stderr)
            elif measured:
                raise ValueError(f"{name} has no saved comparison")
            group = []
    list(comparisons(stages))
    return stages


def pending(out, names, sources=None):
    """Work out the trees of entries and their pending ancestors at the end of the series."""
    landed = [stage["name"] for stage in PINS["patches"]]
    entries = {}
    names = list(names)
    for name in names:
        if name not in entries:
            entries[name] = load(name)
            # Include pending ancestors and the endpoint of a changed batch.
            entry = entries[name]
            for parent in (entry["after"], entry.get("lands_after", entry["after"])):
                if (DATA / PENDING / parent).exists():
                    names.append(parent)
            if entry.get("batch", name) != name:
                names.append(entry["batch"])
    entries = ordered(list(entries.values()), landed)
    prepare(out, sources)
    return entries, plan(out, entries, sources, measured=False)[len(landed):]


def materialize(out, trees, directory):
    """Write the trees to worktrees, because the replay only resumes from landed stages."""
    root = out / directory
    for repo, tree in trees.items():
        path = root / repo
        if not path.exists():
            git(out / repo, "worktree", "add", "--detach", "--no-checkout", path, "HEAD")
        git(path, "read-tree", "--reset", "-u", tree)
    return root


def check(out, names, sources=None):
    """Try entries at the end of the series, measured or not, without landing them."""
    entries, stages = pending(out, names, sources)
    failures = 0
    for repo in SOURCES:
        patches = [(entry["patches"][repo], stage["trees"][repo])
                   for entry, stage in zip(entries, stages) if repo in entry["patches"]]
        if patches:
            failures += check_series(out / repo, PINS["patches"][-1]["trees"][repo], patches, repo == "servo")
    if failures:
        raise ValueError(f"New rustfmt differences in {failures} file changes")
    return [entry["name"] for entry in entries]


def check_rooting(out, names, jobs, sources=None):
    """Lint the series with these entries on top, without landing them."""
    entries, stages = pending(out, names, sources)
    trees = (stages or PINS["patches"])[-1]["trees"]
    lint(materialize(out, trees, "rooting"), trees, jobs)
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

    with edit_series() as (move, write):
        for entry, stage in zip(entries, stages[len(landed):]):
            for repo, path in entry["patches"].items():
                move(path, DATA / stage["files"][repo])
            if entry["focused"]:
                move(entry["focused"], DATA / "results/focused" / (entry["name"] + ".json.gz"))
            move(DATA / PENDING / entry["name"])
            PINS.update(entry.get("sources", {}))
        update_series(write, stages, lines)
        try:
            prepare(out, sources)
        except BaseException:
            # A multi-repo replay can fail partway through. Only back out
            # trees from this plan, using Git's two-tree merge to protect edits.
            added = stages[len(landed):]
            for repo in {repo for stage in added for repo in stage["files"]}:
                original = stages[len(landed) - 1]["trees"].get(repo)
                if original is None:
                    # A newly introduced crate started at the verified checkout.
                    original = git(out / repo, "rev-parse", "HEAD^{tree}")
                current = git(out / repo, "write-tree")
                if current != original and any(current == stage["trees"].get(repo) for stage in added):
                    git(out / repo, "read-tree", "-m", "-u", current, original)
            raise
    return [entry["name"] for entry in entries]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", metavar="NAME", nargs="*", help="pending entries to land")
    parser.add_argument("--park", metavar="STAGE",
                        help="move this stage and all later ones to servo/pending")
    parser.add_argument("--check", action="store_true",
                        help="only check that the entries apply and are formatted, measured or not")
    parser.add_argument("--lint", action="store_true",
                        help="only run the rooting lint on the series with these entries, or on the series alone")
    parser.add_argument("--jobs", type=int, default=12, help="parallel jobs for --lint")
    parser.add_argument("--out", type=Path, help="replay directory, at or before the end of the series")
    parser.add_argument("--sources", type=Path, help="read pins from local source clones")
    args = parser.parse_args()
    if args.check and args.lint:
        parser.error("Pass --check or --lint")
    if bool(args.park) == bool(args.names or args.lint) or args.park and args.check:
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
    elif args.lint:
        print("Checked rooting in the series with",
              *(check_rooting(out, args.names, args.jobs, sources) or ["no entries"]))
    else:
        print("Landed", *land(out, args.names, sources))


if __name__ == "__main__":
    main()
