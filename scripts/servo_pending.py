"""Combine the URL changes that pending Servo entries measured or claim."""
import argparse
from collections import Counter
import gzip
import hashlib
import json

from servo_results import load_pair
from servo_score import DATA, reference

PENDING, STAGE = "pending", "stage.json"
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


def metadata(directory):
    name = directory.name
    if not (directory / STAGE).is_file():
        raise ValueError(f"Missing {STAGE} for {name}")
    entry = json.loads((directory / STAGE).read_text())
    measured = (directory / FOCUSED).is_file()
    if measured and "focused_sha256" not in entry:
        # Older reports only pin the reconstructed results internally.
        # Validate those as usual, then pin the whole report when it lands.
        raw = gzip.decompress((directory / FOCUSED).read_bytes())
        entry["focused_sha256"] = hashlib.sha256(raw).hexdigest()
    if not measured and "focused_sha256" in entry:
        raise ValueError(f"Missing comparison for {name}")
    if measured and entry.get("batch", name) != name:
        raise ValueError(f"Unexpected intermediate report for {name}")
    return {**entry, "name": name}


def pending_pair(directory, entry, inventory):
    """Check the recorded chain back to the first member of the measured batch."""
    first = entry
    seen = {entry["name"]}
    # The final stage can omit its own name. Earlier stages identify the batch.
    while True:
        parent = first["after"]
        if parent in seen:
            raise ValueError(f"Circular pending dependency at {parent}")
        seen.add(parent)
        if not (directory.parent / parent / STAGE).is_file():
            break
        previous = metadata(directory.parent / parent)
        if previous.get("batch") != entry["name"]:
            break
        if previous["trees"] != first["before"]:
            raise ValueError(f"Unexpected predecessor trees for {first['name']}")
        first = previous
    return load_pair(first["after"], entry, inventory, directory / FOCUSED)


def reports(inventory):
    """Yield each entry's URL changes with its comparison, which replaces its list. One with neither has nothing to add."""
    for directory in sorted((DATA / PENDING).glob("*/")):
        entry = None
        if (directory / FOCUSED).exists() or (directory / STAGE).exists():
            entry = metadata(directory)
        if entry and "focused_sha256" in entry:
            before, after = pending_pair(directory, entry, inventory)
            old = {test for test, row in before.items() if row[0] == "PASS"}
            new = {test for test, row in after.items() if row[0] == "PASS"}
            yield directory.name, new - old, old - new, (before, after)
        elif (directory / URLS).exists():
            yield directory.name, *read_urls(directory / URLS, inventory), None


def entries(inventory):
    """Yield each entry's URL changes, and whether a comparison measured them."""
    for name, gained, lost, pair in reports(inventory):
        yield name, gained, lost, pair is not None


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
