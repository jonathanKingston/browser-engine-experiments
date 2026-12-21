"""Compare paired Blitz runs. The default input is the checked-in evidence."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

from setup import DATA, PINS, WPT_STAGES, affected

STAGES = ["upstream"] + [p["stage"] for p in PINS["patches"]]
SAVED = DATA / "results"
KNOWN = ("columns", "css/css-values/calc-size/calc-size-table.html",
         "shrink-to-fit parent of a table with width: calc-size(min-content, size)", 1)


def read_report(file, base, wpt):
    opener = gzip.open if file.suffix == ".gz" else open
    with opener(file, "rb") as stream:
        report = json.load(stream)
    info = report["run_info"]
    if (info["product"], info["browser_version"], info["revision"]) != ("blitz", base, wpt):
        raise ValueError(f"Wrong engine or WPT revision in {file}")
    results = {}
    for row in report["results"]:
        test = row["test"]
        if test in results:
            raise ValueError(f"Duplicate test {test}")
        # Some WPT files repeat subtest names. Keep each occurrence.
        subs = [(s["name"], s["status"]) for s in row.get("subtests", [])]
        results[test] = (row["status"], subs)
    if not results:
        raise ValueError(f"No tests in {file}")
    return results


def load_suite(folder, suite, meta):
    suffix = ".json.gz" if suite == "wpt" and folder == SAVED else ".json"
    return [read_report(folder / suite / (name + suffix), meta["blitz"], meta["wpt"])
            for name in (WPT_STAGES if suite == "wpt" else STAGES)]


def affected_reference():
    """Use the original samples first, then the saved control and CSS/SVG runs."""
    paths = set(affected())
    tables = load_suite(SAVED, "tables", PINS)
    related = load_suite(SAVED, "related", PINS)
    reports = []
    for stage, table, other in zip(STAGES, tables, related):
        # Keep the last measured result as the expectation for controls outside
        # the two table samples. The runner still executes them at every stage.
        baseline = stage if stage in WPT_STAGES else WPT_STAGES[-1]
        controls = read_report(SAVED / "coverage/default" / (baseline + ".json"),
                               PINS["blitz"], PINS["wpt"])
        sample = {**controls, **other, **table}
        report = {p: sample[p] for p in paths & sample.keys()}
        missing = paths - report.keys()
        if missing:
            wpt = read_report(SAVED / "wpt" / (baseline + ".json.gz"), PINS["blitz"], PINS["wpt"])
            report.update((p, wpt[p]) for p in missing)
        reports.append(report)
    return reports


def outcomes(path, row):
    status, subs = row
    # Occurrence zero identifies the file, even if a subtest has an empty name.
    yield (path, "", 0), status
    seen = {}
    for name, status in subs:
        seen[name] = seen.get(name, 0) + 1
        yield (path, name, seen[name]), status


def label(key):
    path, name, occurrence = key
    return f"{path} [{name} #{occurrence}]" if occurrence else path


def passing(report):
    return {key for path, row in report.items()
            for key, status in outcomes(path, row) if status == "PASS"}


def losses(stage, path, before, after):
    if [s[0] for s in before[1]] != [s[0] for s in after[1]]:
        raise ValueError(f"Subtest list changed for {path}")
    for (key, left), (_, right) in zip(outcomes(path, before), outcomes(path, after)):
        if left != right and (left == "PASS" or right not in ("PASS", "FAIL")):
            issue = f"{label(key)} {left} -> {right}"
            if (stage, *key) == KNOWN and (left, right) == ("PASS", "FAIL"):
                print("  Known loss:", issue)
            else:
                yield issue


def checks(row):
    status, subs = row
    return [s for _, s in subs] or [status]


def write_areas(file, reports):
    """Group URLs by CSS module or SVG directory, keeping skips and timeouts visible."""
    with file.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["stage", "area", "files", "pass", "fail", "skip", "timeout", "crash",
                         "checks", "checks_passed"])
        for stage, report in zip(STAGES, reports):
            areas = defaultdict(Counter)
            for path, row in report.items():
                directory = urlsplit(path).path.rpartition("/")[0]
                area = "/".join(directory.split("/")[:2])
                totals = areas[area]
                totals["files"] += 1
                totals[row[0]] += 1
                statuses = checks(row)
                totals["checks"] += len(statuses)
                totals["passed"] += statuses.count("PASS")
            for area, totals in sorted(areas.items()):
                writer.writerow([stage, area, totals["files"], totals["PASS"], totals["FAIL"],
                                 totals["SKIP"], totals["TIMEOUT"], totals["CRASH"],
                                 totals["checks"], totals["passed"]])


def compare(suite, reports, reference, exact=False):
    if len(reports) != len(reference):
        raise ValueError(f"{suite} stage count changed")
    paths = set(reports[0])
    if any(set(r) != paths for r in reports):
        raise ValueError(f"{suite} test inventory changed between stages")
    errors = []
    for stage, run, saved in zip(STAGES, reports, reference):
        passed = sum(row[0] == "PASS" for row in run.values())
        details = [s for row in run.values() for s in checks(row)]
        print(f"{suite} {stage}: {passed}/{len(paths)} files, {details.count('PASS')}/{len(details)} checks")
        if exact:
            for path in sorted(paths | set(saved)):
                if run.get(path) != saved.get(path):
                    errors.append(f"{stage} differs from saved results for {path}")

    upstream = passing(reports[0])
    previous = passing(reference[0])
    for i, stage in enumerate(STAGES[1:len(reports)], 1):
        before, after = reports[i-1:i+1]
        gained = lost = 0
        for path in sorted(paths):
            errors.extend(f"{stage}: {e}" for e in losses(stage, path, before[path], after[path]))
            gained += before[path][0] != "PASS" and after[path][0] == "PASS"
            lost += before[path][0] == "PASS" and after[path][0] != "PASS"
        # A different win or a fix in a later patch cannot replace a saved gain.
        saved = passing(reference[i])
        wins = saved - previous
        previous = saved
        missing = wins - passing(after)
        covered = wins & upstream
        files = sum(occurrence == 0 for _, _, occurrence in wins)
        print(f"  {stage}: +{gained} -{lost} files. Saved gains include {files} files "
              f"and {len(wins) - files} subtests. {len(covered)} pass upstream, {len(missing)} missing.")
        for key in sorted(covered):
            print("    Already passing upstream:", label(key))
        for key in sorted(missing):
            errors.append(f"{stage}: missing saved gain for {label(key)}")
        if suite in ("tables", "affected", "wpt") and gained == 0:
            errors.append(f"Review {stage}: no additional files passed")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, nargs="?")
    parser.add_argument("--exact", action="store_true")
    args = parser.parse_args()
    meta = json.loads((args.run / "run.json").read_text()) if args.run else PINS
    folder = args.run / "reports" if args.run else SAVED
    suites = [s for s in ("tables", "related", "affected", "wpt") if (folder / s).is_dir()]
    if not suites:
        raise ValueError("Missing results")
    errors = []
    changes = []
    for suite in suites:
        reports = load_suite(folder, suite, meta)
        if not args.run:
            saved = reports
        elif suite == "affected":
            saved = affected_reference()
        else:
            saved = load_suite(SAVED, suite, PINS)
        fixed = suite in ("affected", "related") or meta["wpt"] == PINS["wpt"]
        if fixed and set(reports[0]) != set(saved[0]):
            raise ValueError(f"{suite} differs from expected test inventory")
        if args.run and suite == "wpt":
            write_areas(args.run / "areas.csv", reports)
        errors.extend(compare(suite, reports, saved, args.exact))
        for path in sorted(reports[0]):
            rows = [r[path] for r in reports]
            if any(row != rows[0] for row in rows[1:]):
                changes.append([suite, path, *[r[0] for r in rows],
                                *[checks(r).count("PASS") for r in rows], len(checks(rows[0]))])
    if args.run:
        stages = WPT_STAGES if suites == ["wpt"] else STAGES
        with (args.run / "changes.csv").open("w", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(["suite", "test", *stages, *[s + "_passes" for s in stages], "checks"])
            writer.writerows(changes)
    for error in errors:
        print("REVIEW:", error, file=sys.stderr)
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
