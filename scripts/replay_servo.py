"""Apply a prefix of the pinned Servo experiment to dedicated clean checkouts."""
import argparse
from contextlib import contextmanager
import functools
import hashlib
import json
import mmap
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
from typing import NamedTuple
from urllib.request import urlopen

from servo_score import DATA, PINS, REBASES, pins_for_revision, previous_pins, source_pins
from setup import ROOT, checkout, git

SOURCES = {name: f"https://github.com/servo/{name}.git" for name in ("servo", "stylo")}
WEBRTC = ("rtc", "libwebrtc")
MEDIA = ("dummy", "gstreamer")
# Completes the libwebrtc backend, which builds have used by default since.
LIBWEBRTC_STAGE = "rtclibnotices"
HISTORY = "https://github.com/jonathanKingston/browser-engine-experiments.git"


class Crate(NamedTuple):
    repo: str
    package: str
    version: str
    checksum: str
    directory: str = "."
    # Crates that its manifest names by their path in the same repository.
    parts: tuple = ()

    def source(self):
        return ('source = "registry+https://github.com/rust-lang/crates.io-index"\n'
                f'checksum = "{self.checksum}"\n').encode()

    def header(self):
        return f'\nname = "{self.package}"\nversion = "{self.version}"\n'.encode()


CRATES = {
    "ipc-channel": Crate("https://github.com/servo/ipc-channel.git", "ipc-channel", "0.23.2",
                         "65bc10d8e621bb8225c07c04b8e650c4a1b35fff5de8f5ede8facc6c795e5fcc"),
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
    "markup5ever": Crate("https://github.com/servo/html5ever.git", "markup5ever", "0.40.0",
                         "0ab3dc68ac4a0f5719e560136778c1ee716e296030d75dbd4484e37e39e3a842",
                         "markup5ever"),
    "usvg": Crate("https://github.com/linebender/resvg.git", "usvg", "0.50.0",
                  "bdb896f04730b97805bbc3191fc57e4bf03face0f14577dd42e783c4d8c98802",
                  "crates/usvg"),
    "svgtypes": Crate("https://github.com/linebender/resvg.git", "svgtypes", "0.16.2",
                      "9f12b12995e3638c70618c1facb1ce65302f6a6f706b675f07c58a5d7391120e",
                      "crates/svgtypes"),
    "urlpattern": Crate("https://github.com/denoland/rust-urlpattern.git", "urlpattern", "0.6.0",
                        "df16f50ef4cc145211879a3867ba757076b25dfee812040dcb0658bd9ae7904b"),
    "resvg": Crate("https://github.com/linebender/resvg.git", "resvg", "0.50.0",
                   "77bb4b284cf8a5c8ae721594af53387fb755d2196fddb32b2acfb4fa9251fa0c",
                   "crates/resvg"),
    "simplecss": Crate("https://github.com/linebender/simplecss.git", "simplecss", "0.2.2",
                       "7a9c6883ca9c3c7c90e888de77b7a5c849c779d25d74a1269b0218b14e8b136c"),
    "rtc-sctp": Crate("https://github.com/webrtc-rs/rtc.git", "rtc-sctp", "0.21.5",
                      "5819c9bcf16e079d29c449cff1d26819f48986dcc0ca747215a70c3f9a776ac7",
                      "rtc-sctp"),
    "rtc-ice": Crate("https://github.com/webrtc-rs/rtc.git", "rtc-ice", "0.21.5",
                     "377f4a3207a4dfc3da18806b71e0903112142fc2a44c51567bfab2a47719cef7",
                     "rtc-ice"),
    "rtc": Crate("https://github.com/webrtc-rs/rtc.git", "rtc", "0.21.5",
                 "b72ae76f3444669450dc085a058739abeccd53178d215c06a71c7c59b01d50bd"),
    "glifo": Crate("https://github.com/linebender/vello.git", "glifo", "0.5.0",
                   "9ae2e3b09ea1cc45c994a405e4d4154901d4caa867d3e1be3a02be641f62fefa",
                   "glifo"),
    "webrender": Crate("https://github.com/servo/webrender.git", "webrender", "0.70.1",
                       "b90e7e9f5be8b8e81a292dc5617bcb06661f5b110891499ff793ca55e364e0ca",
                       "webrender"),
    "surfman": Crate("https://github.com/servo/surfman.git", "surfman", "0.14.0",
                     "7fe194717def845ecb64e7aeda3e2108c4b3b1584a01aa6e545e702cedca2a00"),
    "http": Crate("https://github.com/hyperium/http.git", "http", "1.5.0",
                  "918d3568bebf352712bc2ef3d46a8bcf1a75b373be6539de198e9105cbbf9ce0"),
    "httparse": Crate("https://github.com/seanmonstar/httparse.git", "httparse", "1.10.1",
                      "6dbf3de79e51f3d586ab4cb9d5c3e2c14aa28ed23d180cf89b4df0454a69cc87"),
    "hyper": Crate("https://github.com/hyperium/hyper.git", "hyper", "1.13.0",
                   "229c6ff5584df4c6becbfe00567128bac768c8cd32ebc8a8366bd81ed072e8f3"),
    "url": Crate("https://github.com/servo/rust-url.git", "url", "2.5.9",
                 "f00cd2407bb42c0ef17be88d4cf020f5cceffd121665bac9b8b9493a369b3b1a", "url"),
    "kurbo": Crate("https://github.com/linebender/kurbo.git", "kurbo", "0.13.1",
                   "4b60dfc32f652b926df6192e55525b16d186c69d47876c3ead4da5cc9f8450e2", "kurbo"),
    "mozjs": Crate("https://github.com/servo/mozjs.git", "mozjs_sys", "153.8.0-0",
                   "c908d60b1ec57e192d370d84f91778e0c7b13b01d59b89e3defa3097d11e37f7",
                   "mozjs-sys",
                   tuple(f"mozjs_{name}" for name in (
                       "collator_glue", "icu_collator", "icu_collator_data", "icu_collections", "icu_normalizer",
                       "icu_normalizer_data", "locale_glue", "normalizer_glue", "properties_glue",
                       "unicode_bidi_ffi", "utf16_iter", "utf8_iter"))),
    "idna": Crate("https://github.com/servo/rust-url.git", "idna", "1.1.0",
                  "3b0875f23caa03898994f6ddc501886a45c7d3d62d04d2d90788d47be1b1e4de", "idna"),
    "tiny-skia": Crate("https://github.com/linebender/tiny-skia.git", "tiny-skia", "0.12.0",
                       "47ffee5eaaf5527f630fb0e356b90ebdec84d5d18d937c5e440350f88c5a91ea"),
    "tiny-skia-path": Crate("https://github.com/linebender/tiny-skia.git", "tiny-skia-path", "0.12.0",
                            "edca365c3faccca67d06593c5980fa6c57687de727a03131735bb85f01fdeeb9", "path"),
    "gif": Crate("https://github.com/image-rs/image-gif.git", "gif", "0.14.2",
                 "ee8cfcc411d9adbbaba82fb72661cc1bcca13e8bba98b364e62b2dba8f960159"),
}


def locked_crate(key, pins=PINS):
    """The crate at the version that these pins lock. A rebase target can move it."""
    return CRATES[key]._replace(**pins.get("crates", {}).get(key, {}))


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


def check_added_lines(repo, before, after):
    """Refuse the whitespace errors and conflict markers that a stage adds, even if a later one
    removes them. `git apply` doesn't look for markers."""
    # Git loads the index, with its 200,000 files, even to compare two trees.
    env = dict(os.environ, GIT_INDEX_FILE=str(repo.resolve() / ".git/no-index"))
    found = subprocess.run(["git", "diff", "--check", before, after], cwd=repo, env=env, text=True,
                           stdout=subprocess.PIPE)
    if found.returncode:
        raise ValueError(f"git diff --check failed in {repo.name}:\n{found.stdout}")


def patch_bytes(pins, file, fetch_history=False):
    """Use current bytes only on a digest match; otherwise read the pinned Git history."""
    expected = pins["patch_sha256"][file]
    path = DATA / file
    if path.exists():
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() == expected:
            return raw
    commit = pins.get("patch_commits", {}).get(file, pins["patch_commit"])
    fetch = ["git", "fetch", "--depth=1", HISTORY, commit]
    try:
        subprocess.check_output(["git", "cat-file", "-e", commit + "^{commit}"],
                                cwd=ROOT, stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        if not fetch_history:
            raise ValueError(f"Missing historical commit {commit}. Run `{' '.join(fetch)}` "
                             "or pass --fetch-history explicitly.") from None
        subprocess.run(fetch, cwd=ROOT, check=True)
    raw = subprocess.check_output(["git", "show", f"{commit}:servo/{file}"], cwd=ROOT)
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected archived patch hash for {file}")
    return raw


def prepare(out, sources=None, through=None, pins=PINS, fetch_history=False, data=None):
    """Resume only from known Git trees. Never reset a checkout."""
    stages = pins["patches"]
    names = ["base"] + [stage["name"] for stage in stages]
    end = names.index(through) if through else len(stages)
    historical = {}
    if "patch_sha256" in pins:
        for stage in stages[:end]:
            for file in stage["files"].values():
                historical[file] = patch_bytes(pins, file, fetch_history)
    repos = SOURCES.copy()
    active = source_pins(pins)[names[end]]
    repos.update({key: crate.repo for key, crate in CRATES.items() if key in active})
    trees = {}
    for name, url in repos.items():
        repo = out / name
        if not repo.exists():
            checkout(repo, sources / name if sources else url, pins[name])
            # Each stage writes the index twice. Its checksum takes longer than the patch.
            git(repo, "config", "index.skipHash", "true")
        trees[name] = git(repo, "write-tree")

    base = {name: git(out / name, "rev-parse", "HEAD^{tree}") for name in repos}
    # A dependency added later must still be pristine at earlier stages.
    expected = [base, *({**base, **stage["trees"]} for stage in stages)]
    start = expected.index(trees)
    if start > end:
        raise ValueError("Use a new directory for an earlier stage")
    for name in repos:
        verify(out / name, pins[name], trees[name])
    if start:
        # A failed check leaves the patch staged. Recheck it before accepting this stage on resume.
        for name in stages[start - 1]["files"]:
            check_added_lines(out / name, expected[start - 1][name], trees[name])
    for index, stage in enumerate(stages[start:end], start + 1):
        # apply --index updates only the named repositories. Check the lines that
        # this patch adds and the complete set of tree IDs at every step, without
        # rescanning all the working directories.
        for name, patch in stage["files"].items():
            if patch in historical:
                subprocess.run(["git", "apply", "--index", "--whitespace=error-all", "-"],
                               cwd=out / name, input=historical[patch], check=True)
            else:
                git(out / name, "apply", "--index", "--whitespace=error-all", (data or DATA) / patch)
            before, trees[name] = trees[name], git(out / name, "write-tree")
            check_added_lines(out / name, before, trees[name])
        if trees != expected[index]:
            raise ValueError(f"Wrong staged tree after {stage['name']}")
        print("Verified", stage["name"], flush=True)
    if start != end:
        for name in repos:
            verify(out / name, pins[name], trees[name])
            git(out / name, "diff", "--cached", "--check")
    return names[end]


def local_lock(lock, crates=(), pins=PINS):
    # Cargo path dependencies have no source line. Leave every version and
    # all other sources alone, then ask Cargo to enforce the resulting lock.
    rev = pins["stylo"]
    source = f'source = "git+https://github.com/servo/stylo?rev={rev}#{rev}"\n'.encode()
    if lock.count(source) != len(STYLO):
        raise ValueError("Unexpected locked Stylo crates")
    for key in crates:
        crate = locked_crate(key, pins)
        package = crate.header() + crate.source()
        if lock.count(package) != 1:
            raise ValueError(f"Unexpected locked {crate.package} crate")
        lock = lock.replace(package, crate.header())
        for part in crate.parts:
            lock, count = re.subn(rf'(\nname = "{part}"\nversion = .*\n)source = .*\nchecksum = .*\n'.encode(), rb"\1", lock)
            if count != 1:
                raise ValueError(f"Unexpected locked {part} crate")
    return lock.replace(source, b"")


def newest_clang():
    """Return the suffix of the newest clang that can compile SpiderMonkey, or an empty one."""
    versions = (f"-{number}" for number in range(40, 18, -1))
    return next((v for v in versions if shutil.which(f"clang{v}") and shutil.which(f"clang++{v}")), "")


def engine_compilers():
    """Name clang for a build of SpiderMonkey, unless the caller chose a compiler.

    GCC, the default on Linux, leaves out an instruction that much of SpiderMonkey's speed depends on.
    See servo/notes/javascript-speed.md.
    """
    suffix = newest_clang()
    if platform.system() != "Linux" or not suffix or "CC" in os.environ or "CXX" in os.environ:
        return {}
    return {"CC": f"clang{suffix}", "CXX": f"clang++{suffix}"}


def sanitizer_compilers(out, triple):
    """Write compilers that leave build scripts alone, and return the variables that name them.

    mach passes the sanitizer to C code by target. Build scripts have the same one, but Cargo links
    them without the sanitizer's runtime. Their files are outside the target's own directory.
    A sanitizer build also compiles SpiderMonkey, which needs clang 19. Many systems default to an older one.
    """
    suffix = newest_clang()
    # bindgen can use a different compiler/library from the native sanitizer build. By default,
    # its headers and libclang come from the same compiler.
    binding_compiler = os.environ.get("CLANG_PATH", shutil.which(f"clang{suffix}"))
    resources = subprocess.check_output([binding_compiler, "-print-resource-dir"], text=True).strip()
    found = {"CLANG_PATH": binding_compiler,
             "LIBCLANG_PATH": os.environ.get("LIBCLANG_PATH", str(Path(resources).parents[1]))}
    for variable, compiler in (("CC", f"clang{suffix}"), ("CXX", f"clang++{suffix}")):
        path = out / f"sanitizer-{compiler}"
        path.write_text(f"""#!/bin/bash
[[ $OUT_DIR == */{triple}/* ]] && exec {compiler} "$@"
for arg do shift; [[ $arg == -fsanitize=* ]] || set -- "$@" "$arg"; done
exec {compiler} "$@"
""")
        path.chmod(0o755)
        found[f"{variable}_{triple.replace('-', '_')}"] = str(path)
    return found


@contextmanager
def local_sources(out, crates, pins=PINS):
    """Write a Cargo config for the patched sources, and leave their lock entries out for a while."""
    config = out / "stylo.toml"
    lines = ['[patch."https://github.com/servo/stylo"]']
    for crate, directory in STYLO.items():
        path = json.dumps(str(out / "stylo" / directory))
        lines.append(f"{crate} = {{ path = {path} }}")
    if crates:
        lines.append("[patch.crates-io]")
        for key in crates:
            path = json.dumps(str(out / key / CRATES[key].directory))
            lines.append(f"{CRATES[key].package} = {{ path = {path} }}")
    config.write_text("\n".join(lines) + "\n")
    lock = out / "servo/Cargo.lock"
    original = lock.read_bytes()
    try:
        lock.write_bytes(local_lock(original, crates, pins))
        yield config
    finally:
        lock.write_bytes(original)


@contextmanager
def local_gstreamer(engine, root):
    """Point mach at a copy of the GStreamer framework for a while.

    On macOS it only looks where the installer puts it, which takes an administrator."""
    if not root:
        yield
        return
    path = engine / "python/servo/platform/macos.py"
    original = path.read_text()
    text, count = re.subn(r'^GSTREAMER_ROOT = ".*"$', lambda _: f"GSTREAMER_ROOT = {json.dumps(str(root))}",
                          original, flags=re.MULTILINE)
    if count != 1:
        raise ValueError(f"Unexpected GStreamer path in {path}")
    try:
        path.write_text(text)
        yield
    finally:
        path.write_text(original)


def default_webrtc(stage, pins=PINS, sanitizer=None):
    names = ["base", *(item["name"] for item in pins["patches"])]
    # Sanitizers can't check a prebuilt library.
    if sanitizer or stage not in names or LIBWEBRTC_STAGE not in names[:names.index(stage) + 1]:
        return "rtc"
    return "libwebrtc"


def engine_variables(out, crates):
    """Use the published SpiderMonkey library if it is for these patches and this system. Otherwise compile it."""
    if "mozjs" not in crates:
        return {}
    record = DATA / "mozjs-library.json"
    library = json.loads(record.read_text()) if record.exists() else {}
    if (library.get("tree") != git(out / "mozjs", "write-tree")
            or library["system"] != f"{platform.machine()}-{platform.system()}"):
        return {"MOZJS_FROM_SOURCE": "1", **engine_compilers()}
    archive = out / "mozjs-library" / f"{library['sha256']}.tar.gz"
    if not archive.exists():
        archive.parent.mkdir(exist_ok=True)
        with urlopen(library["url"]) as response:
            raw = response.read()
        if hashlib.sha256(raw).hexdigest() != library["sha256"]:
            raise ValueError(f"Unexpected hash for {library['url']}")
        partial = archive.with_suffix(".partial")
        partial.write_bytes(raw)
        partial.rename(archive)
    return {"MOZJS_ARCHIVE": str(archive)}


def binary_name(stage, webrtc=None, pins=PINS, optimized=False, sanitizer=None, media_stack="dummy"):
    """Name a build after its stage, and after its WebRTC and media backends if they are not the defaults."""
    backend = "" if webrtc in (None, default_webrtc(stage, pins, sanitizer)) else f"-{webrtc}"
    media = "" if media_stack == "dummy" else f"-{media_stack}"
    return stage + backend + media + ("-optimized" if optimized else f"-{sanitizer}" if sanitizer else "")


def built_webrtc(binary):
    """Read the backend from a build. Only libwebrtc has the names of its field trials."""
    with binary.open("rb") as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as data:
        return "libwebrtc" if data.find(b"WebRTC-Bwe-") >= 0 else "rtc"


def built_media(binary):
    """Read the media backend from a build. Only GStreamer builds name its library."""
    with binary.open("rb") as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as data:
        return "gstreamer" if data.find(b"libgstreamer-1.0") >= 0 else "dummy"


@functools.cache
def process_flags(binary, multiprocess=False):
    """Choose the process mode by name, because its default changes within the series.

    Builds from before the change have no --single-process, and panic on an option they don't know."""
    if multiprocess:
        return ["--multiprocess"]
    usage = subprocess.run([binary, "--help"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout
    return ["--single-process"] if b"--single-process" in usage else []


def webrtc_features(webrtc):
    # Servo uses rtc unless this feature is on.
    return ["--features", webrtc] if webrtc != "rtc" else []


def lint(out, sources, jobs, pins=PINS, media_stack="dummy", webrtc="rtc"):
    """Check the current trees with crown, Servo's rooting lint."""
    engine = out / "servo"
    # The series patches crown, so use the version from these trees.
    crown = out / "crown"
    subprocess.run(["cargo", "install", "--path", "support/crown", "--locked", "--force",
                    "--root", crown, "--target-dir", crown / "target"], check=True, cwd=engine)
    env = dict(os.environ, CARGO_BUILD_JOBS=str(jobs), CARGO_INCREMENTAL="0",
               PATH=f"{crown / 'bin'}{os.pathsep}{os.environ['PATH']}", **engine_variables(out, sources))
    with local_sources(out, [key for key in CRATES if key in sources], pins) as config:
        subprocess.run(["./mach", "check", "--use-crown", "--media-stack", media_stack,
                        *webrtc_features(webrtc), "--", "--locked", "--config", config], check=True, cwd=engine, env=env)


def build(out, name, jobs, pins=PINS, media_stack="dummy", optimized=False, sanitizer=None, webrtc=None,
          gstreamer=None, rustflags=(), target=None):
    """Build a prepared stage. rustflags change every crate, so give them a target directory of their own."""
    engine = out / "servo"
    webrtc = webrtc or default_webrtc(name, pins, sanitizer)
    active = source_pins(pins)[name]
    crates = [key for key in CRATES if key in active]
    # A quick build is enough to run tests. Timings need Servo's own release settings.
    quick = {} if optimized else {"CARGO_PROFILE_RELEASE_OPT_LEVEL": "1", "CARGO_PROFILE_RELEASE_CODEGEN_UNITS": "64",
                                  "CARGO_PROFILE_RELEASE_INCREMENTAL": "true"}
    if sanitizer:
        # Reports name inlined functions and lines only with line tables. An incremental cache
        # would add to a build that already needs 11 GB.
        quick.update(CARGO_PROFILE_RELEASE_DEBUG="line-tables-only", CARGO_PROFILE_RELEASE_INCREMENTAL="false")
        triple = subprocess.check_output(["rustc", "--print", "host-tuple"], cwd=engine, text=True).strip()
        quick.update(sanitizer_compilers(out, triple))
    # A sanitizer also has to see the code of SpiderMonkey, so mach compiles it.
    env = dict(os.environ, **quick, **({} if sanitizer else engine_variables(out, crates)))
    if rustflags:
        env["RUSTFLAGS"] = " ".join([os.environ.get("RUSTFLAGS", ""), *rustflags]).strip()
    if target:
        env["CARGO_TARGET_DIR"] = str(target)
    with local_sources(out, crates, pins) as config, local_gstreamer(engine, gstreamer):
        subprocess.run(["./mach", "build", "-r", *([f"--with-{sanitizer}"] if sanitizer else []),
                        "--media-stack", media_stack, *webrtc_features(webrtc), "-j", str(jobs),
                        "--", "--locked", "--config", config], check=True, cwd=engine, env=env)
    target = (target or engine / "target") / "release"
    built = target
    if sanitizer:
        # mach names the target for a sanitizer build, so Cargo gives it a directory of its own.
        built = engine / "target" / triple / "release"
    binary = target / binary_name(name, webrtc, pins, optimized, sanitizer, media_stack)
    shutil.copy2(built / "servoshell", binary)
    print(binary)
    return binary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sources", type=Path, help="read pins from local source clones")
    parser.add_argument("--through", help="stop at a stage from the selected source pin")
    revision = parser.add_mutually_exclusive_group()
    revision.add_argument("--previous", action="store_true", help="use the original Servo pin and trees")
    revision.add_argument("--pin", choices=[PINS["servo"], *(r["from"] for r in REBASES)],
                          help="replay current or archived Servo pins and patch bytes")
    revision.add_argument("--series", type=Path,
                          help="replay a refreshed series written by servo_drift.py")
    parser.add_argument("--fetch-history", action="store_true",
                        help="explicitly fetch a missing experiments commit for historical patch bytes")
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--lint", action="store_true",
                        help="check the stage with crown, Servo's rooting lint")
    parser.add_argument("--optimized", action="store_true",
                        help="build with Servo's release settings, for timings, and save STAGE-optimized")
    parser.add_argument("--sanitizer", choices=["asan", "tsan"],
                        help="build with AddressSanitizer or ThreadSanitizer, and save STAGE-asan or STAGE-tsan")
    parser.add_argument("--jobs", type=int, default=12)
    parser.add_argument("--media-stack", choices=MEDIA, default="dummy",
                        help="media backend to build. Full runs use gstreamer, which is saved as STAGE-gstreamer")
    parser.add_argument("--gstreamer", type=Path, metavar="DIR",
                        help="GStreamer.framework/Versions/1.0 to build with on macOS, if it is not installed")
    parser.add_argument("--webrtc", choices=WEBRTC,
                        help=f"WebRTC backend to build, by default libwebrtc from {LIBWEBRTC_STAGE} on and rtc "
                             "before it. The other one is saved as STAGE-rtc or STAGE-libwebrtc")
    args = parser.parse_args()
    if args.sanitizer and args.optimized:
        parser.error("--sanitizer has its own build settings")
    if args.gstreamer and args.media_stack != "gstreamer":
        parser.error("--gstreamer needs --media-stack gstreamer")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    data = args.series and args.series.resolve()
    if data:
        pins = json.loads((data / "pins.json").read_text())
    else:
        pins = previous_pins() if args.previous else pins_for_revision(args.pin or PINS["servo"])
    if args.through and args.through not in ["base", *(s["name"] for s in pins["patches"])]:
        parser.error(f"No stage {args.through} on the selected Servo pin")
    stage = prepare(out, args.sources.resolve() if args.sources else None, args.through,
                    pins, args.fetch_history, data)
    if args.lint:
        lint(out, source_pins(pins)[stage], args.jobs, pins, args.media_stack, args.webrtc or "rtc")
    if args.build:
        build(out, stage, args.jobs, pins, args.media_stack, optimized=args.optimized, sanitizer=args.sanitizer,
              webrtc=args.webrtc, gstreamer=args.gstreamer and args.gstreamer.resolve())


if __name__ == "__main__":
    main()
