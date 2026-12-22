"""Create a separate, unnumbered Linux source tracker from local private Git objects."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parent
PINS = "servo/pins.json"
MANIFEST = "d274c90acd667ef9d0ab8c552453fe090fc07abba5b757282a1b57f22ba865ff"
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
ENV.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL="",
           GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1", GIT_OPTIONAL_LOCKS="0",
           GIT_TERMINAL_PROMPT="0", LC_ALL="C")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return sha256(data).hexdigest()


def pretty(doc):
    return (json.dumps(doc, indent=2) + "\n").encode()


def digest(files):
    return "".join(f"{sha(data)}  {name}\n" for name, data in sorted(files.items())).encode()


def check_path(name):
    path = Path(name)
    require(not path.is_absolute() and ".." not in path.parts and "\\" not in name and
            path.as_posix() == name and not any(c in name for c in "\r\n\0"), f"Unsafe path {name}")


def read(name, expected):
    check_path(name)
    file = ROOT / name
    require(file.resolve() == file and file.is_file(), f"Missing file {name}")
    body = file.read_bytes()
    require(sha(body) == expected, f"Unexpected SHA-256 of {name}")
    return body


def git(repo, *args, data=None):
    cmd = ["git", "-c", "core.hooksPath=" + os.devnull, "-c", "gc.auto=0", "-C", str(repo), *args]
    result = subprocess.run(cmd, env=ENV, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        raise ValueError(f"git {args[0]} failed. {result.stderr.decode(errors='replace')[:1000]}")
    return result.stdout


def source_tree(tracker, temp, doc, profile):
    commit = doc["private_commit"]
    tree = git(tracker, "rev-parse", "--verify", commit + "^{tree}").decode().strip()
    require(tree == doc["private_tree"], "Missing pinned private tree")
    if not profile.get("projection"):
        return tracker, tree
    # Project the formatted tracker files in a disposable index, leaving the checkout alone.
    git(temp, "init", "--quiet", "--bare", "--template=")
    objects = git(tracker, "rev-parse", "--path-format=absolute", "--git-path", "objects").rstrip(b"\n")
    require(b"\n" not in objects, "Invalid object path")
    (temp / "objects/info/alternates").write_bytes(objects + b"\n")
    git(temp, "read-tree", tree)
    patch = read(profile["projection"], profile["projection_sha256"])
    git(temp, "apply", "--cached", "-", data=patch)
    tree = git(temp, "write-tree").decode().strip()
    require(tree == profile["source_projection_tree"], "Wrong formatting projection")
    return temp, tree


def blobs(repo, tree, paths):
    for path in paths:
        check_path(path)
    queries = "".join(f"{tree}:{path}\n" for path in paths).encode()
    stream = BytesIO(git(repo, "cat-file", "--batch", data=queries))
    out = {}
    for path in paths:
        fields = stream.readline().split()
        require(len(fields) == 3 and fields[1] == b"blob", f"Missing tracker file {path}")
        out[path] = stream.read(int(fields[2]))
        require(stream.read(1) == b"\n", f"Truncated Git object {path}")
    require(not stream.read() and len(out) == len(paths), "Unexpected or duplicate tracker files")
    return out


def assemble(tracker, label, temp):
    doc = json.loads(read("manifest.json", MANIFEST))
    profile = doc["profiles"][label]
    repo, tree = source_tree(tracker, temp, doc, profile)
    files = blobs(repo, tree, [PINS])
    require(sha(files[PINS]) == profile["base_pins_sha256"], "Wrong input pin digest")
    pins = json.loads(files[PINS])
    steps = pins["patches"]
    paths = ["servo/" + path for step in steps for path in step["files"].values()]
    files.update(blobs(repo, tree, paths + profile["support_files"]))
    require(sha(digest(files)) == profile["base_files_sha256"], "Wrong private source files")
    require(steps[-1]["trees"] == profile["base_trees"], "Wrong base trees")
    require("html5ever" not in pins, "Duplicate HTML parser pin")
    pins["html5ever"] = doc["html5ever"]
    for path, expected in doc["tools"].items():
        files[path] = read(path, expected)

    names = {step["name"] for step in steps}
    heads = {steps[-1]["name"]: steps[-1]["trees"]}
    records = []
    for step in doc["stages"]:
        name = step["name"]
        require(name not in names, f"Duplicate stage {name}")
        names.add(name)
        trees = dict(steps[-1]["trees"])
        for key, path in step["files"].items():
            dest = "servo/" + path
            require(dest not in files, f"Duplicate patch {dest}")
            entry = profile["changes"][name][key]
            files[dest] = read(entry["payload"], entry["sha256"])
            require(trees.get(key) == entry["before"], f"Wrong predecessor of {name}")
            trees[key] = entry["after"]
            records.append(dict(name=name, repo=key, path=path, before=entry["before"],
                                after=entry["after"], sha256=entry["sha256"]))
        steps.append(dict(name=name, files=step["files"], trees=trees))
        heads[name] = trees
    files[PINS] = pretty(pins)
    require(sha(files[PINS]) == profile["pins_sha256"], "Unexpected output pins")
    require(sha(digest(files)) == profile["tracker_files_sha256"], "Unexpected tracker contents")
    files["prefixes.json"] = pretty(heads)
    files["target.txt"] = (steps[-1]["name"] + "\n").encode()
    files["source.json"] = pretty(dict(
        source_only=True, manifest_sha256=MANIFEST, profile=label, private_commit=doc["private_commit"],
        tracker_tree=profile["tracker_tree"], reference_commit=doc["linux_reference"],
        order=doc["order"], correction=doc["correction"],
        base_pins_sha256=profile["base_pins_sha256"], pins_sha256=profile["pins_sha256"],
        target=steps[-1]["name"], trees=steps[-1]["trees"], patches=records))
    files["SHA256SUMS"] = digest(files)
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tracker", type=Path, required=True, help="private Git repository")
    parser.add_argument("--profile", choices=("original", "formatted"), required=True)
    parser.add_argument("--out", type=Path, required=True, help="new scratch directory")
    args = parser.parse_args()
    try:
        tracker = args.tracker.resolve(strict=True)
        out = args.out.resolve()
        require(not os.path.lexists(args.out) and out.parent.is_dir(), "Use a new output directory")
        require(not out.is_relative_to(ROOT) and not out.is_relative_to(tracker),
                "Choose an output directory outside both inputs")
        with tempfile.TemporaryDirectory() as temp:
            files = assemble(tracker, args.profile, Path(temp))
        out.mkdir()
        for name, data in files.items():
            check_path(name)
            dest = out / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(data)
        print("Verified tracker", args.profile, sha(files[PINS]))
        print("Created", out)
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        parser.exit(1, f"Source preparation stopped. {exc}\n")


if __name__ == "__main__":
    main()
