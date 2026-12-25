"""List the WPT URLs that at least two stable browsers pass and Servo misses."""
import argparse
from collections import Counter
import csv
import io

from parity import area, score
from servo_score import BROWSERS, PINS, RESULTS, local_runs, passing, reference, run_name

PEERS = ("chrome", "firefox", "safari")
NAMES = {"chrome": "Chrome", "firefox": "Firefox", "safari": "Safari", "servo": "Servo"}
COMBINATIONS = (PEERS, ("chrome", "firefox"), ("chrome", "safari"), ("firefox", "safari"))
OUT = RESULTS / "peers"
LARGEST = 20


def peer_sets(browsers):
    counts = Counter(test for peer in PEERS for test in browsers[peer])
    agreed = {test for test, count in counts.items() if count >= 2}
    everyone = set.intersection(*(browsers[peer] for peer in PEERS))
    return agreed, everyone


def only(browsers, peers, tests):
    """URLs these peers pass and the remaining peer misses."""
    chosen = set.intersection(*(browsers[peer] for peer in peers))
    for peer in PEERS:
        if peer not in peers:
            chosen -= browsers[peer]
    return chosen & tests


def firefox_safari(browsers):
    """Include URLs regardless of the Chrome result."""
    firefox, safari = browsers["firefox"], browsers["safari"]
    return firefox & safari, firefox | safari


def missing_urls(browsers, statuses, selection):
    both, either = firefox_safari(browsers)
    missing = (both if selection == "both" else either) - passing(statuses)
    return sorted(missing, key=lambda url: (url not in both, url))


def render(servo, browsers, runs):
    tests = set(servo)
    agreed, everyone = peer_sets(browsers)
    name, statuses = runs[-1]
    passed = passing(statuses)
    missed = agreed - passed
    lines = [
        "# Which WPTs does Servo miss that other engines pass?", "",
        f"On [the same WPT revision](https://github.com/web-platform-tests/wpt/tree/{PINS['wpt']}), "
        f"at least two stable browsers pass {len(agreed):,} URLs. "
        f"Servo at `{name}` misses **{len(missed):,}** of them. "
        f"All three browsers pass **{len(missed & everyone):,}** of those misses.", "",
        "The [complete local runs](../full) use macOS arm64, and experimental features. "
        "The [score table](../progress.md#local-runs) names the media and WebRTC backends. "
        "The public products use different hosts and builds. "
        "The full comparison stops at the last complete local build. "
        "[Focused tests](../focused.md) of later changes are reported separately.", "",
        "| Product or build | All shared URLs | At least two peers pass | All three pass |",
        "|---|---:|---:|---:|",
    ]
    products = [(NAMES[peer], browsers[peer]) for peer in PEERS]
    builds = [("Servo nightly", passing(servo))]
    builds += [(f"Local [{stage}](../full/{stage}.json.xz)", passing(rows)) for stage, rows in runs]
    for label, engine in products + builds:
        lines.append(f"| {label} | {score(tests, engine)} | {score(agreed, engine)} | "
                     f"{score(everyone, engine)} |")

    both, either = firefox_safari(browsers)
    lines += [
        "", "## Firefox and Safari", "",
        "The first set contains URLs that both Firefox and Safari pass, regardless of Chrome. "
        "The second contains every URL that at least one of the two passes. "
        "The last two columns count the URLs each build misses in those sets.", "",
        "| Build | Both pass | At least one passes | Missed from both | Missed from either |",
        "|---|---:|---:|---:|---:|",
    ]
    for label, engine in builds:
        lines.append(f"| {label} | {score(both, engine)} | {score(either, engine)} | "
                     f"{len(both - engine):,} | {len(either - engine):,} |")
    lines += [
        "", "To replay the latest local gaps, use "
        "`python3 scripts/servo_peers.py --missing both > urls.txt` from the repository root. "
        "Use `--missing either` for the larger set, with the common gaps first. "
        "Pass the resulting file to [the focused runner](../../README.md#replay-a-patch).",
        "", "## Peer combinations", "",
        "Each row is disjoint. For example, the Chrome and Firefox row excludes Safari passes.", "",
        "| Only these peers pass | URLs | Local Servo passes | Local Servo misses |",
        "|---|---:|---:|---:|",
    ]
    for peers in COMBINATIONS:
        chosen = only(browsers, peers, tests)
        lines.append(f"| {', '.join(NAMES[peer] for peer in peers)} | {len(chosen):,} | "
                     f"{len(chosen & passed):,} | {len(chosen - passed):,} |")

    groups = {}
    for test in agreed:
        groups.setdefault(area(test), set()).add(test)
    rows = []
    for key, group in groups.items():
        lost = group - passed
        rows.append((key, len(group), len(lost), len(lost & everyone)))
    rows.sort(key=lambda row: (-row[2], row[0]))
    lines += [
        "", "## Largest gaps by test directory", "",
        "| Area | At least two pass | Servo misses | Of those, all three pass |",
        "|---|---:|---:|---:|",
        *(f"| `{key}` | {group:,} | {lost:,} | {common:,} |" for key, group, lost, common in rows[:LARGEST]),
        "",
        "See [every area with a URL that two peers pass](areas.csv) and [the URL list](gaps.csv). "
        "Each URL variant counts once. "
        "A full pass needs a standalone PASS or an OK harness with at least one subtest and all "
        "subtests passing. OK in the gap list indicates incomplete subtest success. "
        "Skips, errors, timeouts and crashes count against support.", "",
        "## Reference runs", "",
    ]
    for product in (*PEERS, "servo"):
        run = BROWSERS[product]
        # Servo's version string already starts with its name.
        version = run["browser_version"]
        label = version if version.startswith(NAMES[product]) else f"{NAMES[product]} {version}"
        lines.append(f"- [{label}](https://wpt.fyi/results/?run_id={run['id']}) "
                     f"on {run['os_name']} {run['os_version']}")
    lines += ["", "Run `python3 scripts/servo_peers.py` from the repository root to regenerate these "
              "files using the repository's hash and inventory checks.", ""]

    areas = io.StringIO()
    writer = csv.writer(areas, lineterminator="\n")
    writer.writerow(["area", "at_least_two", "servo_misses", "all_three", "all_three_misses"])
    for key, group, lost, common in sorted(rows):
        writer.writerow([key, group, lost, len(groups[key] & everyone), common])

    gaps = io.StringIO()
    writer = csv.writer(gaps, lineterminator="\n")
    writer.writerow(["url", "servo", "nightly", *PEERS])
    for test in sorted(missed):
        writer.writerow([test, statuses[test], servo[test], *(int(test in browsers[p]) for p in PEERS)])
    return {"README.md": "\n".join(lines), "areas.csv": areas.getvalue(), "gaps.csv": gaps.getvalue()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--missing", choices=["both", "either"],
                       help="print missing URLs passed by both or either of Firefox and Safari")
    group.add_argument("--check", action="store_true", help="fail if the saved files are stale")
    args = parser.parse_args()
    servo, browsers = reference()
    runs = [(run_name(entry), {test: row[0] for test, row in rows.items()})
            for entry, _, rows in local_runs()]
    if args.missing:
        for test in missing_urls(browsers, runs[-1][1], args.missing):
            print("/" + test)
        return
    files = render(servo, browsers, runs)
    if not args.check:
        OUT.mkdir(exist_ok=True)
    for filename, contents in files.items():
        path = OUT / filename
        if args.check:
            if not path.exists() or path.read_text() != contents:
                raise ValueError(f"Stale {path}")
        else:
            path.write_text(contents)


if __name__ == "__main__":
    main()
