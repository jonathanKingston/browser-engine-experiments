"""Apply a prefix of the pinned Servo experiment to dedicated clean checkouts."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from typing import NamedTuple

from servo_score import DATA, PINS, previous_pins, source_pins
from setup import checkout, git

SOURCES = {name: f"https://github.com/servo/{name}.git" for name in ("servo", "stylo")}


class Crate(NamedTuple):
    repo: str
    package: str
    version: str
    checksum: str
    directory: str = "."

    def source(self):
        return ('source = "registry+https://github.com/rust-lang/crates.io-index"\n'
                f'checksum = "{self.checksum}"\n').encode()

    def header(self):
        return f'\nname = "{self.package}"\nversion = "{self.version}"\n'.encode()


CRATES = {
    "taffy": Crate("https://github.com/DioxusLabs/taffy.git", "taffy", "0.17.0",
                   "53d148f24fdaab91dc43a46c92c0f7e5723ed36d5a6b1f3c7bda93203420a574"),
    "csp": Crate("https://github.com/rust-ammonia/rust-content-security-policy.git",
                 "content-security-policy", "0.9.0",
                 "9dd26eb56761db2c5288e97cfb8593fb411d3a7907ced6b6679512207ea8759c"),
    "keyboard-types": Crate("https://github.com/rust-windowing/keyboard-types.git",
                            "keyboard-types", "0.8.3",
                            "0fbe853b403ae61a04233030ae8a79d94975281ed9770a1f9e246732b534b28d"),
    "html5ever": Crate("https://github.com/servo/html5ever.git", "html5ever", "0.40.1",
                       "456a1a377e608e555d22ddab27ac0114bc7a7b4199078108e34c2aeae6c9b130",
                       "html5ever"),
    "xml5ever": Crate("https://github.com/servo/html5ever.git", "xml5ever", "0.40.0",
                      "73290529dc9bc6c6155bf77fdd70ce0061f98ad387586aa3104cddab29206961",
                      "xml5ever"),
    "usvg": Crate("https://github.com/linebender/resvg.git", "usvg", "0.50.0",
                  "bdb896f04730b97805bbc3191fc57e4bf03face0f14577dd42e783c4d8c98802",
                  "crates/usvg"),
}
STYLO = {
    "selectors": "selectors",
    "servo_arc": "servo_arc",
    "stylo": "style",
    "stylo_atoms": "stylo_atoms",
    "stylo_derive": "style_derive",
    "stylo_dom": "stylo_dom",
    "stylo_malloc_size_of": "malloc_size_of",
    "stylo_static_prefs": "stylo_static_prefs",
    "stylo_traits": "style_traits",
    "to_shmem": "to_shmem",
    "to_shmem_derive": "to_shmem_derive",
}


def verify(repo, revision, tree):
    if git(repo, "rev-parse", "HEAD") != revision:
        raise ValueError(f"Wrong revision in {repo}")
    if git(repo, "write-tree") != tree:
        raise ValueError(f"Wrong staged tree in {repo}")
    if git(repo, "diff", "--name-only") or git(repo, "ls-files", "--others", "--exclude-standard"):
        raise ValueError(f"Unstaged changes in {repo}")


def prepare(out, sources=None, through=None, pins=PINS):
    """Resume only from known Git trees. Never reset a checkout."""
    stages = pins["patches"]
    names = ["base"] + [stage["name"] for stage in stages]
    end = names.index(through) if through else len(stages)
    repos = SOURCES.copy()
    active = source_pins(pins)[names[end]]
    repos.update({key: crate.repo for key, crate in CRATES.items() if key in active})
    trees = {}
    for name, url in repos.items():
        repo = out / name
        if not repo.exists():
            checkout(repo, sources / name if sources else url, pins[name])
        trees[name] = git(repo, "write-tree")

    base = {name: git(out / name, "rev-parse", "HEAD^{tree}") for name in repos}
    # A dependency added later must still be pristine at earlier stages.
    expected = [base, *({**base, **stage["trees"]} for stage in stages)]
    start = expected.index(trees)
    if start > end:
        raise ValueError("Use a new directory for an earlier stage")
    for name in repos:
        verify(out / name, pins[name], trees[name])
    for index, stage in enumerate(stages[start:end], start + 1):
        # apply --index updates only the named repositories. Check this patch's
        # whitespace against its parent and the complete set of tree IDs at
        # every step, without rescanning all the other working directories.
        for name, patch in stage["files"].items():
            git(out / name, "apply", "--index", "--whitespace=error-all", DATA / patch)
            git(out / name, "diff", "--cached", "--check", trees[name])
            trees[name] = git(out / name, "write-tree")
        if trees != expected[index]:
            raise ValueError(f"Wrong staged tree after {stage['name']}")
        print("Verified", stage["name"], flush=True)
    if start != end:
        for name in repos:
            verify(out / name, pins[name], trees[name])
            git(out / name, "diff", "--cached", "--check")
    return names[end]


def local_lock(lock, crates=()):
    # Cargo path dependencies have no source line. Leave every version and
    # all other sources alone, then ask Cargo to enforce the resulting lock.
    rev = PINS["stylo"]
    source = f'source = "git+https://github.com/servo/stylo?rev={rev}#{rev}"\n'.encode()
    if lock.count(source) != len(STYLO):
        raise ValueError("Unexpected locked Stylo crates")
    for key in crates:
        crate = CRATES[key]
        package = crate.header() + crate.source()
        if lock.count(package) != 1:
            raise ValueError(f"Unexpected locked {crate.package} crate")
        lock = lock.replace(package, crate.header())
    return lock.replace(source, b"")


def build(out, name, jobs):
    engine = out / "servo"
    config = out / "stylo.toml"
    lines = ['[patch."https://github.com/servo/stylo"]']
    for crate, directory in STYLO.items():
        path = json.dumps(str(out / "stylo" / directory))
        lines.append(f"{crate} = {{ path = {path} }}")
    active = source_pins()[name]
    crates = [key for key in CRATES if key in active]
    if crates:
        lines.append("[patch.crates-io]")
        for key in crates:
            path = json.dumps(str(out / key / CRATES[key].directory))
            lines.append(f"{CRATES[key].package} = {{ path = {path} }}")
    config.write_text("\n".join(lines) + "\n")
    lock = engine / "Cargo.lock"
    original = lock.read_bytes()
    env = dict(os.environ, CARGO_PROFILE_RELEASE_OPT_LEVEL="1",
               CARGO_PROFILE_RELEASE_CODEGEN_UNITS="64", CARGO_PROFILE_RELEASE_INCREMENTAL="true")
    try:
        lock.write_bytes(local_lock(original, crates))
        subprocess.run(["./mach", "build", "-r", "--media-stack", "dummy", "-j", str(jobs),
                        "--", "--locked", "--config", config], check=True, cwd=engine, env=env)
    finally:
        lock.write_bytes(original)
    target = engine / "target/release"
    shutil.copy2(target / "servoshell", target / name)
    print(target / name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sources", type=Path, help="read pins from local source clones")
    parser.add_argument("--through", choices=["base", *(s["name"] for s in PINS["patches"])])
    parser.add_argument("--previous", action="store_true", help="use the original Servo pin and trees")
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--jobs", type=int, default=12)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    pins = previous_pins() if args.previous else PINS
    stage = prepare(out, args.sources.resolve() if args.sources else None, args.through, pins)
    if args.build:
        build(out, stage, args.jobs)


if __name__ == "__main__":
    main()
