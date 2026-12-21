"""Inspect finished Linux integration shards. Keep partial runs out of the full scores."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
import re
from pathlib import Path

from servo_regressions import FIELDS, PANIC, SEVERE, compare, record, selection
from servo_results import read
from servo_score import PINS

BASE = "clampbutton"
FINAL = "zerometrics"
BATCHES = {"dom", "paint", "columns1", "columns2", "columns3", "objects", "raster",
           "parsing", "fontxml", "followup"}


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def screen(archive, host, current):
    """An early warning from the focused selection, never a matched full-score comparison."""
    data = json.loads(gzip.decompress(archive.read_bytes()))
    if data["platform"] != host or data["wpt"] != PINS["wpt"]:
        raise ValueError("Focused baseline platform or WPT mismatch")
    before = {}
    for label in sorted(BATCHES):
        stages = data["reports"][label]
        for test, outcome in stages[BASE].items():
            if test in before:
                raise ValueError(f"Repeated selection URL {test}")
            if test in current:
                before[test] = outcome
    return compare(before, {t: current[t] for t in before}, before)


def save(directory, name, value):
    with (directory / name).open("x") as output:
        json.dump(value, output, indent=2, ensure_ascii=False)
        output.write("\n")


def inspect(run, stage, shard):
    inputs = json.loads((run / "builds.json").read_bytes())
    builds = {row["stage"]: row for row in inputs["builds"]}
    if inputs["wpt"] != PINS["wpt"]:
        raise ValueError("Different WPT pin")
    expected = selection(None, shard)
    stem = run / stage / f"shard-{shard}"
    log = stem.with_suffix(".log")
    report = stem.with_suffix(".json")
    if stem.with_suffix(".checked").exists():
        raise FileExistsError(f"Already checked {stem}")
    if inputs["processes"] != 12:
        raise ValueError("Expected the full 12-process configuration")
    rows, platform = read([report], stage)
    if platform["os"] != "linux" or platform["debug"] is not False:
        raise ValueError("Expected Linux release")
    if rows.keys() != expected:
        issue = {"missing": sorted(expected - rows.keys()), "extra": sorted(rows.keys() - expected)}
        save(stem.parent, stem.name + ".incomplete.json", issue)
        raise ValueError(f"Incomplete or unexpected shard inventory at {report}")
    directory = run / "ledger" / f"shard-{shard}"
    directory.mkdir(parents=True, exist_ok=True)
    panics = []
    scheduled = []
    ends = 0
    with log.open(errors="replace") as stream:
        for line, text in enumerate(stream, 1):
            if "SUITE_START:" in text:
                scheduled.extend(map(int, re.findall(r"SUITE_START: .*running (\d+) tests", text)))
            if re.match(r"^\s*[\d:.]+ TEST_END:", text):
                ends += 1
            if PANIC.search(text):
                panics.append([line, text.strip()[:800]])
    if scheduled != [len(expected)] or ends != len(rows):
        raise ValueError(f"Log inventory mismatch for {stem}: {scheduled}, {ends} ends")
    crashes = sorted(t for t, r in rows.items() if r[0] == "CRASH")
    summary = dict(stage=stage, input_commit=builds[stage]["input_commit"],
                   binary_sha256=builds[stage]["binary_sha256"], wpt=inputs["wpt"],
                   platform=platform, urls=len(rows), processes=inputs["processes"],
                   builds_sha256=sha256(run / "builds.json"), series_sha256=sha256(run / "series.json"),
                   counts=Counter(r[0] for r in rows.values()),
                   report_sha256=sha256(report), log_sha256=sha256(log), panics=panics, crashes=crashes)
    if stage == FINAL:
        early, signals = screen(run / "focused.json.gz", platform, rows)
        summary["focused_screen_only"] = early
        # These are unpaired observations, including severe outcomes outside the controls.
        # Keep them distinct from actual losses even after the baseline is available.
        with (directory / "observations.tsv").open("x", newline="") as output:
            writer = csv.writer(output, delimiter="\t", lineterminator="\n")
            writer.writerow(FIELDS)
            for test, (status, _) in sorted(rows.items()):
                if status in SEVERE:
                    writer.writerow(["linux", shard, "/" + test, "", 0, "UNPAIRED", status,
                                     "integration", "awaiting matched full baseline", "",
                                     report, 0, "pending"])
            for line, _ in panics:
                writer.writerow(["linux", shard, "", "panic", "", "UNPAIRED", stage, "integration",
                                 "locate in log", "", f"{log}:{line}", 0, "pending"])
        urgent = sorted(set(crashes) | {row[0] for row in signals})
        (directory / "priority.txt").write_text("".join("/" + url + "\n" for url in urgent))
        with (directory / "screen.tsv").open("x", newline="") as output:
            writer = csv.writer(output, delimiter="\t", lineterminator="\n")
            writer.writerow(FIELDS)
            for test, name, index, left, right in signals:
                writer.writerow(["linux", shard, "/" + test, name, index, left or "MISSING",
                                 right or "MISSING", "integration", "awaiting matched full baseline",
                                 builds[FINAL]["input_commit"], f"focused.json.gz {report}", 0, "pending"])
    else:
        other = run / FINAL / report.name
        pair = record(directory / "matched", str(shard), "integration", builds[FINAL]["input_commit"],
                      (BASE, report), (FINAL, other), expected)
        summary["matched"] = {k: v for k, v in pair.items() if isinstance(v, int)}
    save(directory, stage + ".json", summary)
    # Rebuild indexes using only checked shards. Keep all earlier per-shard evidence.
    for filename in ("observations.tsv", "screen.tsv", "matched/regressions.tsv"):
        dest = run / Path(filename).name
        tmp = dest.with_suffix(".tmp")
        with tmp.open("w", newline="") as out:
            writer = csv.writer(out, delimiter="\t", lineterminator="\n")
            writer.writerow(FIELDS)
            for case_file in sorted((run / "ledger").glob("shard-*/" + filename)):
                with case_file.open(newline="") as stream:
                    reader = csv.reader(stream, delimiter="\t")
                    if tuple(next(reader)) != FIELDS:
                        raise ValueError("Different ledger schema")
                    writer.writerows(reader)
        tmp.replace(dest)
    stem.with_suffix(".checked").write_text(summary["report_sha256"] + "\n")
    print(stage, shard, summary["counts"], "panics", len(panics), summary.get("matched", {}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=(BASE, FINAL))
    parser.add_argument("shard", type=int, choices=range(1, 7))
    parser.add_argument("--run", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    inspect(args.run.resolve(), args.stage, args.shard)
