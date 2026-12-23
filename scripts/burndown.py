"""Render Blitz WPT coverage tables from the saved area totals."""
import argparse
from collections import Counter, defaultdict
import csv

from compare import SAVED
from setup import WPT_PATHS, WPT_SUITES


def remaining(stages):
    final = next(reversed(stages.values()))
    return final["files"] - final["pass"]


def area_row(label, stages):
    final = next(reversed(stages.values()))
    passes = " | ".join(f"{row['pass']:,}" for row in stages.values())
    ran = final["files"] - final["skip"]
    return (f"| {label} | {ran:,} / {final['files']:,} | {passes} | "
            f"{final['pass'] / final['files']:.2%} | {remaining(stages):,} | "
            f"{final['checks_passed']:,} / {final['checks']:,} |")


def totals(areas):
    result = defaultdict(Counter)
    for stages in areas.values():
        for stage, counts in stages.items():
            result[stage].update(counts)
    return result


def table(heading, areas):
    summary = totals(areas)
    columns = ["Area", "Ran / reported", *[stage.title() for stage in summary],
               "Pass rate", "URLs left", "Passing checks"]
    yield ""
    yield f"## {heading}"
    yield ""
    yield "| " + " | ".join(columns) + " |"
    yield "|---|" + "---:|" * (len(columns) - 1)
    yield area_row("**Total**", summary)
    for name in sorted(areas, key=lambda name: (-remaining(areas[name]), name)):
        yield area_row(f"`{name}`", areas[name])


def coverage(file, full=False):
    areas = defaultdict(dict)
    with file.open() as stream:
        for row in csv.DictReader(stream):
            area = row.pop("area")
            stage = row.pop("stage")
            areas[area][stage] = Counter({k: int(v) for k, v in row.items()})

    # write_areas emits stages in replay order, followed by any candidate runs.
    order = list(next(iter(areas.values())))
    directories = defaultdict(dict)
    for area, stages in areas.items():
        if list(stages) != order:
            raise ValueError(f"Inconsistent stages for {area}")
        directories[area.partition("/")[0]][area] = stages
    lines = [
        "# Blitz WPT coverage by area",
        "",
        "Each stage shows passing URLs. Execution counts, pass rates, URLs left and checks "
        f"use the last stage ({order[-1].title()}). Rates use all reported URLs, including skips. "
        "Areas with the most URLs left come first.",
        "",
        "[Overall burndown](../../../README.md#wpt-burndown) · "
        "[Pinned run](run.json) · [Status counts by area](areas.csv) · [Changed URLs](changes.csv)",
    ]
    if full and "0020" in order:
        lines.extend(["", "Columns and Borders are the two pinned patches. "
                      "The [candidate runs](README.md#what-changed) through 0015 and 0020 "
                      "include both patches. [Candidate changes](candidates.csv) list each "
                      "changed URL and assertion."])
    if full and "recovered" in order:
        lines.extend(["", "Recovered adds the [scroll and image fixes](recovery/README.md) "
                      "to 0020. [Changes since 0020](recovery/changes.csv) include named assertions."])
    if full:
        lines.extend(["", f"[{len(directories)} top-level directories](#directories) and "
                      f"[{len(areas)} areas](#areas) show the same URLs at two levels of detail. "
                      "Each area uses the first two directories of the test path, or just the "
                      "first for tests directly inside it."])
        table_totals = {name: totals(group) for name, group in directories.items()}
        lines.extend(table("Directories", table_totals))
        lines.extend(table("Areas", areas))
    else:
        for suite in WPT_PATHS:
            lines.extend(table(suite.upper(), directories[suite]))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=WPT_SUITES, default="wpt")
    args = parser.parse_args()
    print(coverage(SAVED / args.suite / "areas.csv", full=args.suite == "full"), end="")
