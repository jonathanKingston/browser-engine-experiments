"""Fetch only the pinned engine and WPT paths needed for the experiments."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "blitz"
PINS = json.loads((DATA / "pins.json").read_text())
CACHE = ROOT / ".cache"
BLITZ = "https://github.com/DioxusLabs/blitz.git"
WPT = "https://github.com/web-platform-tests/wpt.git"
TABLES = ["css/CSS2/tables", "css/css-tables"]
# Match Blitz's .github/workflows/wpt.yml. Its runner's "full" selects more.
WPT_PATHS = ["css", "svg"]
# The saved CSS and SVG run ends at borders. Later stages have table samples only.
WPT_STAGES = ["upstream", "columns", "borders"]
RESOURCES = ["fonts", "images", "resources", "common"]
CONTROL_DIR = "forced-colors-mode"


def affected():
    with (DATA / "results/changes.csv").open() as stream:
        paths = {row["test"] for row in csv.DictReader(stream)}
    paths.update((DATA / "controls.txt").read_text().splitlines())
    return sorted(paths)


def git(cwd, *args):
    return subprocess.check_output(["git", *args], cwd=cwd, text=True).strip()


def copy_crate(engine, name, version, dest):
    """Copy the locked registry source for a local Cargo path override."""
    host = subprocess.check_output(["rustc", "--print", "host-tuple"], cwd=engine, text=True)
    meta = subprocess.check_output(["cargo", "metadata", "--locked", "--format-version", "1",
                                    "--filter-platform", host.strip()], cwd=engine)
    [package] = [p for p in json.loads(meta)["packages"]
                 if p["name"] == name and p["version"] == version]
    shutil.copytree(Path(package["manifest_path"]).parent, dest)


def copy_stylo(engine, out):
    repo = out / "stylo"
    copy_crate(engine, "stylo", "0.26.0", repo / "style")
    git(repo, "init", "-q")
    return repo


def checkout(dest, url, revision, sparse=False):
    dest.mkdir()
    git(dest, "init", "-q")
    git(dest, "remote", "add", "origin", str(url))
    options = []
    if sparse:
        git(dest, "sparse-checkout", "set", "css", CONTROL_DIR, *RESOURCES)
        git(dest, "config", "remote.origin.promisor", "true")
        git(dest, "config", "remote.origin.partialclonefilter", "blob:none")
        options.append("--filter=blob:none")
    git(dest, "fetch", "--depth=1", *options, "origin", revision)
    git(dest, "checkout", "-q", "--detach", "FETCH_HEAD")
    return git(dest, "rev-parse", "HEAD")


def cached(name, url, revision):
    target = CACHE / f"{name}-{revision}"
    if not target.exists():
        CACHE.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
            src = Path(tmp) / name
            checkout(src, url, revision, sparse=name == "wpt")
            src.rename(target)
    elif name == "wpt" and not (target / CONTROL_DIR).is_dir():
        # Older sparse caches predate the forced-colors control. Only expand
        # the managed checkout, leaving any user-provided WPT tree alone.
        if git(target, "config", "--bool", "--default", "false", "core.sparseCheckout") == "true":
            git(target, "sparse-checkout", "add", CONTROL_DIR)
    return target


def check_wpt(wpt, revision, full=False, tree=None):
    if git(wpt, "rev-parse", "HEAD") != revision:
        raise SystemExit(f"Expected a clean WPT checkout at {revision}")
    if tree is None:
        if git(wpt, "status", "--porcelain"):
            raise SystemExit(f"Expected a clean WPT checkout at {revision}")
    elif (git(wpt, "write-tree") != tree or git(wpt, "diff", "--name-only") or
          git(wpt, "ls-files", "--others", "--exclude-standard")):
        raise SystemExit(f"Expected WPT staged tree {tree} with no other changes")
    if full and git(wpt, "config", "--bool", "--default", "false", "core.sparseCheckout") == "true":
        raise SystemExit("The wpt suite needs a full checkout for cross-directory resources")
    for directory in TABLES + RESOURCES + (WPT_PATHS if full else []):
        if not (wpt / directory).is_dir():
            raise SystemExit(f"Missing WPT directory {directory}")
    return wpt


if __name__ == "__main__":
    engine = cached("blitz", BLITZ, PINS["blitz"])
    if git(engine, "rev-parse", "HEAD") != PINS["blitz"] or git(engine, "status", "--porcelain"):
        raise SystemExit(f"Unexpected checkout at {engine}")
    print(engine)
    print(check_wpt(cached("wpt", WPT, PINS["wpt"]), PINS["wpt"]))
