"""Combine the URL changes that pending Servo entries measured or claim."""
import argparse
from collections import Counter
import gzip
import json

from servo_score import DATA, reference

PENDING = "pending"
FOCUSED, URLS = "focused.json.gz", "urls.txt"


def read_urls(path, inventory):
    """Read one signed WPT URL per line: + for a page that starts to pass and - for one that stops."""
    found = {"+": set(), "-": set()}
    for number, line in enumerate(path.read_text().splitlines(), 1):
        sign, test = line[:1], line[1:].strip().removeprefix("/")
        where = f"{path.parent.name}/{path.name}:{number}"
        if sign not in found:
            raise ValueError(f"{where} must start with + or -")
        if test not in inventory:
            raise ValueError(f"{where} names a URL outside the pinned WPT inventory: {test}")
        if test in found["+"] or test in found["-"]:
            raise ValueError(f"{where} repeats {test}")
        found[sign].add(test)
    return found["+"], found["-"]


def entries(inventory):
    """Yield each entry's changes. A comparison replaces its list; one with neither has nothing to add."""
    for directory in sorted((DATA / PENDING).glob("*/")):
        if (directory / FOCUSED).exists():
            data = json.loads(gzip.decompress((directory / FOCUSED).read_bytes()))
            gained, lost = set(), set()
            for test, row in data["changed"].items():
                before = data["before"][test][0] == "PASS"
                if before != (row[0] == "PASS"):
                    (lost if before else gained).add(test)
            yield directory.name, gained, lost, True
        elif (directory / URLS).exists():
            yield directory.name, *read_urls(directory / URLS, inventory), False


def measured_with():
    """Map each entry to the one that holds its results: the end of a measured batch, or itself."""
    result = {}
    for directory in sorted((DATA / PENDING).glob("*/")):
        batch = json.loads((directory / "stage.json").read_text()).get("batch", directory.name)
        result[directory.name] = batch if (directory.parent / batch / FOCUSED).exists() else directory.name
    return result


def combine(changes):
    """Count each URL once. One that any entry loses is lost, whichever lands first."""
    changes = list(changes)
    lost = set().union(*(entry[2] for entry in changes))
    return set().union(*(entry[1] for entry in changes)) - lost, lost


def render(changes):
    changes = list(changes)
    if not changes:
        return "No pending entry lists its URL changes.\n"
    gained, lost = combine(changes)
    shared = sum(count > 1 for count in Counter(
        test for entry in changes for test in entry[1] | entry[2]).values())
    lines = ["| Pending entry | URLs + | URLs − | Source |", "|---|---:|---:|---|"]
    lines += [f"| {name} | {len(plus):,} | {len(minus):,} | {'measured' if measured else 'claimed'} |"
              for name, plus, minus, measured in changes]
    lines += [f"| **Combined** | {len(gained):,} | {len(lost):,} | {shared:,} URLs in more than one entry |"]
    return "\n".join(lines) + "\n"


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(render(entries(reference()[0])), end="")


if __name__ == "__main__":
    main()
