"""Count upstream Servo's nightly builds and numbered releases from its Git tags.

A nightly's tag is the day it was built. Upstream tags a nightly even when a platform's
build failed, so a tag shows that a release exists, not that every platform has one.
A numbered release has the date of its commit, which can be days before it is announced.
"""
import argparse
from datetime import date, timedelta
import json
import re
import subprocess
import tempfile

from servo_score import RESULTS

SAVED = RESULTS / "releases.json"
NIGHTLIES = "https://github.com/servo/servo-nightly-builds"
SERVO = "https://github.com/servo/servo"
NIGHTLY = re.compile(r"\d{4}-\d\d-\d\d")
RELEASE = re.compile(r"v\d+\.\d+\.\d+")
WINDOWS = (30, 90, 365)


def nightly_counts(tags, until):
    """Count the days with a nightly in each window that ends on the given day."""
    days = {date.fromisoformat(tag) for tag in tags if NIGHTLY.fullmatch(tag)}
    windows = {str(size): [until - timedelta(back) for back in range(size)] for size in WINDOWS}
    return {"until": until.isoformat(), "first": min(days).isoformat(), "total": len(days),
            "built": {size: sum(day in days for day in span) for size, span in windows.items()},
            "missing": sorted(day.isoformat() for day in windows[str(WINDOWS[-1])] if day not in days)}


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def tags(url):
    return {line.split("refs/tags/")[1].removesuffix("^{}") for line in git("ls-remote", "--tags", url).splitlines()}


def releases():
    names = sorted(tag for tag in tags(SERVO) if RELEASE.fullmatch(tag))
    with tempfile.TemporaryDirectory() as directory:
        git("init", "-q", "--bare", directory)
        # Only the commits are needed, for their dates.
        git("-C", directory, "fetch", "-q", "--depth", "1", "--filter=tree:0", SERVO,
            *(f"refs/tags/{name}:refs/tags/{name}" for name in names))
        lines = git("-C", directory, "log", "--no-walk", "--tags", "--format=%cs %D").splitlines()
    dates = {name: line[:10] for line in lines for name in re.findall(r"tag: ([^,]+)", line)}
    return {name: dates[name] for name in sorted(names, key=lambda name: (dates[name], name))}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--save", metavar="DAY", type=date.fromisoformat,
                        help="read the tags again and count the days up to this one")
    args = parser.parse_args()
    if args.save:
        SAVED.write_text(json.dumps({"nightlies": nightly_counts(tags(NIGHTLIES), args.save),
                                     "releases": releases()}, indent=2) + "\n")
    data = json.loads(SAVED.read_text())
    nightlies = data["nightlies"]
    for size, built in nightlies["built"].items():
        print(f"Nightlies on {built} of the {size} days to {nightlies['until']}")
    print("Without one in the longest window:", ", ".join(nightlies["missing"]) or "none")
    for name, day in data["releases"].items():
        print(day, name)


if __name__ == "__main__":
    main()
