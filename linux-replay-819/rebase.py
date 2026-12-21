"""Append the reconciled Acid3 or Acid3 and layout sources to a private 819+ tracker.

Python 3.10+ and Git. Local objects only. Inputs are read-only. The output is a separate
source tracker. No build, WPT run, scoring or publication is performed.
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

MANIFEST = "a6a175c978295abf0a95fec2e7025524e80c08eb75fe7c323127dfa9250f3616"
ANCHOR = 819
TOOLS = ("setup", "compare", "parity", "replay_interop", "run", "servo_score", "replay_servo",
         "servo_wpt", "servo_acid3", "check_patch_format")
STATIC = ("servo/previous.json", "servo/results/browsers.json", "blitz/pins.json",
          "blitz/results/parity/browsers.json")
PAYLOAD_RUNNER = "521395af088c683a15e63bc6d5b551896317cba7d53e051fd424b1a4551e75bc"
ACID_CHECK = "scripts/servo_acid3.py"
ACID_SHA = "aebc6f7e05d9d23b6ae46b8eadec624d83c5607abfa25afb699c442cceefcd2c"
HTML = "html5ever"
PINS = "servo/pins.json"
RUNNER = "scripts/replay_servo.py"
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
    require(not path.is_absolute() and "\\" not in rel and ".." not in path.parts and path.as_posix() == rel,
            f"Unsafe relative path {rel!r}")
    source = root / path
    require(source.resolve() == source and source.is_file(), f"Missing local file {source}")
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


def payload(root):
    data = read(root, "manifest.json")
    require(sha(data) == MANIFEST, "Unknown 819 source manifest")
    doc = load_pins(data)
    inputs = {"manifest.json": data}
    for stage in doc["patches"]:
        for key, path in stage["files"].items():
            body = read(root, "servo/" + path)
            require(sha(body) == stage["sha256"][key], f"Changed source patch {path}")
            inputs["servo/" + path] = body
    require({p.relative_to(root).as_posix() for p in root.rglob("*.patch")} ==
            set(inputs) - {"manifest.json"}, "Unexpected patch in source package")
    for path, expected in ((RUNNER, PAYLOAD_RUNNER), (ACID_CHECK, ACID_SHA)):
        body = read(root, path)
        require(sha(body) == expected, f"Changed tool {path}")
        inputs[path] = body
    return doc, inputs


def tracker(root, doc):
    files = {PINS: read(root, PINS)}
    pins = load_pins(files[PINS])
    for key, expected in doc["base"].items():
        require(pins.get(key) == expected, f"Different source or WPT pin {key}")
    require(HTML not in pins, "Existing html5ever dependency")
    steps = pins["patches"]
    names = [s["name"] for s in steps]
    require(len(names) >= ANCHOR and len(names) == len(set(names)) and "base" not in names,
            "Missing or duplicate stages")
    require(not set(names).intersection(s["name"] for s in doc["patches"]), "Existing Linux stage")
    active = {"servo", "stylo"}
    occupied = set()
    signed = []
    for i, step in enumerate(steps):
        name = step["name"]
        require(isinstance(name, str) and name and step["files"], "Invalid private stage")
        active.update(step["files"])
        require(HTML not in active and active == step["trees"].keys(), f"Dependency mismatch at {name}")
        for key, tree in step["trees"].items():
            require(re.fullmatch("[a-zA-Z0-9_-]+", key) and re.fullmatch("[0-9a-f]{40}", tree)
                    and re.fullmatch("[0-9a-f]{40}", pins[key]), f"Invalid tree or revision for {key}")
        digests = {}
        for key, path in step["files"].items():
            require(re.fullmatch(r"[\w./-]+\.patch", path) and path.casefold() not in occupied
                    and not path.casefold().startswith(("acid3-local/", "layout-local/")),
                    f"Duplicate or conflicting patch path {path}")
            occupied.add(path.casefold())
            body = read(root, "servo/" + path)
            files["servo/" + path] = body
            digests[key] = sha(body)
        if i < ANCHOR:
            signed.append(dict(name=name, trees=step["trees"], patches=digests))
    digest = sha(compact(signed))
    labels = [k for k, v in doc["anchors"].items() if v["prefix_sha256"] == digest]
    require(len(labels) == 1, "Unrecognized first 819 private source stages")
    for path in STATIC:
        files[path] = read(root, path)
    for tool in TOOLS:
        path = "scripts/" + tool + ".py"
        if tool in ("servo_acid3", "check_patch_format") and not (root / path).exists():
            continue
        files[path] = read(root, path)
    return pins, files, labels[0]


def verify_tail(pins, repos, files):
    """A staged checkout proves the tip. Verify each later transition against the 819 anchor."""
    steps = pins["patches"]
    for reverse in (True, False):
        positions = range(ANCHOR, len(steps))
        for i in reversed(positions) if reverse else positions:
            step = steps[i]
            for key, path in step["files"].items():
                repos[key].apply(files["servo/" + path], reverse=reverse)
            expected = steps[i - int(reverse)]["trees"]
            for key, repo in repos.items():
                tree = expected.get(key) or oid(repo.db, "rev-parse", pins[key] + "^{tree}")
                require(repo.tree == tree, f"Private transition mismatch at {step['name']}")


def verify_export(repos, audit, files):
    for key in {item["repo"] for item in audit}:
        repos[key].reset(repos[key].tree)
    for reverse in (True, False):
        for item in reversed(audit) if reverse else audit:
            repo = repos[item["repo"]]
            left, right = item["before"], item["after"]
            if reverse:
                left, right = right, left
            require(repo.tree == left, f"Misordered stage {item['name']}")
            result = repo.apply(files["servo/" + item["path"]], reverse=reverse, exact=True)
            require(result == right, f"Round-trip mismatch at {item['name']}")


def execute(args, scratch):
    doc, inputs = payload(args.payload)
    pins, original, profile = tracker(args.tracker, doc)
    files = dict(original)
    steps = pins["patches"]
    size = len(steps)
    start = steps[-1]
    active = set(start["trees"])
    source = args.sources or args.replay
    locations = {k: source / k for k in active}
    locations[HTML] = args.html5ever or source / HTML
    for path in locations.values():
        require(not args.out.is_relative_to(path.resolve(strict=True)), f"Destination inside {path}")
    print(f"Checking {profile} source series through {size} ({start['name']})", flush=True)
    repos = {}
    for key in sorted(active):
        expected = start["trees"][key] if args.replay else None
        repos[key] = Index(scratch, key, locations[key], pins[key], expected)
    if args.sources:
        rebuild(pins, repos, files)
    elif size > ANCHOR:
        verify_tail(pins, repos, files)

    pins[HTML] = doc[HTML]
    repos[HTML] = Index(scratch, HTML, locations[HTML], pins[HTML])
    lock = git(repos["servo"].db, "show", start["trees"]["servo"] + ":Cargo.lock")
    files[RUNNER] = add_html(files[RUNNER], inputs[RUNNER], active, lock)
    mapped = crates(files[RUNNER])
    require(all(mapped.get(k) == v for k, v in crates(inputs[RUNNER]).items()), "Changed registry identity")
    files.setdefault(ACID_CHECK, inputs[ACID_CHECK])
    audit = []
    heads = {start["name"]: start["trees"]}
    for stage in doc["patches"]:
        name = stage["name"]
        trees = dict(steps[-1]["trees"])
        for key, rel in stage["files"].items():
            path = "servo/" + rel
            require(not os.path.lexists(args.tracker / path), f"Private patch already exists at {path}")
            repo = repos[key]
            before = repo.tree
            try:
                files[path] = repo.port(inputs[path])
            except ValueError as exc:
                raise ValueError(f"{name} ({key}): {exc}") from exc
            require(repo.tree != before, f"Empty patch at {name}")
            if size == ANCHOR:
                require(repo.tree == doc["anchors"][profile]["stages"][name], f"Anchor mismatch at {name}")
            audit.append(dict(name=name, repo=key, path=rel, before=before, after=repo.tree,
                              input_sha256=sha(inputs[path]), output_sha256=sha(files[path])))
            trees[key] = repo.tree
        require(not any(s["trees"] == trees for s in steps), f"Repeated source boundary at {name}")
        steps.append(dict(name=name, files=stage["files"], trees=trees))
        heads[name] = trees
        print(name, key, repo.tree, flush=True)
        if name == args.through:
            break
    require(steps[-1]["name"] == args.through, "Missing selected endpoint")
    verify_export(repos, audit, files)
    for root, contents in ((args.tracker, original), (args.payload, inputs)):
        for path, data in contents.items():
            require(read(root, path) == data, f"Changed input {path}")
    files[PINS] = pretty(pins)
    files["prefixes.json"] = pretty(heads)
    files["target.txt"] = (args.through + "\n").encode()
    files["source.json"] = pretty(dict(
        source_only=True, manifest_sha256=MANIFEST, profile=profile,
        verified_prefix_sha256=doc["anchors"][profile]["prefix_sha256"],
        base=start["name"], base_stage_count=size, base_pins_sha256=sha(original[PINS]),
        checked_from="commits" if args.sources else "staged", target=args.through,
        trees=steps[-1]["trees"], patches=audit, pins_sha256=sha(files[PINS])))
    files["SHA256SUMS"] = "".join(f"{sha(d)}  {p}\n" for p, d in sorted(files.items())).encode()
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--payload", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--tracker", type=Path, required=True)
    parser.add_argument("--through", choices=("zerometrics", "nooverflow"), required=True)
    parser.add_argument("--out", type=Path, required=True, help="new standalone source tracker")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--sources", type=Path, help="local per-repository Git clones")
    source.add_argument("--replay", type=Path, help="clean replay staged at current private tip")
    parser.add_argument("--html5ever", type=Path, help="separate local pinned HTML parser Git clone")
    args = parser.parse_args()
    try:
        require(not os.path.lexists(args.out) and args.out.parent.is_dir(), "Use a new destination")
        args.out = args.out.resolve()
        for key in ("payload", "tracker", "sources", "replay", "html5ever"):
            path = getattr(args, key)
            if path is not None:
                path = path.resolve(strict=True)
                require(not args.out.is_relative_to(path), f"Destination inside {path}")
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
