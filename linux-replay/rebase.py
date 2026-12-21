"""Append private Acid3 sources, optionally followed by layout, to a separate local tracker.

Python 3.10+ and Git. No builds, network, commits, resets or writes in input directories.
Use --sources for offline replay from pinned commits or --replay for validated staged sources.
"""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

PAYLOAD_PINS = "07ea3f03c6613fd64bdafc12e65f99c17793c86bf59fc5360db0f25e0722e009"
PAYLOAD_PATCHES = "50e343612bfc6b43f54b10d26e46082a8b5321bb241dd2fc55175fc922b1dd66"
PAYLOAD_RUNNER = "521395af088c683a15e63bc6d5b551896317cba7d53e051fd424b1a4551e75bc"
ACID_CHECK = "scripts/servo_acid3.py"
ACID_SHA = "aebc6f7e05d9d23b6ae46b8eadec624d83c5607abfa25afb699c442cceefcd2c"
# All named trees, including the unformatted historyobjects checkpoint, in canonical JSON.
UNFORMATTED = {
    "zerometrics": "d50a90c5f4289524a07c337ca88511ae1bdc86d0a37853dd0db02661c5f24e17",
    "nooverflow": "bafec0f3a998d9d653a3aa5f72da97264df4d4711a52490c27183746e594e8f0",
}
HTML = "html5ever"
PINS = "servo/pins.json"
RUNNER = "scripts/replay_servo.py"
ANCHOR = "historyobjects"
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
ENV.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_OPTIONAL_LOCKS="0",
           GIT_ALLOW_PROTOCOL="", GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1",
           GIT_NO_REPLACE_OBJECTS="1", LC_ALL="C")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def compact(item):
    return json.dumps(item, sort_keys=True, separators=(",", ":")).encode()


def pretty(item):
    return (json.dumps(item, indent=2) + "\n").encode()


def read(root, rel):
    path = Path(rel)
    require(not path.is_absolute() and ".." not in path.parts and path.as_posix() == rel,
            f"Unsafe relative path {rel!r}")
    source = root / path
    require(source.resolve().is_relative_to(root) and source.is_file(), f"Missing local file {source}")
    return source.read_bytes()


def load_pins(data):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "Duplicate JSON key")
        return result
    return json.loads(data, object_pairs_hook=unique)


def git(repo, *options, data=None, exact=False):
    cmd = ["git", "-c", "core.fsmonitor=false", "-c", "gc.auto=0", "-C", str(repo), *options]
    run = subprocess.run(cmd, env=ENV, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    warning = run.stderr.decode(errors="replace")
    if run.returncode or (exact and re.search(r"offset|warning:|error:|fuzz", warning, re.I)):
        raise ValueError(f"{repo.name} git {options[0]} failed. {warning.strip()[:1600]}")
    return run.stdout


def oid(repo, *options, data=None):
    result = git(repo, *options, data=data).decode().strip()
    require(re.fullmatch("[0-9a-f]{40}", result), f"Expected a Git object ID, got {result!r}")
    return result


def payload(root):
    data = read(root, PINS)
    require(sha(data) == PAYLOAD_PINS, "Unknown payload manifest")
    pins = load_pins(data)
    stages = pins["patches"][566:]
    patches = {p: read(root, "servo/" + p) for s in stages for p in s["files"].values()}
    require(sha(compact({p: sha(d) for p, d in patches.items()})) == PAYLOAD_PATCHES,
            "Payload patch digest mismatch")
    runner = read(root, RUNNER)
    require(sha(runner) == PAYLOAD_RUNNER, "Unknown payload replay script")
    return pins, patches, runner


def crates(code):
    assignments = [n.value for n in ast.parse(code).body if isinstance(n, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == "CRATES" for t in n.targets)]
    require(len(assignments) == 1 and isinstance(assignments[0], ast.Dict), "Unsupported CRATES map")
    mapping = assignments[0]
    out = {}
    for node, value in zip(mapping.keys, mapping.values):
        key = ast.literal_eval(node)
        require(isinstance(key, str) and key not in out and isinstance(value, ast.Call)
                and isinstance(value.func, ast.Name) and value.func.id == "Crate"
                and 4 <= len(value.args) <= 5 and not value.keywords, f"Unsupported crate {key}")
        out[key] = tuple(ast.literal_eval(v) for v in value.args)
        require(all(isinstance(s, str) for s in out[key]), f"Nonliteral crate {key}")
    return out


def add_html(runner, supplied, active, lock):
    old = crates(runner)
    require(HTML not in old and "CRATES = {\n" in runner.decode(), "Conflicting HTML parser map")
    require(active - {"servo", "stylo"} <= old.keys(), "Missing registry mapping")
    require(not any(v[1] in {HTML, "markup5ever"} for v in old.values()),
            "Existing html5ever or markup5ever override")
    declaration = supplied.split(b'    "html5ever": Crate(', 1)[1].split(b'    "xml5ever":', 1)[0]
    addition = b'    "html5ever": Crate(' + declaration
    anchor = b'    "xml5ever": Crate('
    if runner.count(anchor) == 1:
        text = runner.replace(anchor, addition + anchor, 1)
    else:
        text = runner.replace(b"CRATES = {\n", b"CRATES = {\n" + addition, 1)
    expected = {**old, HTML: crates(supplied)[HTML]}
    require(crates(text) == expected, "Changed existing registry mappings")
    for repo in (active - {"servo", "stylo"}) | {HTML}:
        _, name, version, checksum, *_ = expected[repo]
        package = (f'\nname = "{name}"\nversion = "{version}"\n'
                   'source = "registry+https://github.com/rust-lang/crates.io-index"\n'
                   f'checksum = "{checksum}"\n').encode()
        require(lock.count(package) == 1, f"Unexpected Cargo.lock entry for {name}")
    require(lock.count(b'\nname = "markup5ever"\nversion = "0.40.0"\n'
                       b'source = "registry+https://github.com/rust-lang/crates.io-index"\n'
                       b'checksum = "0ab3dc68ac4a0f5719e560136778c1ee716e296030d75dbd4484e37e39e3a842"\n') == 1,
            "Unexpected markup5ever dependency")
    return text


def validate(pins, original):
    for key in ("wpt", "inventory_sha256", "reference_sha256", "servo", "stylo"):
        require(pins[key] == original[key], f"Incompatible {key} pin")
    stages = pins["patches"]
    names = [s["name"] for s in stages]
    require(len(names) == len(set(names)) and "base" not in names, "Duplicate tracker stage")
    require(names[:566] == [s["name"] for s in original["patches"][:566]]
            and names[565] == ANCHOR, "Missing canonical historyobjects prefix")
    collisions = set(names) & {s["name"] for s in original["patches"][566:]}
    require(not collisions, f"Existing payload stages {sorted(collisions)}")
    require(HTML not in pins, "Existing html5ever dependency")
    active = {"servo", "stylo"}
    for stage in stages:
        active.update(stage["files"])
        require(active == stage["trees"].keys() and HTML not in active, f"Dependency collision at {stage['name']}")
        for key, tree in stage["trees"].items():
            require(re.fullmatch(r"[a-zA-Z0-9_-]+", key) and re.fullmatch("[0-9a-f]{40}", tree)
                    and re.fullmatch("[0-9a-f]{40}", pins[key]), f"Invalid source pin {key}")
    return active


class Index:
    """Private Git index and object store. Retain Servo's unchanged tests subtree by ID."""
    def __init__(self, scratch, key, source, revision, expected=None):
        source = source.resolve(strict=True)
        bare = git(source, "rev-parse", "--is-bare-repository").strip() == b"true"
        flag = "--absolute-git-dir" if bare else "--show-toplevel"
        require(Path(os.fsdecode(git(source, "rev-parse", flag).strip())).resolve() == source,
                f"Not a repository root: {source}")
        require(oid(source, "rev-parse", "--verify", revision + "^{commit}") == revision, f"Missing pin for {key}")
        self.db = scratch / key
        self.db.mkdir()
        git(self.db, "init", "--quiet", "--bare", "--template=")
        objects = git(source, "rev-parse", "--path-format=absolute", "--git-path", "objects").strip()
        require(b"\n" not in objects, "Invalid Git object path")
        (self.db / "objects/info/alternates").write_bytes(objects + b"\n")
        tree = oid(self.db, "rev-parse", revision + "^{tree}")
        if expected:
            require(not bare and oid(source, "rev-parse", "HEAD") == revision, f"Wrong replay HEAD for {key}")
            git(source, "diff", "--cached", "--quiet", "--no-ext-diff", "--no-textconv", expected, "--")
            git(source, "diff", "--quiet", "--no-ext-diff", "--no-textconv", "--")
            require(not git(source, "ls-files", "--others", "--exclude-standard"), f"Untracked replay files in {key}")
            tree = expected
        self.servo = key == "servo"
        self.reset(tree)

    def reset(self, tree):
        self.held = b""
        if self.servo:
            roots = git(self.db, "ls-tree", "-z", tree).split(b"\0")[:-1]
            self.held = next(r for r in roots if r.endswith(b"\ttests")) + b"\0"
            paths = [r.split(b"\t", 1)[1].decode() for r in roots if not r.endswith(b"\ttests")]
            files = git(self.db, "ls-tree", "-rz", tree, "--", *paths)
            git(self.db, "read-tree", "--empty")
            git(self.db, "update-index", "-z", "--index-info", data=files)
        else:
            git(self.db, "read-tree", tree)
        require(self.snapshot() == tree, f"Tree reconstruction failed {tree}")

    def snapshot(self):
        self.index_tree = oid(self.db, "write-tree")
        self.tree = self.index_tree
        if self.held:
            entries = git(self.db, "ls-tree", "-z", self.index_tree)
            require(b"\ttests\0" not in entries, "Refusing to modify Servo tests")
            self.tree = oid(self.db, "mktree", "--missing", "-z", data=entries + self.held)
        return self.tree

    def apply(self, patch, reverse=False, exact=False):
        options = ["--reverse"] if reverse else []
        git(self.db, "apply", "--cached", "--whitespace=error-all", "--verbose", *options, "-",
            data=patch, exact=exact)
        return self.snapshot()

    def port(self, patch):
        before = self.index_tree
        marker = b"diff --git "
        preamble, body = patch.split(marker, 1)
        body = marker + body
        for section in body.split(marker)[1:]:
            if b"\nnew file mode " in section:
                continue
            path = section.split()[0][2:].decode()
            source = git(self.db, "show", before + ":" + path)
            for hunk in re.split(br"^@@ [^\n]*\n", section, flags=re.M)[1:]:
                left = b"".join(line[1:] for line in hunk.splitlines(keepends=True)
                                if line.startswith((b" ", b"-")))
                require(left and source.count(left) == 1, f"Missing or ambiguous context in {path}")
        self.apply(patch)
        git(self.db, "diff", "--check", before, self.index_tree)
        updated = git(self.db, "diff", "--full-index", "--binary", "--no-renames",
                      "--no-ext-diff", "--no-textconv", before, self.index_tree)

        def normalized(data):
            data = re.sub(br"^index [a-f0-9]{40}\.\.[a-f0-9]{40}", b"index", data, flags=re.M)
            return re.sub(br"^@@ -\d+(,\d+)? \+\d+(,\d+)? @@", br"@@ -N\1 +N\2 @@", data, flags=re.M)

        require(normalized(body) == normalized(updated), "Changed patch content or context")
        return preamble + updated


def rebuild(pins, repos, files):
    for stage in pins["patches"]:
        for key, path in stage["files"].items():
            repos[key].apply(files["servo/" + path])
        require(all(repos[k].tree == v for k, v in stage["trees"].items()),
                f"Private prefix differs at {stage['name']}")
    print(f"Verified all {len(pins['patches'])} existing stages from local commits", flush=True)


def execute(args, scratch):
    original, patches, supplied = payload(args.payload)
    data = read(args.tracker, PINS)
    pins = load_pins(data)
    active = validate(pins, original)
    stages = pins["patches"]
    start = stages[-1]
    print("Checking private base", start["name"], start["trees"]["servo"], flush=True)
    files = {}
    for stage in stages:
        for rel in stage["files"].values():
            require(rel.endswith(".patch") and not rel.startswith(("acid3-local/", "layout-local/")), f"Unexpected private patch path {rel}")
            files["servo/" + rel] = read(args.tracker, "servo/" + rel)
    for path in ("servo/previous.json", "servo/results/browsers.json", "blitz/pins.json",
                 "blitz/results/parity/browsers.json", "scripts/servo_score.py", "scripts/setup.py",
                 "scripts/servo_wpt.py", RUNNER):
        files[path] = read(args.tracker, path)
    for path in sorted((args.tracker / "scripts").glob("*.py")):
        rel = "scripts/" + path.name
        files[rel] = read(args.tracker, rel)
    if ACID_CHECK not in files:
        verifier = read(args.payload, ACID_CHECK)
        require(sha(verifier) == ACID_SHA, "Unknown Acid3 verifier")
        files[ACID_CHECK] = verifier
    base = args.sources or args.replay
    repos = {}
    for key in sorted(active):
        expected = start["trees"][key] if args.replay else None
        repos[key] = Index(scratch, key, base / key, pins[key], expected)
    if args.sources:
        rebuild(pins, repos, files)
    html = original[HTML]
    repos[HTML] = Index(scratch, HTML, args.html5ever or base / HTML, html)
    lock = git(repos["servo"].db, "show", start["trees"]["servo"] + ":Cargo.lock")
    files[RUNNER] = add_html(files[RUNNER], supplied, active, lock)
    pins[HTML] = html
    anchors = original["patches"][565]
    at_566 = len(stages) == 566
    anchored = at_566 and start["trees"] == anchors["trees"]
    heads = {start["name"]: start["trees"]}
    audit = []
    for stage in original["patches"][566:]:
        name = stage["name"]
        trees = dict(stages[-1]["trees"])
        for key, rel in stage["files"].items():
            repo = repos[key]
            before = repo.tree
            require(not (args.tracker / "servo" / rel).exists(), f"Existing patch file {rel}")
            try:
                candidate = repo.port(patches[rel])
            except ValueError as exc:
                raise ValueError(f"{name} ({key}): {exc}") from exc
            require(repo.tree != before, f"No change at {name}")
            files["servo/" + rel] = candidate
            audit.append(dict(name=name, repo=key, path=rel, before=before, after=repo.tree,
                              input_sha256=sha(patches[rel]), output_sha256=sha(candidate)))
            trees[key] = repo.tree
        if anchored:
            require(trees == stage["trees"], f"Anchor mismatch at {name}")
        require(not any(s["trees"] == trees for s in stages), f"Repeated source boundary at {name}")
        stages.append(dict(name=name, files=stage["files"], trees=trees))
        heads[name] = trees
        print(name, key, repo.tree, flush=True)
        if name == args.through:
            break
    if at_566 and not anchored:
        require(sha(compact(heads)) == UNFORMATTED[args.through],
                "Unexpected unformatted historyobjects or payload trees")
    # Start a fresh index at each tip. Reverse every exported file, then replay the exports.
    for key in {s["repo"] for s in audit}:
        repos[key].reset(stages[-1]["trees"][key])
    for reverse in (True, False):
        for entry in reversed(audit) if reverse else audit:
            repo = repos[entry["repo"]]
            previous, target = entry["before"], entry["after"]
            if reverse:
                previous, target = target, previous
            require(repo.tree == previous, f"Misordered stage {entry['name']}")
            tree = repo.apply(files["servo/" + entry["path"]], reverse=reverse, exact=True)
            require(tree == target, f"Round-trip mismatch at {entry['name']}")
    require(read(args.tracker, PINS) == data, "Tracker changed during replay")
    for path, content in files.items():
        if path.startswith(("servo/acid3-local/", "servo/layout-local/")):
            continue
        if path == ACID_CHECK and not (args.tracker / path).exists():
            continue
        if path != RUNNER:
            require(read(args.tracker, path) == content, f"Tracker input changed at {path}")
    require(add_html(read(args.tracker, RUNNER), supplied, active, lock) == files[RUNNER],
            "Replay script changed during preparation")
    files[PINS] = pretty(pins)
    files["prefixes.json"] = pretty(heads)
    files["target.txt"] = (args.through + "\n").encode()
    files["source.json"] = pretty(dict(source_only=True, base=start["name"], base_pins_sha256=sha(data),
                                       target=args.through, verified_566_anchor=at_566,
                                       patches=audit, pins_sha256=sha(files[PINS])))
    files["SHA256SUMS"] = "".join(f"{sha(d)}  {p}\n" for p, d in sorted(files.items())).encode()
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version="%(prog)s 1.0")
    parser.add_argument("--payload", type=Path, required=True)
    parser.add_argument("--tracker", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="new standalone source tracker")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--sources", type=Path, help="local per-repository Git clones")
    source.add_argument("--replay", type=Path, help="clean replay already staged at the private tip")
    parser.add_argument("--html5ever", type=Path, help="separate local pinned HTML parser Git clone")
    parser.add_argument("--through", choices=("zerometrics", "nooverflow"), default="zerometrics")
    args = parser.parse_args()
    try:
        require(not os.path.lexists(args.out), f"Destination already exists: {args.out}")
        args.out = args.out.absolute()
        for key in ("payload", "tracker", "sources", "replay", "html5ever"):
            path = getattr(args, key)
            if path is not None:
                path = path.resolve(strict=True)
                require(not args.out.resolve().is_relative_to(path), f"Destination inside {path}")
                setattr(args, key, path)
        with tempfile.TemporaryDirectory() as temp:
            files = execute(args, Path(temp))
        args.out.mkdir()
        for name, data in files.items():
            dest = args.out / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(data)
        print("Wrote verified source tracker", args.out)
    except (OSError, ValueError, SyntaxError, KeyError, IndexError, TypeError, StopIteration) as exc:
        parser.exit(1, f"Source replay stopped: {exc}\n")


if __name__ == "__main__":
    main()
