"""Prepare a private, unnumbered Acid3 continuation on a locally verified Mac stack."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ANCHOR = "c2f8fef167da88d472eec26ffa43741c52a607bb"
ANCHOR_SHA = "f0482eb29ab750acc3871361f1ae50b758245e690f0fc1c133ff2e91e6c77e61"
TIP = "fd988dd7b31ebbe44081ac905e7e7109aa82a9ae"
REVIEW_SHA = "037da830fc0cdec142005ec45aa9bfda81dcc459490db32a8008bedef7347732"
BASES = {"pr67": "e31025824b9380ae38d2350d02d13e8a99202943"}
HTML_PIN = "d7232d746d3112f08926d169591576bd12fe2fdf"
HTML_TREE = "3eea4129f6602835f80a190861c8ab62b55aa9d9"
HTML_POP = "88c86187f350b0111b93718de8f5a44c2d16a72d"
HTML_CRATE = (
    b'    "html5ever": Crate("https://github.com/servo/html5ever.git", "html5ever", "0.40.1",\n'
    b'                       "456a1a377e608e555d22ddab27ac0114bc7a7b4199078108e34c2aeae6c9b130",\n'
    b'                       "html5ever"),\n'
)
VERIFY = "5ef48350d4f8aab5293970c7ecf279d5727c18f9"
VERIFY_SHA = "aebc6f7e05d9d23b6ae46b8eadec624d83c5607abfa25afb699c442cceefcd2c"
WPT = "c154e12b61df783fb65da501f1b414c4a35db3bb"
REPO = "https://github.com/jonathanKingston/browser-engine-experiments"
SCRIPTS = "setup compare run replay_interop parity servo_score replay_servo servo_wpt"
METADATA = (
    "servo/previous.json",
    "servo/results/browsers.json",
    "blitz/pins.json",
    "blitz/results/parity/browsers.json",
)


def git(repo, *args, data=None):
    env = dict(
        os.environ,
        GIT_OPTIONAL_LOCKS="0",
        GIT_ALLOW_PROTOCOL="file",
        GIT_NO_LAZY_FETCH="1",
        GIT_NO_REPLACE_OBJECTS="1",
    )
    for name in (
        "DIR",
        "WORK_TREE",
        "COMMON_DIR",
        "INDEX_FILE",
        "OBJECT_DIRECTORY",
        "ALTERNATE_OBJECT_DIRECTORIES",
    ):
        env.pop("GIT_" + name, None)
    return subprocess.check_output(["git", "-C", repo, *args], input=data, env=env)


def show(repo, revision, path):
    return git(repo, "show", f"{revision}:{path}")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def edits(data):
    return [
        line
        for line in data.splitlines(keepends=True)
        if line.startswith((b"diff --git ", b"+", b"-"))
    ]


def private_repository(path, source):
    objects = git(source, "rev-parse", "--git-path", "objects").decode().strip()
    git(path.parent, "init", "-q", "--bare", path)
    alternate = (source / objects).resolve(strict=True)
    # Avoid increasing Git's alternates depth for shared object stores.
    stores = []
    seen = set()

    def flatten(directory):
        here = directory.resolve(strict=True)
        if here in seen:
            return
        seen.add(here)
        info = here / "info/alternates"
        if info.exists():
            for child in info.read_text().splitlines():
                if child:
                    flatten(here / child)
        stores.append(str(here))

    flatten(alternate)
    (path / "objects/info/alternates").write_text("".join(p + "\n" for p in stores))


def private_index(path, source, tree):
    private_repository(path, source)
    git(path, "read-tree", tree)


def apply_patch(db, data, before):
    git(db, "apply", "--cached", "--whitespace=error-all", "-", data=data)
    after = git(db, "write-tree").decode().strip()
    if before == after:
        raise ValueError("Patch made no change")
    git(db, "diff", "--check", before, after)
    return after


def include_html_crate(script):
    """Preserve the canonical dependency list and add the separate HTML parser."""
    if b'"html5ever": Crate(' in script:
        if script.count(HTML_CRATE) != 1:
            raise ValueError("Review the existing HTML parser crate declaration")
        return script
    required = (
        b'    directory: str = "."',
        b"out / key / CRATES[key].directory",
        b"crates = [key for key in CRATES if key in active]",
        b"lock.write_bytes(local_lock(original, crates))",
    )
    if any(script.count(field) != 1 for field in required):
        raise ValueError("Review the canonical replay script before adding html5ever")
    anchor = b'    "xml5ever": Crate('
    if script.count(anchor) != 1:
        raise ValueError("Expected the canonical XML parser crate")
    return script.replace(anchor, HTML_CRATE + anchor)


def html_source(args):
    source = args.html5ever_source or args.sources / "html5ever"
    if not source.is_dir():
        raise ValueError(
            "Supply --html5ever-source with the local pinned HTML parser repository"
        )
    tree = git(source, "rev-parse", "--verify", HTML_PIN + "^{tree}").decode().strip()
    if tree != HTML_TREE:
        raise ValueError("Unexpected HTML parser source tree")
    return source


def marked(tree, db, content):
    paths = [
        line.split()[2][2:].decode()
        for line in content.splitlines()
        if line.startswith(b"diff --git ")
    ]
    if not paths:
        raise ValueError("Missing file names in patch")
    return sha(git(db, "ls-tree", "-r", "-z", tree, "--", *paths))


def lines_digest(content):
    return sha(b"".join(edits(content)))


def reviewed():
    data = (HERE / "reviewed.json").read_bytes()
    if sha(data) != REVIEW_SHA:
        raise ValueError("Changed review manifest")
    return json.loads(data)


def select(repo, tip, through, drafts):
    result = {}
    published = json.loads(show(repo, tip, "servo/pins.json"))
    if published["wpt"] != WPT or published["html5ever"] != HTML_PIN:
        raise ValueError("Unexpected WPT or HTML parser pin")
    for name, record in reviewed().items():
        dep = record["source"]
        matching = [s for s in published["patches"] if s["name"] == name]
        local = HERE / "sources" / (name + ".patch")
        if len(matching) == 1 and set(matching[0]["files"]) == {dep}:
            path = "servo/" + matching[0]["files"][dep]
            raw = show(repo, tip, path)
            source = f"{REPO}/blob/{tip}/{path}"
            if lines_digest(raw) != record["edits"]:
                raise ValueError(f"Review changed source edits for {name}")
        elif (
            drafts and not matching and name in ("objectdocs", "xmlmatch", "textcount")
        ):
            raw = local.read_bytes()
            source = "local candidate"
        else:
            raise ValueError(
                f"Need a committed {name} source or an explicitly selected reviewed candidate"
            )
        data = local.read_bytes() if local.exists() else raw
        if sha(data) != record["sha256"]:
            raise ValueError(f"Review changed patch bytes for {name}")
        result[name] = (dep, data, record, source, sha(raw))
        if name == through:
            break
    return result


def base_inputs(args):
    anchor = show(args.tracker, ANCHOR, "servo/pins.json")
    if sha(anchor) != ANCHOR_SHA:
        raise ValueError("Changed private #79 manifest")
    original = json.loads(anchor)
    base = args.base or ANCHOR
    raw = (
        args.local_pins.read_bytes()
        if args.local_pins
        else show(args.tracker, base, "servo/pins.json")
    )
    pins = json.loads(raw)
    n = len(original["patches"])
    if pins["patches"][:n] != original["patches"] or any(
        pins.get(k) != v
        for k, v in original.items()
        if k not in ("patches", "inventory_sha256", "reference_sha256")
    ):
        raise ValueError(
            "Expected the unformatted #79 source prefix and dependency pins"
        )
    if len({s["name"] for s in pins["patches"]}) != len(pins["patches"]):
        raise ValueError("Duplicate stage name in the source manifest")

    def read(relative):
        if args.local_pins:
            parent = args.local_pins.parent.resolve()
            path = (parent / relative).resolve(strict=True)
            if not path.is_relative_to(parent):
                raise ValueError("Local patch is outside the input manifest")
            return path.read_bytes()
        return show(args.tracker, base, "servo/" + relative)

    return pins, n, sha(raw), read


def check_checkout(repo, commit, tree):
    if git(repo, "rev-parse", "--is-bare-repository") == b"true\n":
        return "object store"
    if git(repo, "rev-parse", "HEAD").decode().strip() != commit:
        raise ValueError(f"Wrong revision in {repo}")
    git(repo, "diff", "--cached", "--quiet", tree, "--")
    git(repo, "diff", "--quiet")
    if git(repo, "ls-files", "--others", "--exclude-standard"):
        raise ValueError(f"Untracked files in {repo}")
    return "matching staged checkout"


def integrate(args, pins, n, read, selected, tmp):
    stages = pins["patches"]
    before = len(stages)
    trees = stages[n - 1]["trees"].copy()
    deps = {row[0] for row in selected.values()} | {
        dep for s in stages[n:] for dep in s["files"]
    }
    stores = {}
    initial = trees.copy()
    paths = {}
    for dep in sorted(deps):
        if not re.fullmatch("[a-z][a-z0-9-]*", dep):
            raise ValueError("Unexpected dependency name")
        path = args.sources / dep
        if dep == "html5ever" and (dep not in stages[-1]["trees"] or not path.is_dir()):
            path = html_source(args)
        if not path.is_dir():
            raise ValueError(f"Missing replay source {dep}")
        if dep == "html5ever" and pins.setdefault(dep, HTML_PIN) != HTML_PIN:
            raise ValueError("Conflicting HTML parser revision")
        if dep not in initial:
            initial[dep] = (
                git(path, "rev-parse", "--verify", pins[dep] + "^{tree}")
                .decode()
                .strip()
            )
        stores[dep] = tmp / dep
        paths[dep] = path
        private_index(stores[dep], path, initial[dep])
    existing = {}
    hashes = []
    for stage in stages[n:]:
        for dep, rel in stage["files"].items():
            content = read(rel)
            src = trees.get(dep, initial[dep])
            trees[dep] = apply_patch(stores[dep], content, src)
            hashes.append({"stage": stage["name"], "file": rel, "sha256": sha(content)})
            existing[(dep, lines_digest(content))] = (stage["name"], src, trees[dep])
        if trees != stage["trees"]:
            raise ValueError(f"Unverified source tree at {stage['name']}")
    checks = {
        key: check_checkout(path, pins[key], trees[key])
        for key, path in paths.items()
        if key in trees
    }
    files = {}
    rows = []
    skipped = {}
    covered = {}
    expected = {}
    for name, (dep, content, record, source, srcsha) in selected.items():
        covered[dep] = covered.get(dep, b"") + b"\n" + content
        expected[dep] = record["target_paths"]
        db = stores[dep]
        start = trees.get(dep, initial[dep])
        prior = existing.get((dep, lines_digest(content)))
        if prior:
            old, pre, post = prior
            if (
                marked(pre, db, content) != record["before_paths"]
                or marked(post, db, content) != record["after_paths"]
            ):
                raise ValueError(f"Review divergent source around existing {name}")
            skipped[name] = old
            continue
        if any(s["name"] == name for s in stages):
            raise ValueError(f"Different existing implementation for {name}")
        if name == "objectchild" and trees.get("html5ever") != HTML_POP:
            raise ValueError("The object loader needs the reviewed HTML parser")
        if marked(start, db, content) != record["before_paths"]:
            raise ValueError(
                f"The files changed by {name} differ from the reviewed source. Recheck this patch."
            )
        after = apply_patch(db, content, start)
        if marked(after, db, content) != record["after_paths"] or (
            n == before and after != record["tree"]
        ):
            raise ValueError(f"Unexpected source after {name}")
        relative = "acid3-local/" + name + ".patch"
        trees[dep] = after
        stages.append({"name": name, "files": {dep: relative}, "trees": trees.copy()})
        files["servo/" + relative] = content
        rows.append(
            {
                "stage": name,
                "dependency": dep,
                "source": source,
                "source_sha256": srcsha,
                "sha256": sha(content),
                "before_tree": start,
                "after_tree": after,
            }
        )
    for key, data in covered.items():
        if marked(trees[key], stores[key], data) != expected[key]:
            raise ValueError(
                f"Source drift after selected {key} patches. Check for overlapping changes or reversions."
            )
    for row in reversed(rows):
        db = stores[row["dependency"]]
        git(
            db,
            "apply",
            "--reverse",
            "--cached",
            "-",
            data=files["servo/acid3-local/" + row["stage"] + ".patch"],
        )
        if git(db, "write-tree").decode().strip() != row["before_tree"]:
            raise ValueError(f"Reverse check failed at {row['stage']}")
    return files, {
        "canonical_count": before,
        "suffix": hashes,
        "checkouts": checks,
        "skipped": skipped,
        "changes": rows,
        "target": stages[-1]["name"],
        "trees": trees,
    }


def prepare(args):
    base = args.base or ANCHOR
    out = args.out.resolve()
    if out.exists():
        raise ValueError("Use a fresh output directory")
    for revision in (args.tip, base):
        if (
            not re.fullmatch("[0-9a-f]{40}", revision)
            or git(args.tracker, "cat-file", "-t", revision) != b"commit\n"
        ):
            raise ValueError("Supply full local commit IDs")
    pins, n, digest, read = base_inputs(args)
    selected = select(args.tracker, args.tip, args.through, args.allow_drafts)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        files, info = integrate(args, pins, n, read, selected, Path(tmp))
    for filename in [*METADATA, *("scripts/" + m + ".py" for m in SCRIPTS.split())]:
        files[filename] = show(args.tracker, base, filename)
    runner = "scripts/replay_servo.py"
    if "html5ever" in info["trees"]:
        files[runner] = include_html_crate(files[runner])
    for key in info["trees"].keys() - {"servo", "stylo"}:
        if f'"{key}": Crate('.encode() not in files[runner]:
            raise ValueError(f"Update the replay tooling for new dependency {key}")
    verifier = "scripts/servo_acid3.py"
    files[verifier] = show(args.tracker, VERIFY, verifier)
    if sha(files[verifier]) != VERIFY_SHA:
        raise ValueError("Unexpected verifier")
    info.update(
        anchor=ANCHOR,
        base=None if args.local_pins else base,
        input_pins_sha256=digest,
        tip=args.tip,
        wpt=WPT,
        verifier=VERIFY,
        status="private source validation only",
    )
    files["servo/pins.json"] = (json.dumps(pins, indent=2) + "\n").encode()
    files["source.json"] = (json.dumps(info, indent=2) + "\n").encode()
    files["target.txt"] = (info["target"] + "\n").encode()
    out.mkdir()
    for name, data in files.items():
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    (out / "SHA256SUMS").write_text(
        "".join(f"{sha(data)}  {name}\n" for name, data in sorted(files.items()))
    )
    print(
        f"Verified {len(info['suffix'])} existing patch files and {len(info['changes'])} new Acid3 changes through {info['target']}."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tracker", type=Path, default=Path.cwd())
    base = parser.add_mutually_exclusive_group()
    base.add_argument("--base", help="Full private Mac commit above #79")
    base.add_argument("--local-pins", type=Path, help="Unpublished Mac servo/pins.json")
    parser.add_argument("--tip", default=TIP, help="Full private source commit")
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--html5ever-source", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--allow-drafts", action="store_true")
    parser.add_argument("--through", choices=list(reviewed()), default="textcount")
    try:
        prepare(parser.parse_args())
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Could not prepare Acid3. {error}\n")


if __name__ == "__main__":
    main()
