"""Compare the identical completed Mac selection using the pinned existing reader."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("library", "selection", "before", "after", "out", "descriptor"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.library.resolve()))
    from servo_results import read, save_pair, encode
    from parity import changes
    descriptor = json.loads(args.descriptor.read_bytes())
    baseline = descriptor["baseline"]
    if hashlib.sha256(args.selection.read_bytes()).hexdigest() != descriptor["integration"]["sha256"]:
        raise ValueError("Control selection differs from its reviewed digest")
    left, host = read([args.before], baseline)
    right, other = read([args.after], "wdcaret")
    wanted = {line.removeprefix("/") for line in args.selection.read_text().splitlines() if line}
    if host != other or host["os"] != "mac" or host["debug"] is not False:
        raise ValueError("Mismatched or unexpected Mac build platforms")
    if set(left) != wanted or set(right) != wanted or len(wanted) != descriptor["integration"]["count"]:
        raise ValueError("Missing, additional or incomplete control inventory")
    args.out.mkdir()
    delta = list(changes(left, right))
    losses = [row for row in delta if row[3] == "PASS"]
    observations = [row for row in delta if row[4] != "PASS"]
    severe = [row for row in delta if row[4] in ("CRASH", "ERROR", "TIMEOUT", "NOTRUN", "PRECONDITION_FAILED")]
    concerns = [row for row in delta if row in losses or row in severe or not row[4]]
    for name, rows in (("changes", delta), ("losses", losses), ("nonpassing-observations", observations),
                       ("new-severe-outcomes", severe)):
        (args.out / (name + ".json")).write_text(json.dumps(rows, indent=2) + "\n")
        with (args.out / (name + ".tsv")).open("w", newline="") as output:
            writer = csv.writer(output, delimiter="\t")
            writer.writerow(["url", "assertion", "occurrence", "before", "after"])
            writer.writerows(rows)
    with (args.out / "regressions.tsv").open("w", newline="") as output:
        writer = csv.writer(output, delimiter="\t")
        writer.writerow(["platform", "url", "assertion", "occurrence", "before", "after",
                         "owner", "status", "suspected_commit_or_pr", "baseline_evidence",
                         "candidate_evidence", "repeat_counts", "verification_build"])
        for row in concerns:
            writer.writerow(["mac", *row, "coordinator", "needs-triage", "",
                             args.before.name, args.after.name, "1 baseline / 1 candidate", ""])
    (args.out / "pair.json").write_bytes(encode(save_pair(args.before, args.after, [baseline, "wdcaret"])))
    summary = {"platform": host, "selected": len(wanted),
               "before_passed": sum(row[0] == "PASS" for row in left.values()),
               "after_passed": sum(row[0] == "PASS" for row in right.values()),
               "url_gains": sum(not row[2] and row[4] == "PASS" for row in delta),
               "url_losses": sum(not row[2] and row[3] == "PASS" for row in delta),
               "assertion_pass_losses": sum(bool(row[2]) for row in losses),
               "new_severe_outcomes": len(severe),
               "unresolved_observations": len(concerns),
               "report_sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                                 for path in (args.before, args.after)},
               "reader_sha256": {name: hashlib.sha256((args.library / name).read_bytes()).hexdigest()
                                 for name in ("servo_results.py", "parity.py")},
               "review": "Raw losses, missing assertions and severe changes require review before merging; no flake is automatically waived."}
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
