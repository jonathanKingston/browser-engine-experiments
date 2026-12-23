#!/usr/bin/env python3
"""Count the WPT pages behind printing, autofill, sign-in and extensions, for Servo and the other browsers.

The rows come from the newest saved full run and the reference results. Print
reference tests are in neither, because the WPT runner cannot run them in Servo.
Only the public Chrome and Firefox reports have them, so --save counts those from
the reports named in results/browsers.json.
"""
import argparse
import json
from pathlib import Path

from servo_score import RESULTS, local_runs, reference, report_rows, statuses

SAVED = RESULTS / "print-reftests.json"
SHOWN = ("chrome", "firefox", "safari", "ladybird")
GROUPS = {
    "WebDriver Print command": ("webdriver/tests/classic/print/",),
    "WebDriver BiDi print command": ("webdriver/tests/bidi/browsing_context/print/",),
    "`window.print()`": ("html/webappapis/user-prompts/print-",),
    "`@page` rules": ("css/css-page/", "css/printing/"),
    "`autocomplete` and `:autofill`": ("html/semantics/forms/the-form-element/form-autocomplete.html",
                                       "html/semantics/selectors/pseudo-classes/autofill.html"),
    "Credential management": ("credential-management/",),
    "Passkeys (WebAuthn)": ("webauthn/",),
    "Federated sign-in (FedCM)": ("fedcm/",),
    "Web extensions": ("web-extensions/",),
}


def count(groups, results, browsers):
    """Count each group's pages, and the ones that Servo and every browser pass."""
    rows = []
    for name, prefixes in groups.items():
        tests = {test for test in results if test.startswith(prefixes)}
        if not tests:
            raise ValueError(f"No tests for {name}")
        rows.append({"name": name, "urls": len(tests), "servo": sum(results[test] == "PASS" for test in tests),
                     **{product: len(tests & browsers[product]) for product in SHOWN}})
    return rows


def print_reftests(reports, inventory):
    """Count the print reference tests, the rows that only Chrome and Firefox have besides aamtests."""
    tests = [{test for test in rows.keys() - inventory if "/aamtests/" not in test} for rows in reports.values()]
    if any(found != tests[0] for found in tests):
        raise ValueError("The reports have different print tests")
    if odd := sorted(test for test in tests[0] if "print" not in test):
        raise ValueError(f"Not a print test: {odd[0]}")
    passes = [{test for test in tests[0] if rows[test] == "PASS"} for rows in reports.values()]
    return {"urls": len(tests[0]), **dict(zip(reports, map(len, passes))), "all": len(set.intersection(*passes))}


def table(rows):
    lines = ["| Tests | Pages | Servo | Chrome | Firefox | Safari | Ladybird |", "|---|---:|---:|---:|---:|---:|---:|"]
    for row in rows:
        cells = [row["name"], row["urls"], *(row.get(name, "not run") for name in ("servo", *SHOWN))]
        lines.append("| " + " | ".join(f"{cell:,}" if isinstance(cell, int) else cell for cell in cells) + " |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--save", type=Path, metavar="REPORTS",
                        help="count the print reference tests in chrome.json and firefox.json from this directory")
    args = parser.parse_args()
    inventory, browsers = reference()
    if args.save:
        reports = {product: statuses(report_rows(args.save / f"{product}.json", product))
                   for product in ("chrome", "firefox")}
        SAVED.write_text(json.dumps(print_reftests(reports, inventory.keys()), indent=2) + "\n")
    for entry, _, rows in local_runs():
        pass
    print(f"Servo at stage {entry['stage']}\n")
    print(table([{"name": "Print reference tests", **json.loads(SAVED.read_text())},
                 *count(GROUPS, {test: row[0] for test, row in rows.items()}, browsers)]))


if __name__ == "__main__":
    main()
