"""Prepare a private replay of the integration series without changing canonical pins."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

from servo_score import DATA, PINS, reference
from setup import ROOT

INTEGRATION = DATA / "integration"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def combined_pins(series):
    stages = PINS["patches"].copy()
    if stages[-1]["name"] != series["stage"]:
        raise ValueError("Integration base changed")
    names = {stage["name"] for stage in stages}
    end = series["patches"][-1]["name"]
    for item in series["patches"]:
        name = item["name"]
        repo = item["repo"]
        patch = ROOT / item["patch"]
        trees = stages[-1]["trees"].copy()
        if digest(patch) != item["sha256"] or name in names or trees.get(repo) == item["tree"]:
            raise ValueError(f"Unexpected integration input at {name}")
        names.add(name)
        trees[repo] = item["tree"]
        stages.append({"name": name, "trees": trees, "batch": end,
                       "files": {repo: str(patch.relative_to(DATA))}})
    return {**PINS, "html5ever": series["html5ever"], "patches": stages}


def controls(series):
    inventory, _ = reference()
    urls = []
    for path in sorted((INTEGRATION / "urls").glob("*.txt")):
        urls.extend(path.read_text().splitlines())
    if len(set(urls)) != len(urls) or any(not u.startswith("/") or u[1:] not in inventory for u in urls):
        raise ValueError("Unknown or repeated integration URL")
    raw = "".join(url + "\n" for url in sorted(urls)).encode()
    if not urls or hashlib.sha256(raw).hexdigest() != series["urls_sha256"]:
        raise ValueError("Unexpected integration selection")
    return raw


def prepare(directory):
    series = json.loads((INTEGRATION / "series.json").read_text())
    pins = combined_pins(series)
    urls = controls(series)
    directory.mkdir(parents=True, exist_ok=False)
    # The runner resolves all inputs relative to its scripts directory.
    # Copy the small runner and its data so the replay stays fixed across branch updates.
    for name in ("scripts", "servo", "blitz"):
        shutil.copytree(ROOT / name, directory / name, ignore=shutil.ignore_patterns("__pycache__"))
    (directory / "servo/pins.json").write_text(json.dumps(pins, indent=2) + "\n")
    (directory / "urls.txt").write_bytes(urls)
    print(series["stage"], "->", pins["patches"][-1]["name"], len(urls.splitlines()), "URLs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    prepare(parser.parse_args().out.resolve())
