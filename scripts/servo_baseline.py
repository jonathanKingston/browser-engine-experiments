#!/usr/bin/env python3
"""Count the Baseline web features that Servo and the other browsers pass.

WPT's WEB_FEATURES.yml files map test pages to features. The web-features package says which
features are Baseline. A browser passes a feature when it passes at least half of its mapped pages.
servo/notes/baseline-features.md has the reasons for that rule and what the count leaves out.

The pages of each feature come from a saved copy. Refresh it when the WPT pin or the reference
results change, from a full checkout of WPT at the pin and an unpacked web-features package:

    npm pack web-features@VERSION
    python3 scripts/servo_baseline.py --save .runs/wpt PACKAGE_DIRECTORY
"""
import argparse
import json
import lzma
from multiprocessing import Pool
import os
from pathlib import Path
import re
import subprocess
import sys

from servo_score import BROWSERS, PINS, RESULTS, local_runs, reference

SAVED = RESULTS / "baseline.json.xz"
MAJOR = ("chrome", "firefox", "safari")
SHOWN = ("servo", "base", "nightly", *MAJOR, "ladybird")
LEVELS = {"high": "Widely available", "low": "Newly available"}
SHARE = 50
SHARES = (50, 60, 70, 75, 80, 90, 95, 100)


def map_directory(job):
    """Map one directory with WPT's own code, which is much slower on the whole tree at once."""
    root, directory = job
    if root not in sys.path:
        sys.path.insert(0, root)
    from tools import localpaths  # noqa: F401  It adds the libraries that the next two need.
    from tools.web_features.manifest import CmdConfig, map_tests_to_web_features
    from tools.web_features.web_feature_map import WebFeaturesMap
    found = WebFeaturesMap()
    map_tests_to_web_features(CmdConfig(root, "/"), directory, found)
    return found.to_dict()


def map_pages(wpt):
    """Collect each feature's pages from the topmost directories that have a WEB_FEATURES.yml file."""
    root = str(wpt.resolve())
    sizes = {}
    for directory, children, files in os.walk(root):
        if "WEB_FEATURES.yml" in files:
            children.clear()
            sizes[os.path.relpath(directory, root)] = sum(len(names) for _, _, names in os.walk(directory))
        children[:] = [name for name in children if name != ".git"]
    pages = {}
    with Pool() as pool:
        jobs = [(root, directory) for directory in sorted(sizes, key=sizes.get, reverse=True)]
        for found in pool.imap_unordered(map_directory, jobs):
            for feature, urls in found.items():
                pages.setdefault(feature, set()).update(url.removeprefix("/") for url in urls)
    return pages


def level(feature, date):
    """Give the Baseline level on a date. The package marks a date that it only knows a limit for with ≤."""
    status = feature["status"]
    if not status["baseline"]:
        return None
    if status.get("baseline_high_date", "9999").lstrip("≤") <= date:
        return "high"
    return "low" if status["baseline_low_date"].lstrip("≤") <= date else None


def version(text):
    return [int(part) for part in re.match(r"≤?(\d+(?:\.\d+)*)", text)[1].split(".")]


def supporters(feature):
    """Name the major browsers whose saved run is of a version with the feature."""
    support = feature["status"]["support"]
    return [name for name in MAJOR
            if name in support and version(support[name]) <= version(BROWSERS[name]["browser_version"])]


def combine(pages, features, inventory, date):
    """Join the pages to the features. Keep every Baseline feature and every other one with pages."""
    joined, unknown = {}, []
    for name, urls in pages.items():
        while features.get(name, {}).get("kind") == "moved":
            name = features[name]["redirect_target"]
        if features.get(name, {}).get("kind") == "feature":
            joined.setdefault(name, set()).update(urls)
        else:
            unknown.append(name)
    rows = {}
    for name, feature in sorted(features.items()):
        if feature["kind"] != "feature":
            continue
        urls, baseline = joined.get(name, set()), level(feature, date)
        if baseline or urls & inventory:
            rows[name] = {"level": baseline, "supported": supporters(feature), "mapped": len(urls),
                          "javascript": any(key.startswith("javascript.") for key in feature.get("compat_features", ())),
                          "tests": sorted(urls & inventory)}
    return rows, sorted(unknown)


def save(wpt, package):
    revision, date = subprocess.run(["git", "-C", str(wpt), "log", "-1", "--format=%H %cs"],
                                    capture_output=True, check=True, text=True).stdout.split()
    if revision != PINS["wpt"]:
        raise ValueError(f"WPT is at {revision}, not the pin")
    features = json.loads((package / "data.json").read_text())["features"]
    rows, unknown = combine(map_pages(wpt), features, reference()[0].keys(), date)
    data = {"wpt": revision, "date": date, "unknown": unknown, "features": rows,
            "web_features": json.loads((package / "package.json").read_text())["version"]}
    SAVED.write_bytes(lzma.compress(json.dumps(data, separators=(",", ":")).encode(), preset=9))


def load():
    data = json.loads(lzma.decompress(SAVED.read_bytes()))
    if data["wpt"] != PINS["wpt"]:
        raise ValueError("The saved features are for another WPT revision")
    return data


def passes():
    """Collect the pages that each browser passes, with Servo's newest full run, its first one and the nightly."""
    nightly, browsers = reference()
    found = {"nightly": {test for test, status in nightly.items() if status == "PASS"}, **browsers}
    for entry, _, rows in local_runs():
        if entry["stage"] == "base":
            found["base"] = {test for test, row in rows.items() if row[0] == "PASS"}
    found["servo"] = {test for test, row in rows.items() if row[0] == "PASS"}
    return entry["stage"], found


def reaches(passed, tests, share):
    return 100 * len(passed.intersection(tests)) >= share * len(tests)


def count(features, passed, share=SHARE):
    """Count the features of each Baseline level, the ones with a page to count, and each browser's passes."""
    result = {}
    for key in LEVELS:
        rows = [row for row in features.values() if row["level"] == key]
        tests = [row["tests"] for row in rows if row["tests"]]
        result[key] = {
            "features": len(rows), "countable": len(tests),
            "unmapped": sum(not row["mapped"] for row in rows),
            "not_run": sum(bool(row["mapped"]) and not row["tests"] for row in rows),
            "javascript": sum(row["javascript"] and not row["tests"] for row in rows),
            "pass": {name: sum(reaches(found, urls, share) for urls in tests) for name, found in passed.items()},
        }
    return result


def shared_pages(features, passed):
    """Count the features in which a browser passes every page that Chrome, Firefox and Safari all pass."""
    agreed = set.intersection(*(passed[name] for name in MAJOR))
    result = {}
    for key in LEVELS:
        tests = [found for row in features.values() if row["level"] == key
                 and (found := agreed.intersection(row["tests"]))]
        result[key] = {"countable": len(tests),
                       "pass": {name: sum(urls <= found for urls in tests) for name, found in passed.items()}}
    return result


def calibration(features, passed, share):
    """Give the share of features that pass, among those the major browsers support and those they don't."""
    found = {True: [], False: []}
    for row in features.values():
        if row["tests"]:
            for name in MAJOR:
                found[name in row["supported"]].append(reaches(passed[name], row["tests"], share))
    return [sum(rows) / len(rows) for rows in (found[True], found[False])]


def failing(features, passed):
    """List the Baseline features that Servo fails, those that the other browsers do best in first."""
    rows = []
    for name, row in features.items():
        if row["level"] and row["tests"] and not reaches(passed["servo"], row["tests"], SHARE):
            shares = [100 * len(passed[browser].intersection(row["tests"])) / len(row["tests"])
                      for browser in ("servo", *MAJOR)]
            rows.append((name, row["level"], len(row["tests"]), *map(round, shares)))
    return sorted(rows, key=lambda row: (-min(row[4:]), row[0]))


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|---|" + "---:|" * (len(header) - 1)]
    return "\n".join(lines + ["| " + " | ".join(map(str, row)) + " |" for row in rows])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--save", nargs=2, type=Path, metavar=("WPT", "PACKAGE"))
    parser.add_argument("--failing", action="store_true", help="list the features that Servo fails instead")
    args = parser.parse_args()
    if args.save:
        save(*args.save)
    data = load()
    features = data["features"]
    stage, passed = passes()
    if args.failing:
        print(table(("Feature", "Level", "Pages", "Servo %", *(f"{name.title()} %" for name in MAJOR)),
                    failing(features, passed)))
        return
    print(f"Servo at stage {stage}, web-features {data['web_features']}, Baseline on {data['date']}\n")
    counts = {share: count(features, passed, share) for share in SHARES}
    print(table(("Level", "Features", "Countable", "No mapped page", "Mapped, but not run", "JavaScript, not countable"),
                [(label, *(counts[SHARE][key][name]
                           for name in ("features", "countable", "unmapped", "not_run", "javascript")))
                 for key, label in LEVELS.items()]))
    shared = shared_pages(features, passed)
    for key, label in LEVELS.items():
        rows = [(f"{share}% of pages" if share < 100 else "Every page",
                 *(counts[share][key]["pass"][name] for name in SHOWN)) for share in SHARES]
        rows.append((f"Every page that the three pass, of {shared[key]['countable']}",
                     *(shared[key]["pass"][name] for name in SHOWN)))
        print(f"\n{label}, of {counts[SHARE][key]['countable']}\n")
        print(table(("Rule", *(name.title() for name in SHOWN)), rows))
    print("\nChrome, Firefox and Safari, on every feature with pages\n")
    print(table(("Rule", "Supported features that pass", "Others that pass"),
                [(f"{share}% of pages", *(f"{100 * value:.0f}%" for value in calibration(features, passed, share)))
                 for share in (25, 40, *SHARES)]))
    if data["unknown"]:
        print(f"\nNames in WPT that web-features doesn't have: {', '.join(data['unknown'])}")


if __name__ == "__main__":
    main()
