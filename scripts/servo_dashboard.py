"""Write a one-page HTML dashboard of the saved Servo WPT results.

The page reads only files in this repository: the reference results, the full
runs, the focused pairs, the patch notes and the recurring crash list.
"""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess

from parity import area, changes
from servo_results import comparisons, load_pair
from servo_score import BROWSERS, DATA, PINS, PREVIOUS, RESULTS, local_runs, reference, targets
from setup import ROOT

TEMPLATE = Path(__file__).with_name("servo_dashboard.html")
COUNTS = ("urls", "nightly", "base", "latest", "ladybird", "servo_only", "ladybird_only", "both",
          "priority", "priority_pass", "priority_ladybird_gaps")
REPOSITORY = "https://github.com/jonathanKingston/browser-engine-experiments/blob/main/"
MODULES = 10
NOTE = re.compile(r"^(\d+)\. \*\*(.+?)\*\*(.*)$")
LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")


def top(test):
    return test.split("/", 1)[0]


def stages():
    return {"base": 0, **{stage["name"]: i for i, stage in enumerate(PINS["patches"], 1)}}


def plain(text):
    return LINK.sub(r"\1", text).replace("`", "").strip()


def notes():
    """Pair each pinned stage with its numbered entry in the patch series."""
    found = {}
    for line in (DATA / "README.md").read_text().splitlines():
        match = NOTE.match(line)
        if match:
            found[int(match[1])] = (plain(match[2]).rstrip("."), plain(match[3]))
    if sorted(found) != list(range(1, len(PINS["patches"]) + 1)):
        raise ValueError("Patch notes do not match the pinned stages")
    return found


def updated():
    try:
        # Date the data, not edits to the notes around it.
        command = ["git", "log", "-1", "--format=%cI", "--", "servo/results", "servo/pins.json"]
        stamp = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    if not stamp:
        return None
    return datetime.fromisoformat(stamp).astimezone(timezone.utc).strftime("%-d %b %Y, %H:%M UTC")


def counted(name, counts):
    return {"name": name, **{key: counts[key] for key in COUNTS}}


def run_summary(name, results, groups, ladybird, previous=None):
    passed = {test for test, status in results.items() if status == "PASS"}
    status = Counter(results.values())
    priority, broader = groups
    summary = {
        "name": name, "passed": len(passed), "priority": len(passed & priority),
        "broader": len(passed & broader), "timeouts": status["TIMEOUT"],
        "crashes": status["CRASH"], "skips": status["SKIP"],
        "gap": len(passed) - len(ladybird),
    }
    if previous is not None:
        gained, lost = passed - previous, previous - passed
        net = Counter(area(test) for test in gained)
        net.subtract(area(test) for test in lost)
        summary.update(gains=len(gained), losses=len(lost), priority_gains=len(gained & priority),
                   priority_losses=len(lost & priority),
                       areas=[[name, count] for name, count in net.most_common(4) if count > 0])
    return summary, passed


def focused(index, priority, inventory):
    """Count URL, assertion and crash changes for each measured build."""
    rows = []
    for previous, measured in comparisons(PINS["patches"]):
        before, after = load_pair(previous, measured[-1], inventory)
        delta = Counter()
        for test, _, occurrence, left, right in changes(before, after):
            for status, sign in ((left, "-"), (right, "+")):
                if not occurrence and status == "CRASH":
                    delta["crash" + sign] += 1
                if status == "PASS":
                    delta[("sub" if occurrence else "url") + sign] += 1
                    if not occurrence and test in priority:
                        delta["priority" + sign] += 1
        rows.append({
            "first": measured[0]["name"], "last": measured[-1]["name"],
            "from": index[measured[0]["name"]], "to": index[measured[-1]["name"]],
            "urls": len(before),
            "before": sum(row[0] == "PASS" for row in before.values()),
            "after": sum(row[0] == "PASS" for row in after.values()),
            "gains": delta["url+"], "losses": delta["url-"],
            "priority_gains": delta["priority+"], "priority_losses": delta["priority-"],
            "sub_gains": delta["sub+"], "sub_losses": delta["sub-"],
            "left_crash": delta["crash-"], "new_crash": delta["crash+"],
        })
    return rows


def build():
    servo, browsers = reference()
    index = stages()
    groups = targets(browsers)
    priority = groups[0]
    ladybird = browsers["ladybird"]
    tests = set(servo)

    nightly, nightly_passed = run_summary("nightly", servo, groups, ladybird)
    runs = []
    passes = {}
    previous = None
    latest_rows = None
    for entry, _, rows in local_runs():
        name = entry["stage"]
        statuses = {test: row[0] for test, row in rows.items()}
        summary, passed = run_summary(name, statuses, groups, ladybird, previous)
        summary["stage"] = index[name]
        summary["file"] = f"{REPOSITORY}servo/results/full/{name}.json.xz"
        runs.append(summary)
        passes[name] = passed
        previous = passed
        latest_rows = statuses
    base, latest = passes["base"], previous
    last_full = runs[-1]

    modules = defaultdict(Counter)
    areas = defaultdict(Counter)
    for test in tests:
        for key, table in ((top(test), modules), (area(test), areas)):
            counts = table[key]
            counts["urls"] += 1
            counts["nightly"] += test in nightly_passed
            counts["base"] += test in base
            counts["latest"] += test in latest
            counts["ladybird"] += test in ladybird
            counts["servo_only"] += test in latest and test not in ladybird
            counts["ladybird_only"] += test in ladybird and test not in latest
            counts["both"] += test in latest and test in ladybird
            if test in priority:
                counts["priority"] += 1
                counts["priority_pass"] += test in latest
                counts["priority_ladybird_gaps"] += test in ladybird and test not in latest

    by_size = sorted(modules.items(), key=lambda item: (-item[1]["urls"], item[0]))
    folded = Counter()
    for _, counts in by_size[MODULES:]:
        folded.update(counts)
    module_rows = [counted(name, counts) for name, counts in by_size[:MODULES]]
    module_rows.append(counted(f"other ({len(by_size) - MODULES} directories)", folded))

    measured = focused(index, priority, servo)
    pending = [row for row in measured if row["from"] > last_full["stage"]]
    if any(row["from"] <= last_full["stage"] < row["to"] for row in measured):
        raise ValueError("A focused batch spans the last full run")
    for earlier, run in zip(runs, runs[1:]):
        within = [row for row in measured if earlier["stage"] < row["from"] and row["to"] <= run["stage"]]
        run["focused_gains"] = sum(row["gains"] for row in within)
        run["focused_losses"] = sum(row["losses"] for row in within)

    by_stage = {}
    for number, row in enumerate(measured):
        for stage in range(row["from"], row["to"] + 1):
            by_stage[stage] = number
    patch_rows = []
    for number, (title, note) in sorted(notes().items()):
        stage = PINS["patches"][number - 1]
        files = stage["files"]
        patch_rows.append({
            "stage": number, "name": stage["name"], "title": title, "note": note,
            "file": REPOSITORY + "servo/" + files.get("servo", next(iter(files.values()))),
            "pair": by_stage.get(number),
        })

    with (RESULTS / "recurring.csv").open() as stream:
        recurring = [{**row, "latest": latest_rows[row["url"]]} for row in csv.DictReader(stream)]
    with (RESULTS / "blitz-overlap.csv").open() as stream:
        overlap = {row["url"]: row for row in csv.DictReader(stream)}
    # The overlap list also keeps one focused stage that no full run covers.
    blitz = {"urls": len(overlap), "nightly": len(overlap.keys() & nightly_passed),
             "runs": [[name, index[name], len(overlap.keys() & passed)] for name, passed in passes.items()],
             "focused": ["sanitizerdeclarative", index["sanitizerdeclarative"],
                         sum(row["sanitizerdeclarative"] == "PASS" for row in overlap.values())]}

    public = [{"product": product, "version": run["browser_version"],
               "os": f"{run['os_name']} {run['os_version']}",
               "url": f"https://wpt.fyi/results/?run_id={run['id']}",
               "passed": len(nightly_passed) if product == "servo" else len(browsers[product])}
              for product, run in BROWSERS.items()]

    return {
        "updated": updated(),
        "pins": {key: PINS[key] for key in ("servo", "stylo", "taffy", "wpt")},
        "previous_servo": PREVIOUS["servo"],
        "patches": len(PINS["patches"]),
        "totals": {"urls": len(tests), "priority": len(priority), "broader": len(groups[1]),
                   "ladybird": len(ladybird), "ladybird_priority": len(ladybird & priority),
                   "ladybird_broader": len(ladybird & groups[1])},
        "nightly": nightly, "runs": runs, "public": public,
        "pending": {"pairs": len(pending), "first": last_full["stage"] + 1,
                    "last": len(PINS["patches"]), "last_name": PINS["patches"][-1]["name"],
                    **{key: sum(row[key] for row in pending)
                       for key in ("gains", "losses", "priority_gains", "priority_losses")}},
        "modules": module_rows,
        "areas": [counted(name, counts) for name, counts in sorted(areas.items())],
        "tops": [counted(name, counts) for name, counts in by_size],
        "focused": measured, "patch_list": patch_rows,
        "recurring": recurring, "blitz": blitz,
    }


def write(directory, data=None):
    """Save the page beside the data it fetches."""
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "index.html").write_text(TEMPLATE.read_text())
    (directory / "data.json").write_text(
        json.dumps(data or build(), ensure_ascii=False, separators=(",", ":")) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / ".runs" / "servo-dashboard",
                        help="directory for index.html and data.json")
    write(parser.parse_args().out)


if __name__ == "__main__":
    main()
