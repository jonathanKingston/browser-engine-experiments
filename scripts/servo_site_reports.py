"""Count new upstream Servo issues about a public site that breaks.

--fetch lists the issues opened in a range of days. No label marks these reports
reliably, so a person reads each issue that may name a site and records the answer:

    python3 scripts/servo_site_reports.py --fetch 2026-10-01 2026-12-22
    python3 scripts/servo_site_reports.py --report 51028=secureblue.dev --other 50997

A report names a public site, app or demo that looks wrong, fails, crashes or is slow.
Test suites, specifications, pages written to show one bug, and complaints about
servoshell's own interface do not count. An issue whose site is only in its text can be
missed by --fetch. Add it with --report.
"""
import argparse
from collections import Counter
from datetime import date, timedelta
import json
import re
import subprocess

from servo_score import RESULTS

SAVED = RESULTS / "site-reports.json"
REPOSITORY = "servo/servo"
LABEL = "C-triggered-by-web-page"
URL = re.compile(r"https?://([^/\s)<>\]\"'`]+)", re.I)
DOMAIN = re.compile(r"\b(?:[a-z0-9-]+\.)+(?:com|org|net|io|dev|co|app|gov|edu|eu|me|de|fr|uk|dk|es|ch|nl|jp|au|ca)\b")
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)|<img[^>]*>")
# Hosts that issues link for reference, and test suites. A site report rarely needs one.
REFERENCE = re.compile(
    r"(^|\.)(github\.com|github\.io|githubusercontent\.com|gh\.io|whatwg\.org|w3\.org|csswg\.org|searchfox\.org|"
    r"web-platform\.test|servo\.org|docs\.rs|mozilla\.org|zulipchat\.com|chromium\.org|wpt\.live|wpt\.fyi|unicode\.org|"
    r"rust-lang\.org|ietf\.org|gtk\.org|crates\.io|webkit\.org|khronos\.org|example\.(com|org)|slack\.com|goo\.gle|"
    r"tc39\.es|stackoverflow\.com|caniuse\.com|codepen\.io|jsfiddle\.net|jsbin\.com|browseraudit\.com|"
    r"browserbench\.org|apple\.com|microsoft\.com)$|^[\d.]+$|^[^.]*$")


def sites(title, body):
    """Find the hosts an issue names, without the ones that are only references."""
    found = URL.findall(IMAGE.sub("", f"{title} {body or ''}")) + DOMAIN.findall(title.lower())
    hosts = {host.lower().split(":")[0].strip(".").removeprefix("www.") for host in found}
    return sorted(host for host in hosts if not REFERENCE.search(host))


def update(saved, issues, first, last):
    """Refresh the reports, and queue the issues that nobody has read yet."""
    known = saved["reports"]
    other = set(saved["other"])
    reports, unread = {}, {}
    for issue in issues:
        number = str(issue["number"])
        if number in known:
            reports[number] = {"site": known[number]["site"], "created": issue["created_at"][:10],
                               "open": issue["state"] == "open"}
        elif issue["number"] not in other and (hosts := sites(issue["title"], issue["body"])):
            unread[number] = {"title": issue["title"], "hosts": hosts}
    people = Counter(issue["user"] for issue in issues if str(issue["number"]) in reports)
    numbers = {issue["number"] for issue in issues}
    return {"first": first, "last": last, "issues": len(issues),
            "labeled": sum(LABEL in issue["labels"] for issue in issues),
            "reporters": len(people), "most_by_one": max(people.values(), default=0),
            "reports": dict(sorted(reports.items(), key=lambda item: int(item[0]))),
            "other": sorted(other & numbers), "unread": unread}


def answer(saved, reports, other):
    """Record what a reader decided. The next --fetch fills in the dates of the new reports."""
    for number, site in reports.items():
        saved["reports"].setdefault(number, {})["site"] = site
        saved["unread"].pop(number, None)
    for number in other:
        saved["reports"].pop(str(number), None)
        saved["unread"].pop(str(number), None)
    saved["other"] = sorted(set(saved["other"]) - {int(number) for number in reports} | set(other))


def rate(saved):
    """Give the reports per week over the range, and by month."""
    days = (date.fromisoformat(saved["last"]) - date.fromisoformat(saved["first"])).days + 1
    reports = saved["reports"].values()
    return {"reports": len(reports), "open": sum(row["open"] for row in reports),
            "weekly": len(reports) * 7 / days, "months": dict(Counter(sorted(row["created"][:7] for row in reports)))}


def search(first, last):
    command = ["gh", "api", "-X", "GET", "search/issues", "-f", f"q=repo:{REPOSITORY} is:issue created:{first}..{last}",
               "-f", "sort=created", "-f", "order=asc", "-f", "per_page=100", "--jq",
               "{total: .total_count, incomplete: .incomplete_results, items: [.items[] | {number, title, body, state,"
               " created_at, user: .user.login, labels: [.labels[].name]}]}"]
    found = []
    # A search returns at most 1,000 issues.
    for page in range(1, 11):
        data = json.loads(subprocess.run([*command, "-f", f"page={page}"], capture_output=True, check=True).stdout)
        found += data["items"]
        if data["incomplete"]:
            raise ValueError(f"GitHub cut short the search for {first} to {last}")
        if len(found) >= data["total"]:
            return found
    raise ValueError(f"More than 1,000 issues from {first} to {last}")


def fetch(first, last):
    """Search four weeks at a time, to stay below the limit of a search."""
    issues = {}
    start, end = date.fromisoformat(first), date.fromisoformat(last)
    while start <= end:
        stop = min(start + timedelta(27), end)
        issues.update({issue["number"]: issue for issue in search(start, stop)})
        start = stop + timedelta(1)
    return list(issues.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fetch", nargs=2, metavar=("FIRST", "LAST"), help="read the issues opened on these days")
    parser.add_argument("--report", nargs="+", default=[], metavar="NUMBER=SITE", help="these issues are site reports")
    parser.add_argument("--other", nargs="+", type=int, default=[], metavar="NUMBER", help="these issues are not")
    args = parser.parse_args()
    saved = json.loads(SAVED.read_text()) if SAVED.exists() else {"reports": {}, "other": [], "unread": {}}
    answer(saved, dict(item.split("=", 1) for item in args.report), args.other)
    if args.fetch:
        saved = update(saved, fetch(*args.fetch), *args.fetch)
    SAVED.write_text(json.dumps(saved, indent=1) + "\n")
    for number, row in saved["unread"].items():
        print(f"Read #{number}: {row['title']} ({', '.join(row['hosts'])})")
    if waiting := [number for number, row in saved["reports"].items() if "created" not in row]:
        print("Run --fetch again to date", ", ".join(waiting))
    elif "first" in saved:
        found = rate(saved)
        print(f"{found['reports']} site reports in {saved['issues']} issues, {saved['first']} to {saved['last']}: "
              f"{found['weekly']:.1f} a week, {found['open']} still open, from {saved['reporters']} people")
        print(", ".join(f"{month} {count}" for month, count in found["months"].items()))


if __name__ == "__main__":
    main()
