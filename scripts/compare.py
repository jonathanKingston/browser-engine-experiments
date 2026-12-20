"""Compare paired Blitz runs. The default input is the checked-in evidence."""
import argparse
import csv
import json
from pathlib import Path
import sys

from setup import DATA, PINS, affected

STAGES = ["upstream"] + [p["stage"] for p in PINS["patches"]]
SAVED = DATA / "results"
KNOWN = ("columns", "css/css-values/calc-size/calc-size-table.html",
         "shrink-to-fit parent of a table with width: calc-size(min-content, size)", 1)


def read_report(file, base, wpt):
    report = json.loads(file.read_text())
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
    return [read_report(folder / suite / (name + ".json"), meta["blitz"], meta["wpt"])
            for name in STAGES]


def losses(stage, path, before, after):
    old, a = before
    new, b = after
    if [s[0] for s in a] != [s[0] for s in b]:
        raise ValueError(f"Subtest list changed for {path}")
    if (old == "PASS" and new != "PASS") or (new not in ("PASS", "FAIL") and new != old):
        yield f"{path} {old} -> {new}"
    seen = {}
    for (name, left), (_, right) in zip(a, b):
        seen[name] = seen.get(name, 0) + 1
        if left != right and (left == "PASS" or right not in ("PASS", "FAIL")):
            issue = f"{path} [{name} #{seen[name]}] {left} -> {right}"
            if (stage, path, name, seen[name]) == KNOWN and (left, right) == ("PASS", "FAIL"):
                print("  Known loss:", issue)
            else:
                yield issue


def checks(row):
    status, subs = row
    return [s for _, s in subs] or [status]


def compare(suite, reports, reference, exact=False):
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

    for i, stage in enumerate(STAGES[1:], 1):
        before, after = reports[i-1:i+1]
        gained = lost = 0
        for path in sorted(paths):
            errors.extend(f"{stage}: {e}" for e in losses(stage, path, before[path], after[path]))
            gained += before[path][0] != "PASS" and after[path][0] == "PASS"
            lost += before[path][0] == "PASS" and after[path][0] != "PASS"
        previous = {p for p in reference[0] if reference[i-1][p][0] != "PASS"
                    and reference[i][p][0] == "PASS"}
        covered = sum(reports[0][p][0] == "PASS" for p in previous & paths)
        missing = {p for p in previous & paths if after[p][0] != "PASS"}
        print(f"  {stage}: +{gained} -{lost} files. Of {len(previous & paths)} previous wins, "
              f"{covered} pass upstream, {len(missing)} still fail after patch.")
        if missing:
            print("  Missing wins:", ", ".join(sorted(missing)))
        if suite in ("tables", "affected") and gained == 0:
            errors.append(f"Review {stage}: no additional files passed")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, nargs="?")
    parser.add_argument("--exact", action="store_true")
    args = parser.parse_args()
    meta = json.loads((args.run / "run.json").read_text()) if args.run else PINS
    folder = args.run / "reports" if args.run else SAVED
    suites = [s for s in ("tables", "related", "affected") if (folder / s).is_dir()]
    if not suites:
        raise ValueError("Missing results")
    errors = []
    changes = []
    for suite in suites:
        reports = load_suite(folder, suite, meta)
        if suite == "affected":
            tables = load_suite(SAVED, "tables", PINS)
            related = load_suite(SAVED, "related", PINS)
            saved = [{p: (a if p in a else b)[p] for p in affected()} for a, b in zip(tables, related)]
        else:
            saved = load_suite(SAVED, suite, PINS)
        if (suite != "tables" or meta["wpt"] == PINS["wpt"]) and set(reports[0]) != set(saved[0]):
            raise ValueError(f"{suite} differs from expected test inventory")
        errors.extend(compare(suite, reports, saved, args.exact))
        for path in sorted(reports[0]):
            rows = [r[path] for r in reports]
            if rows[0] != rows[1] or rows[1] != rows[2]:
                changes.append([suite, path, *[r[0] for r in rows],
                                *[checks(r).count("PASS") for r in rows], len(checks(rows[0]))])
    if args.run:
        with (args.run / "changes.csv").open("w", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(["suite", "test", *STAGES, *[s + "_passes" for s in STAGES], "checks"])
            writer.writerows(changes)
    for error in errors:
        print("REVIEW:", error, file=sys.stderr)
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
