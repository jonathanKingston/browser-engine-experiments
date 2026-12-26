"""Compare every named assertion from two identical CSP probe runs."""
import argparse
import json
from pathlib import Path


def assertions(record):
    indexed = {}
    if not record["results"]:
        raise ValueError("Run contains no policy results")
    for mode, result in record["results"].items():
        if not result.get("done"):
            raise ValueError(f"{mode}: incomplete result: {result.get('error')}")
        if not result.get("cases"):
            raise ValueError(f"{mode}: no test cases")
        for case in result["cases"]:
            if not case.get("assertions"):
                raise ValueError(f"{mode}/{case['name']}: no assertions")
            for assertion in case["assertions"]:
                key = (mode, case["name"], assertion["name"])
                if key in indexed:
                    raise ValueError(f"Duplicate assertion: {key}")
                indexed[key] = assertion
    return indexed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    before, after = (json.loads(path.read_text()) for path in (args.before, args.after))
    for key in ("engine", "fixture_sha256", "runner_sha256", "policies", "preferences",
                "expected_deferred_check", "large_source_bytes", "timeout_seconds"):
        if before[key] != after[key]:
            raise ValueError(f"Runs differ in {key}")
    left, right = assertions(before), assertions(after)
    if left.keys() != right.keys():
        raise ValueError("Runs do not contain exactly the same named assertions")
    changed = []
    remaining = []
    case_counts = {}
    for key, original in left.items():
        current = right[key]
        if original["expected"] != current["expected"]:
            raise ValueError(f"Expectation changed: {key}")
        item = {"mode": key[0], "case": key[1], "assertion": key[2],
                "before": original, "after": current}
        counts = case_counts.setdefault(key[:2], {"mode": key[0], "case": key[1],
                                                "before_passed": 0, "after_passed": 0, "total": 0})
        counts["before_passed"] += original["passed"]
        counts["after_passed"] += current["passed"]
        counts["total"] += 1
        if original["passed"] != current["passed"]:
            changed.append(item)
        if not current["passed"]:
            remaining.append(item)
    result = {"before": str(args.before), "after": str(args.after),
              "before_binary_sha256": before["binary_sha256"],
              "after_binary_sha256": after["binary_sha256"],
              "before_tree": before["source_tree"], "after_tree": after["source_tree"],
              "fixture_sha256": before["fixture_sha256"], "assertions": len(left),
              "before_passed": sum(item["passed"] for item in left.values()),
              "after_passed": sum(item["passed"] for item in right.values()),
              "improvements": sum(item["after"]["passed"] for item in changed),
              "regressions": sum(not item["after"]["passed"] for item in changed),
              "case_counts": list(case_counts.values()),
              "changed": changed, "remaining_failures": remaining}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: value for key, value in result.items()
                      if key not in ("case_counts", "changed", "remaining_failures")}))
    return 0 if not result["regressions"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
