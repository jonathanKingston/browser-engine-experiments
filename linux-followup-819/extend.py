"""Extend a private 819+ source tracker after nooverflow. Uses only Python 3.10+, Git and existing local objects."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import sys
import tempfile
import types

FROZEN = "f68a127dc931b64c1165e76e571d453ddecd370529dd8e04cd096210eae7b0b3"
MANIFEST = "bd89e6d83eeae069c041ee07836eae4ed5d7be99756a90f52f29519c1cee4b3e"
ROOT = Path(__file__).resolve().parent
PIN = "servo/pins.json"
TOOLS = ("setup", "compare", "parity", "replay_interop", "run", "servo_score", "replay_servo",
         "servo_wpt", "servo_acid3", "check_patch_format")
STATIC = ("servo/previous.json", "servo/results/browsers.json", "blitz/pins.json",
          "blitz/results/parity/browsers.json")


def check(ok, why):
    if not ok:
        raise ValueError(why)


def local(root, relative):
    path = root / relative
    check(path.resolve(strict=True) == path and path.is_relative_to(root) and
          ".." not in path.parts and path.is_file(), f"Unsafe file {relative}")
    return path.read_bytes()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def frozen(root):
    """Use the precise reviewed bytes, even if the file changes while we run."""
    data = local(root, "rebase.py")
    check(sha(data) == FROZEN, "Use the exact linux-replay-819 helper")
    lib = types.ModuleType("frozen_linux_source_replay")
    exec(compile(data, "frozen-linux-replay.py", "exec"), vars(lib))
    return lib


def shape(patch):
    body = re.sub(br"^index [0-9a-f]{40}\.\.[0-9a-f]{40}", b"index", patch, flags=re.M)
    return re.sub(br"^@@ -\d+(,\d+)? \+\d+(,\d+)? @@", br"@@ -N\1 +N\2 @@", body, flags=re.M)


def unpack(m, through):
    data = local(ROOT, "manifest.json")
    check(sha(data) == MANIFEST, "Manifest digest differs from this release")
    manifest = m.load_pins(data)
    stages = manifest["stages"]
    names = [s["name"] for s in stages]
    check(names and len(set(names)) == len(names) and names[-1] == manifest["through"], "Invalid manifest order")
    check(through in names, f"Choose a released endpoint from {', '.join(names)}")
    inputs = {"manifest.json": data}
    for s in stages:
        for k, path in s["files"].items():
            check(path == f"linux-local/{s['name']}-{k}.patch", f"Wrong path for {s['name']}")
            body = local(ROOT, "servo/" + path)
            check(sha(body) == s["sha256"][k], f"Invalid payload patch {path}")
            inputs["servo/" + path] = body
    paths = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*.patch")}
    check(paths == set(inputs) - {"manifest.json"}, "Extra patch in release")
    return manifest, names.index(through) + 1, inputs


def read_tracker(m, root, original, trusted_runner):
    data = local(root, PIN)
    pins = m.load_pins(data)
    for key, expected in dict(original["base"], html5ever=original["html5ever"]).items():
        check(pins.get(key) == expected, f"Different source or WPT pin {key}")
    steps = pins["patches"]
    names = [s["name"] for s in steps]
    check(len(names) >= m.ANCHOR + len(original["patches"]), "Missing private 819 or Linux prerequisites")
    check(len(set(names)) == len(names) and "base" not in names, "Duplicate stage name")
    files = {PIN: data}
    for path in STATIC:
        files[path] = local(root, path)
    for tool in TOOLS:
        path = "scripts/" + tool + ".py"
        if tool in ("servo_acid3", "check_patch_format") and not (root / path).exists():
            continue
        files[path] = local(root, path)
    known = m.crates(trusted_runner)
    mapped = m.crates(files[m.RUNNER])
    check(all(mapped.get(k) == v for k, v in known.items()), "Changed required registry mapping")
    active = {"servo", "stylo"}
    occupied = set()
    for stage in steps:
        name = stage["name"]
        check(isinstance(name, str) and name and stage["files"], "Malformed stage")
        active.update(stage["files"])
        check(active == stage["trees"].keys(), f"Unexpected dependency transition at {name}")
        for key, tree in stage["trees"].items():
            check(re.fullmatch(r"[a-zA-Z0-9_-]+", key) and re.fullmatch("[0-9a-f]{40}", tree)
                  and re.fullmatch("[0-9a-f]{40}", pins[key]), f"Invalid tree or revision for {key}")
        for rel in stage["files"].values():
            path = "servo/" + rel
            check(rel.endswith(".patch") and Path(rel).as_posix() == rel and "\\" not in rel
                  and path.casefold() not in occupied, f"Duplicate or unsafe input path {rel}")
            occupied.add(path.casefold())
            files[path] = local(root, path)
    check(active - {"servo", "stylo"} <= mapped.keys(), "Missing dependency mapping")
    prefix = [dict(name=step["name"], trees=step["trees"],
                   patches={k: sha(files["servo/" + path]) for k, path in step["files"].items()})
              for step in steps[:m.ANCHOR]]
    digest = sha(m.compact(prefix))
    profiles = [k for k, v in original["anchors"].items() if v["prefix_sha256"] == digest]
    check(len(profiles) == 1, "Unrecognized private 819 prefix")
    return pins, files, profiles[0]


def assign(steps, files, original, legacy, release, count, inputs):
    """Locate the 16 frozen stages and any already-applied complete feature stages."""
    fixed = original["patches"]
    names = [s["name"] for s in steps]
    check(fixed[0]["name"] in names, "First apply linux-replay-819 through nooverflow")
    begin = names.index(fixed[0]["name"])
    end = begin + len(fixed)
    check(begin >= 819 and names[begin:end] == [s["name"] for s in fixed], "Missing or reordered Linux layout prefix")
    expected = {}
    selected = release["stages"][:count]
    scope = {s["name"]: s for s in release["stages"]}
    used = {}
    for i, s in enumerate(fixed, begin):
        expected[i] = {k: legacy["servo/" + rel] for k, rel in s["files"].items()}
    # Content matching also handles an earlier complete private change with a different stage label.
    by_shape = {}
    for name, s in scope.items():
        sig = tuple(sorted((k, sha(shape(inputs["servo/" + rel]))) for k, rel in s["files"].items()))
        check(sig not in by_shape, "Repeated feature content")
        by_shape[sig] = name
    allowed = [s["name"] for s in selected]
    after = []
    for i, stage in enumerate(steps):
        label = stage["name"]
        existing = {k: files["servo/" + rel] for k, rel in stage["files"].items()}
        if i in expected:
            check(expected[i].keys() == existing.keys(), f"Changed repositories at {label}")
            continue
        sig = tuple(sorted((k, sha(shape(d))) for k, d in existing.items()))
        name = by_shape.get(sig)
        if label in scope:
            check(name == label, f"Conflicting existing stage {label}")
        if name is None:
            check(i < end, f"Unrecognized step {label} after nooverflow")
            continue
        check(i >= 819 and name in allowed, f"Existing feature {name} exceeds requested prefix")
        check(name not in used, f"Repeated earlier feature {name}")
        used[name] = i
        expected[i] = {k: inputs["servo/" + rel] for k, rel in scope[name]["files"].items()}
        if i >= end:
            after.append(name)
    remaining = [name for name in allowed if name not in used or used[name] >= end]
    check(remaining[:len(after)] == after, "Out-of-order existing feature series")
    check(allowed[-1] not in used or (used[allowed[-1]] == len(steps) - 1 and len(used) == count),
          "Requested endpoint has already been passed")
    return expected, used


def verify_tail(repos, steps, files, expected, roots, used):
    """Prove earlier matches on their actual parents, including rebased source positions."""
    start = 819
    history = []
    # A feature already on the Mac side may subsequently have been reverted.
    # Remove recognized changes in reverse order against the actual tip. Their
    # contexts must still be there, even after additional private stages.
    layout = next(i for i, stage in enumerate(steps) if stage["name"] == "nooverflow")
    if any(i < layout for i in used.values()):
        touched = set()
        for i in sorted(used.values(), reverse=True):
            for k, path in steps[i]["files"].items():
                try:
                    repos[k].apply(files["servo/" + path], reverse=True)
                except ValueError as exc:
                    raise ValueError(f"Earlier change {steps[i]['name']} is no longer present in {k}") from exc
                touched.add(k)
        for k in touched:
            repos[k].reset(steps[-1]["trees"][k])
    for i in range(len(steps) - 1, start - 1, -1):
        s = steps[i]
        previous = steps[i - 1]["trees"]
        check(all(repos[k].tree == tree for k, tree in s["trees"].items()), f"Wrong tree at {s['name']}")
        for k, path in reversed(s["files"].items()):
            repo = repos[k]
            data = files["servo/" + path]
            # Early private review commits retain the frozen pre-rebase hunk positions.
            # Permit those exact input bytes and prove their result again in the forward pass.
            reviewed = i in expected and expected[i][k] == data
            before = repo.apply(data, reverse=True, exact=i in expected and not reviewed)
            check(before == previous.get(k, roots[k]), f"Cannot reverse {s['name']} in {k}")
        check(all(repos[k].tree == tree for k, tree in previous.items()), f"Wrong parent of {s['name']}")
    for i in range(start, len(steps)):
        stage = steps[i]
        for key, path in stage["files"].items():
            data = files["servo/" + path]
            repo = repos[key]
            before = repo.tree
            if i in expected:
                source = expected[i][key]
                candidate = repo.port(source)
                check(data in (source, candidate), f"Different existing patch {stage['name']} in {key}")
                history.append(dict(name=stage["name"], repo=key, before=before, after=repo.tree,
                                    path=path, input_sha256=sha(source), output_sha256=sha(data),
                                    canonical_sha256=sha(candidate)))
            else:
                repo.apply(data)
            check(repo.tree == stage["trees"][key], f"Mismatch at {stage['name']} in {key}")
    return history


def run(args, scratch):
    m = frozen(args.linux_replay)
    original, legacy = m.payload(args.linux_replay)
    release, count, inputs = unpack(m, args.through)
    check(release["parent_manifest_sha256"] == m.MANIFEST and
          release["wpt"] == original["base"]["wpt"], "Different Linux parent")
    pins, files, profile = read_tracker(m, args.tracker, original, legacy[m.RUNNER])
    steps = pins["patches"]
    prior = steps[-1]
    prior_files = files.copy()
    expected, used = assign(steps, files, original, legacy, release, count, inputs)
    parent = steps.index(next(step for step in steps if step["name"] == "screenmedia"))
    if parent == m.ANCHOR:
        for i, stage in enumerate(original["patches"], parent):
            for key in stage["files"]:
                check(steps[i]["trees"][key] == original["anchors"][profile]["stages"][stage["name"]],
                      f"Wrong tree for {stage['name']}")
        check(steps[parent + len(original["patches"]) - 1]["trees"] == release["base"][profile],
              "Unexpected nooverflow source tree")
    source = args.sources or args.replay
    repos = {}
    roots = {}
    for k, tree in prior["trees"].items():
        directory = (source / k).resolve(strict=True)
        check(not args.out.is_relative_to(directory), f"Destination inside source repository {k}")
        repos[k] = m.Index(scratch, k, directory, pins[k], tree if args.replay else None)
        roots[k] = m.oid(repos[k].db, "rev-parse", pins[k] + "^{tree}")
    if args.sources:
        m.rebuild(pins, repos, files)
    history = verify_tail(repos, steps, files, expected, roots, used)
    lock = m.git(repos["servo"].db, "show", prior["trees"]["servo"] + ":Cargo.lock")
    for key, (_, package, version, checksum, *_) in m.crates(files[m.RUNNER]).items():
        if key in repos:
            stanza = (f'\nname = "{package}"\nversion = "{version}"\n'
                      'source = "registry+https://github.com/rust-lang/crates.io-index"\n'
                      f'checksum = "{checksum}"\n').encode()
            check(lock.count(stanza) == 1, f"Different Cargo.lock pin for {key}")
    for dependency in release.get("prerequisites", []):
        if dependency["stage"] not in [s["name"] for s in release["stages"][:count]]:
            continue
        # The omitted Servo filter registration is supplied by the private 612 source.
        # A later change to the same implementation requires a fresh compatibility review.
        key = dependency["repo"]
        spec = prior["trees"][key] + ":" + dependency["path"]
        check(m.oid(repos[key].db, "rev-parse", spec) == dependency["blob"],
              f"Review changed private prerequisite {dependency['path']}")
    heads = {prior["name"]: prior["trees"]}
    audit = []
    changes = []
    occupied = {p.casefold() for p in files}
    applied = release["base"][profile]
    for feature in release["stages"][:count]:
        name = feature["name"]
        checked = dict(applied, **feature["trees"][profile])
        if name in used:
            old = steps[used[name]]
            audit.append(dict(name=name, status="matched", existing_name=old["name"], trees=old["trees"]))
            print("Reused", name, "as", old["name"], flush=True)
            applied = checked
            continue
        trees = dict(steps[-1]["trees"])
        for key, path in feature["files"].items():
            output = "servo/" + path
            check(output.casefold() not in occupied and not os.path.lexists(args.tracker / output), f"Existing patch path {path}")
            occupied.add(output.casefold())
            repo = repos[key]
            before = repo.tree
            data = inputs[output]
            try:
                candidate = repo.port(data)
            except ValueError as exc:
                raise ValueError(f"Conflict at {name} in {key}: {exc}") from exc
            check(before != repo.tree, f"No change at {name}")
            if before == applied[key]:
                check(repo.tree == checked[key], f"Wrong reference tree at {name} in {key}")
            trees[key] = repo.tree
            files[output] = candidate
            changes.append(dict(name=name, repo=key, path=path, before=before, after=repo.tree,
                                input_sha256=sha(data), output_sha256=sha(candidate)))
        check(not any(s["trees"] == trees for s in steps), f"Repeated tree at {name}")
        steps.append(dict(name=name, files=feature["files"], trees=trees))
        audit.append(dict(name=name, status="applied", trees=trees))
        heads[name] = trees
        applied = checked
        print("Applied", name, trees["servo"], flush=True)
    final = steps[-1]
    for key in {entry["repo"] for entry in changes}:
        repos[key].reset(final["trees"][key])
    for reverse in (True, False):
        for rec in reversed(changes) if reverse else changes:
            stage, key = rec["name"], rec["repo"]
            repo = repos[key]
            left, right = (rec["after"], rec["before"]) if reverse else (rec["before"], rec["after"])
            check(repo.tree == left, f"Wrong starting tree at {stage} in {key}")
            check(repo.apply(files["servo/" + rec["path"]], reverse=reverse, exact=True) == right,
                  f"Round trip failed at {stage} in {key}")
        target = prior if reverse else final
        check(all(repos[k].tree == t for k, t in target["trees"].items()), "Incomplete multi-repository replay")
    for path, data in prior_files.items():
        check(local(args.tracker, path) == data, f"Tracker changed at {path}")
    for path, data in inputs.items():
        check(local(ROOT, path) == data, f"Release changed at {path}")
    check(sha(local(args.linux_replay, "rebase.py")) == FROZEN, "Frozen helper changed during replay")
    check(m.payload(args.linux_replay) == (original, legacy), "Frozen Linux inputs changed")
    if changes:
        files[PIN] = m.pretty(pins)
    proof = dict(source_only=True, manifest_sha256=MANIFEST, profile=profile,
                 reference_commit=release["reference_commit"], reference_through=release["reference_through"],
                 base=prior["name"], base_pins_sha256=sha(prior_files[PIN]), base_trees=prior["trees"],
                 requested=args.through, target=final["name"], trees=final["trees"],
                 verified_existing=history, stages=audit, patches=changes, pins_sha256=sha(files[PIN]))
    files.update({"source.json": m.pretty(proof), "prefixes.json": m.pretty(heads),
                  "target.txt": (final["name"] + "\n").encode()})
    files["SHA256SUMS"] = "".join(f"{sha(data)}  {path}\n" for path, data in sorted(files.items())).encode()
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--linux-replay", type=Path, required=True, help="linux-replay-819 directory")
    parser.add_argument("--tracker", type=Path, required=True, help="tracker through nooverflow or an earlier matching feature")
    parser.add_argument("--through", required=True, help="last feature to include")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--sources", type=Path, help="local pinned Git repositories for full reconstruction")
    group.add_argument("--replay", type=Path, help="clean checked-out repositories staged exactly at the tracker tip")
    parser.add_argument("--out", type=Path, required=True, help="new source tracker directory")
    args = parser.parse_args()
    try:
        check(not os.path.lexists(args.out), "Destination already exists")
        args.out = args.out.resolve()
        check(args.out.parent.is_dir(), "Destination parent must exist")
        check(not args.out.is_relative_to(ROOT), "Destination inside release")
        for attr in ("linux_replay", "tracker", "sources", "replay"):
            path = getattr(args, attr)
            if path:
                path = path.resolve(strict=True)
                check(not args.out.is_relative_to(path), f"Destination inside {attr}")
                setattr(args, attr, path)
        with tempfile.TemporaryDirectory() as tmp:
            files = run(args, Path(tmp))
        args.out.mkdir()
        for path, data in files.items():
            dest = args.out / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(data)
        print("Verified source tracker", args.out)
    except (OSError, ValueError, SyntaxError, KeyError, IndexError, TypeError, StopIteration) as exc:
        parser.exit(1, f"Source replay stopped: {exc}\n")


if __name__ == "__main__":
    main()
