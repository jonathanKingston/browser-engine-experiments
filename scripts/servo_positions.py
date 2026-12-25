#!/usr/bin/env python3
"""Sort the WPT pages that Firefox and Safari fail by what each vendor has said about the feature.

Mozilla and WebKit publish positions on proposed features. This joins them to WPT pages, so the
pages of features that a vendor opposes give a ceiling for its browser.
servo/notes/standards-positions.md has the rules and what they miss.

The positions come from a saved copy. Refresh it now and then, and when the WPT pin moves, from a
full checkout of WPT at the pin and an unpacked web-features package:

    npm pack web-features@VERSION
    python3 scripts/servo_positions.py --save .runs/wpt PACKAGE_DIRECTORY
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
from urllib.request import urlopen

import servo_baseline
from servo_score import DATA, PINS, RESULTS, reference, settled

SAVED = RESULTS / "standards-positions.json"
# Links made by hand. They replace the ones that addresses give for the same request.
LINKS = DATA / "position-links.json"
# Each vendor's browser, repository and published summary.
VENDORS = {
    "mozilla": ("firefox", "mozilla/standards-positions", "gh-pages", "merged-data.json"),
    "webkit": ("safari", "WebKit/standards-positions", "main", "summary.json"),
}
STANCES = {"positive": "supports", "support": "supports", "negative": "opposes", "oppose": "opposes",
           "neutral": "undecided", "defer": "undecided", "blocked": "undecided"}
# When several requests cover a page, the first of these wins.
ORDER = ("opposes", "undecided", "supports")
# The groups of failing pages, from the most to the least likely to pass one day.
GROUPS = ("shipped", "supports", "unstated", "undecided", "opposes")


def address(url, fragment=True):
    """Reduce a specification's address, so that its editor's draft and its levels compare as equal."""
    url, _, part = (url or "").split(" ")[0].partition("#")
    url = re.sub(r"^https?://(www\.)?", "", url.lower()).rstrip("/")
    url = re.sub(r"^w3\.org/tr/css-", "drafts.csswg.org/css-", re.sub(r"/(index|overview)\.html$", "", url))
    url = re.sub(r"^(drafts\.csswg\.org/[a-z0-9-]+?)-\d+$", r"\1", url)
    return url + ("#" + part if part and fragment else "")


def listed(value):
    return [value] if isinstance(value, str) else value or []


def requests(vendor, data):
    """Give both vendors' summaries one shape."""
    if vendor == "mozilla":
        rows = [(int(number), row, row["webkit"], row["web-feature"], row["caniuse"]) for number, row in data.items()]
    else:
        rows = [(int(row["id"].rsplit("/", 1)[1]), row, row["mozilla"], None, None) for row in data]
    return {number: {"title": row["title"] or "", "position": row["position"], "url": row["url"], "feature": feature,
                     "caniuse": caniuse, "peer": int(found[1]) if (found := re.search(
                         r"/standards-positions/issues/(\d+)", peer or "")) else None}
            for number, row, peer, feature, caniuse in rows}


def join(found, features, directories, manual):
    """Link each request to web features and WPT directories, then pass the links between the two vendors."""
    caniuse, specs = defaultdict(set), defaultdict(set)
    for name, feature in features.items():
        if feature["kind"] == "feature":
            for key in listed(feature.get("caniuse")):
                caniuse[key].add("f:" + name)
            for url in listed(feature.get("spec")):
                specs[address(url)].add("f:" + name)
    fixed = {(vendor, number): entry["links"] for entry in manual for vendor in VENDORS for number in entry[vendor]}
    links = {}
    for vendor, rows in found.items():
        for number, row in rows.items():
            url = address(row["url"])
            links[vendor, number] = set(fixed.get((vendor, number), ())) if (vendor, number) in fixed else {
                *({"f:" + row["feature"]} if row["feature"] in features else ()),
                *caniuse[(row["caniuse"] or "").rstrip("/").rsplit("/", 1)[-1]],
                *(specs[url] | (directories.get(url, set()) if "#" not in url else set()) if url else ())}
    own = {key: set(value) for key, value in links.items()}
    for vendor, other in (("mozilla", "webkit"), ("webkit", "mozilla")):
        for number, row in found[vendor].items():
            if (other, row["peer"]) in own:
                for one, two in (((vendor, number), (other, row["peer"])), ((other, row["peer"]), (vendor, number))):
                    if one not in fixed:
                        links[one] |= own[two]
    # An unanswered request only counts where it was linked by hand, to set it apart from a wider position.
    return {(vendor, number): value if found[vendor][number]["position"] or (vendor, number) in fixed else set()
            for (vendor, number), value in links.items()}


def save(wpt, package):
    revision = subprocess.run(["git", "-C", str(wpt), "rev-parse", "HEAD"],
                              capture_output=True, check=True, text=True).stdout.strip()
    if revision != PINS["wpt"]:
        raise ValueError(f"WPT is at {revision}, not the pin")
    directories = defaultdict(set)
    for path in wpt.rglob("META.yml"):
        if spec := re.search(r"^spec:\s*(\S+)", path.read_text(), re.M):
            directories[address(spec[1], False)].add(path.parent.relative_to(wpt).as_posix() + "/")
    found, sources = {}, {}
    for vendor, (_, repository, branch, file) in VENDORS.items():
        sources[vendor] = subprocess.run(["git", "ls-remote", f"https://github.com/{repository}", f"refs/heads/{branch}"],
                                         capture_output=True, check=True, text=True).stdout.split()[0]
        with urlopen(f"https://raw.githubusercontent.com/{repository}/{sources[vendor]}/{file}", timeout=60) as response:
            found[vendor] = requests(vendor, json.load(response))
    features = json.loads((package / "data.json").read_text())["features"]
    links = join(found, features, directories, json.loads(LINKS.read_text()))
    data = {"checked": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "wpt": revision, "sources": sources,
            **{vendor: [{"issue": number, "title": row["title"], "position": row["position"], "peer": row["peer"],
                         "links": sorted(links[vendor, number])} for number, row in sorted(rows.items())]
               for vendor, rows in found.items()}}
    # One request to a line, so that a refresh can be reviewed.
    text = json.dumps(data, ensure_ascii=False, indent=1)
    text = re.sub(r"\n   ?\s*", " ", text).replace("[ {", "[\n  {").replace("}, {", "},\n  {")
    SAVED.write_text(text + "\n")


def load():
    data = json.loads(SAVED.read_text())
    if data["wpt"] != PINS["wpt"]:
        raise ValueError("The saved positions are for another WPT revision")
    return data


def linked(rows, features, inventory):
    """Pair each page with the requests that cover it.

    Of the requests that name a directory or a file, only those with the longest path count.
    That lets a position on one element differ from the position on its family.
    """
    paths, named = defaultdict(list), defaultdict(list)
    for row in rows:
        for link in row["links"]:
            if link.startswith("f:"):
                for test in features.get(link[2:], {"tests": ()})["tests"]:
                    named[test].append(row)
            else:
                paths[link].append(row)
    result = {}
    lengths = sorted({len(path) for path in paths}, reverse=True)
    for test in inventory:
        closest = next((paths[test[:length]] for length in lengths if test[:length] in paths), [])
        if found := closest + [row for row in named.get(test, ()) if row not in closest]:
            result[test] = found
    return result


def stance(rows):
    held = {STANCES[row["position"]] for row in rows if row["position"]}
    return next((name for name in ORDER if name in held), None)


def sort_pages(rows, features, inventory, passed, browser):
    """Put each page that a browser fails in one group. A position counts before support in web-features."""
    shipped = {test for row in features.values() if browser in row["supported"] for test in row["tests"]}
    positions = {test: stance(found) for test, found in linked(rows, features, inventory).items()}
    groups = {name: set() for name in GROUPS}
    for test in inventory - passed:
        groups[positions.get(test) or ("shipped" if test in shipped else "unstated")].add(test)
    return groups, {name: {test for test, held in positions.items() if held == name} for name in ORDER}


def proposals(data, manual):
    """Gather the requests of both vendors about one proposal, which name each other or share a hand-made entry."""
    parent = {}

    def root(key):
        while parent.setdefault(key, key) != key:
            key = parent[key]
        return key

    known = {(vendor, row["issue"]): row for vendor in VENDORS for row in data[vendor]}
    names = {}
    for entry in manual:
        keys = [key for vendor in VENDORS for number in entry[vendor] if (key := (vendor, number)) in known]
        # An entry without links gathers requests that only have that in common.
        if entry["links"]:
            for key in keys:
                parent[root(key)] = root(keys[0])
                names[key] = entry["name"]
    for vendor, other in (("mozilla", "webkit"), ("webkit", "mozilla")):
        for row in data[vendor]:
            one, two = (vendor, row["issue"]), (other, row["peer"])
            if two in known and not (one in names and two in names):
                parent[root(one)] = root(two)
    groups = defaultdict(list)
    for key in known:
        groups[root(key)].append(key)
    # The request with the links describes the pages better than a small change that points to it.
    def title(keys):
        return next((names[key] for key in keys if key in names), None) or known[
            next((key for key in keys if known[key]["links"] and known[key]["position"]), keys[0])]["title"]

    return [(re.sub(r"[`*]", "", title(keys)).strip(),
             {vendor: [known[key] for key in keys if key[0] == vendor] for vendor in VENDORS})
            for keys in groups.values()]


def summary(data, features, inventory, passed, everything=()):
    """Count each browser's groups and list the proposals with a position and a page.

    Passed holds the pages of every browser to show. Everything adds the tentative pages, which only
    get a count of the opposed ones.
    """
    manual = json.loads(LINKS.read_text())
    result = {"checked": data["checked"], "urls": len(inventory), "browsers": {}, "proposals": []}
    covered = {}
    for vendor, (browser, repository, *_) in VENDORS.items():
        rows = data[vendor]
        groups, held = sort_pages(rows, features, inventory, passed[browser], browser)
        hidden = set(everything) - inventory
        result["browsers"][browser] = {
            "passed": len(passed[browser]), **{name: len(tests) for name, tests in groups.items()},
            # Test262 has no web-features, so its pages can't count as shipped.
            "language": sum(test.startswith("third_party/test262/") for test in groups["unstated"]),
            "ceiling": len(inventory) - len(groups["opposes"]),
            "tentative": len(hidden), "tentative_opposed": sum(
                stance(found) == "opposes" for found in linked(rows, features, hidden).values()),
            "source": f"https://github.com/{repository}",
            "requests": dict(Counter(STANCES.get(row["position"], "unstated") for row in rows)),
            "matched": len({row["issue"] for found in linked(rows, features, inventory).values()
                            for row in found if row["position"]})}
        for test, found in linked(rows, features, inventory).items():
            for row in found:
                if row["position"]:
                    covered.setdefault((vendor, row["issue"]), set()).add(test)
    merged = {}
    for name, sides in proposals(data, manual):
        tests = frozenset().union(*(covered.get((vendor, row["issue"]), ()) for vendor in VENDORS for row in sides[vendor]))
        # Requests that cover the same pages are about the same feature, even when neither names the other.
        if tests:
            _, rows = merged.setdefault(tests, (name, {vendor: [] for vendor in VENDORS}))
            for vendor in VENDORS:
                rows[vendor] += sides[vendor]
    for tests, (name, sides) in merged.items():
        result["proposals"].append({
            "name": name, "urls": len(tests), "pass": {browser: len(tests & found) for browser, found in passed.items()},
            **{browser: {"stance": (held := stance(sides[vendor])),
                         "issues": [row["issue"] for row in sides[vendor] if held and stance([row]) == held]}
               for vendor, (browser, *_) in VENDORS.items()}})
    result["proposals"].sort(key=lambda row: (-row["urls"], row["name"]))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--save", nargs=2, type=Path, metavar=("WPT", "PACKAGE"))
    args = parser.parse_args()
    if args.save:
        save(*args.save)
    inventory, browsers = reference()
    tests = set(settled(inventory))
    features = servo_baseline.load()["features"]
    found = summary(load(), features, tests, {name: settled(passed) for name, passed in browsers.items()}, inventory)
    names = ("passed", *GROUPS, "ceiling")
    print(servo_baseline.table(("Browser", *(name.capitalize() for name in names)),
                               [(browser.capitalize(), *(f"{row[name]:,} ({row[name] / len(tests):.1%})" for name in names))
                                for browser, row in found["browsers"].items()]))
    print()
    print(servo_baseline.table(("Proposal", "Pages", "Mozilla", "WebKit", "Firefox passes", "Safari passes"), [
        (row["name"].replace("|", "\\|"), row["urls"], *(row[browser]["stance"] or "none" for browser in ("firefox", "safari")),
         row["pass"]["firefox"], row["pass"]["safari"]) for row in found["proposals"]]))


if __name__ == "__main__":
    main()
