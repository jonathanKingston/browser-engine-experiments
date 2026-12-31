"""Validate this reviewed Skim edition before creating a clean Pages artifact."""
from base64 import b64encode
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

FILES = {
    "assets/favicon.svg": "2bd70dd67ad53367f2ed5f6c3baa9deca492bca8eb2f90730e902e060077ed27",
    "assets/inter-bold.woff2": "0eeb4cc7e82c29f8d0f59ff1a523acbab6ef9156e10b0b58924f10e5523edf99",
    "assets/inter.woff2": "8522966e1cbe765a6e9574b0ea4f2b9d04b33baba843fdfe455e245c26d47c37",
    "assets/mono.woff2": "67e1e8acc933323784cae48200ec4cef56cfe2236db52ced7c868ba87a0128b9",
    "assets/print.css": "e66cf764bce5f9f8551af90a5a068cb709717ab07c4ccea6fcc5356fc8b898ed",
    "assets/skim.webp": "a7141469270443f49b26ae8f50567a8ab9ea7919446cbf1488fdcc912dfcd333",
    "dashboard/dashboard.css": "cf3afeada32a55aacb4f7c955329147f23148e630a4711797f38978a73c32705",
    "dashboard/data.json": "90b99d49cdac6fa3017c2104071785c8752b0fe448e907356f38c194d6af92bd",
    "dashboard/index.html": "ff27f8e24b8ee4a2051729b8ce7e0283664602ed48bb6a1795ad99088a469aca",
    "dashboard/latest.json": "493a922fdf9731581b689343bbb2515ad69a7f9243220f688dbaa55c9f21e366",
    "dashboard/notices.txt": "c0396d1490cc44bb2ae6667c816e119316c24cec4f5bf39489e56624585be5e3",
    "index.html": "46da0f374129b0e57b6600b8e0f298c427d128ed7572676f68aebaf91e94242f"
}


def check(test, reason):
    if not test:
        raise SystemExit(reason)


def integrity(data):
    return "sha256-" + b64encode(sha256(data).digest()).decode()


def reviewed(source):
    check(source.is_dir() and not source.is_symlink(), "Expected the site directory")
    files = {}
    for path in source.rglob("*"):
        name = path.relative_to(source).as_posix()
        check(not path.is_symlink(), f"Symbolic link: {name}")
        if path.is_dir():
            check(name in {"assets", "dashboard"}, f"Unknown directory: {name}")
            continue
        check(name in FILES and path.is_file() and path.stat().st_nlink == 1, f"Unexpected file: {name}")
        data = path.read_bytes()
        check(sha256(data).hexdigest() == FILES[name], f"Review the content of {name}")
        files[name] = data
    verify(files)
    return files


def verify(files):
    check(files.keys() == FILES.keys(), "Incomplete release")

    html = files["dashboard/index.html"].decode()
    notices = files["dashboard/notices.txt"].decode()
    check("connect-src 'self';" in html and ".github.io/" not in html, "Expected a local dashboard")
    scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
    check(len(scripts) == 2 and all(integrity(s.encode()) in html for s in scripts), "Check inline script hashes")
    for name in ("data.json", "latest.json"):
        data = files["dashboard/" + name]
        check(integrity(data) in html, f"Check the integrity attribute for {name}")
        check(f"{sha256(data).hexdigest()}  {name}" in notices, f"Check source notice for {name}")
    results = json.loads(files["dashboard/data.json"])
    comparisons = json.loads(files["dashboard/latest.json"])
    check(results["updated"] in html and comparisons["checked"] in html, "Review result dates")
    check(html.count("<h1>") == 1 and "<h1>Engine progress</h1>" in html, "Review the main heading")
    check(html.count("Results as of ") == 1 and "Results updated " not in html, "Review the results timestamp")
    check("name: 'Skim'" in html and "name: 'Skim (estimate)'" in html and "Servo nightly" in html,
          "Review the comparison labels")
    check("Source run " in html and "MIT License" in notices and notices.count("SIL OPEN FONT LICENSE") >= 2,
          "Check provenance and licenses")


def render(files, data, revision, run):
    """Insert only typed metadata and digests. All report text stays in external JSON."""
    check(re.fullmatch("[0-9a-f]{40}", revision) and re.fullmatch("[1-9][0-9]*", run), "Invalid source")
    raw = files["dashboard/data.json"]
    floor = json.loads(raw)
    results = (json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n").encode()

    def instant(value):
        return datetime.strptime(value, "%d %b %Y, %H:%M UTC").strftime("%Y-%m-%dT%H:%M:00Z")

    template = files["dashboard/index.html"].decode()
    original = files["dashboard/notices.txt"].decode()
    old_ref = re.search(r"const savedRef = '([0-9a-f]{40})';", template)[1]
    old_run = re.search(r"Source run (\d+)", template)[1]
    html = template.replace(old_ref, revision).replace(old_run, run)
    html = html.replace(instant(floor["updated"]), instant(data["updated"]))
    html = html.replace(floor["updated"], data["updated"]).replace(integrity(raw), integrity(results))
    for before, after in zip(re.findall(r"<script>(.*?)</script>", template, re.S),
                             re.findall(r"<script>(.*?)</script>", html, re.S)):
        html = html.replace(integrity(before.encode()), integrity(after.encode()))
    check(f"Source run {run}" in html and revision in html and instant(data["updated"]) in html, "Wrong metadata")

    last, full = data["runs"][-1], data["complete"]
    latest = files["dashboard/latest.json"]
    project = "https://github.com/jonathanKingston/skim-engine"
    summary = [f"{name}  {row['passed']}/{row['urls']}   Firefox {row['browsers']['firefox']}/{row['urls']}"
               for name, row in full["webdriver"].items()]
    notices = f"""Skim engine progress

Results as of {data['updated']}. Source run {run}
{project}/actions/runs/{run}
{project}/tree/{revision}
{project}/blob/{revision}/servo/results/full/runs.json
{project}/blob/{revision}/servo/results/full/{last['name']}.json.xz
{project}/blob/{revision}/servo/results/reference.tsv.gz
{project}/blob/{revision}/.github/pages/README.md

Complete macOS arm64 run at stage {last['stage']} ({last['name']})
Settled dashboard  {last['passed']:,} / {data['totals']['urls']:,}
Full WPT inventory  {full['passed']:,} / {full['urls']:,}
WPT revision  {data['pins']['wpt']}
The inventory includes {data['totals']['tentative']:,} tentative URLs.
Focused and pending results do not contribute to either total.

WebDriver files with every subtest passing, excluding tentative files
{chr(10).join(summary)}

Skim results are derived locally from this reviewed revision.
The independently reviewed public browser comparison was checked on {json.loads(latest)['checked']}.
{project}/blob/{revision}/site/dashboard/latest.json
Original comparison source run {old_run}
{project}/actions/runs/{old_run}

Published SHA-256
{sha256(results).hexdigest()}  data.json
{sha256(latest).hexdigest()}  latest.json

"""
    files.update({"dashboard/data.json": results, "dashboard/index.html": html.encode(),
                  "dashboard/notices.txt": (notices + original[original.index("Dashboard code and results"):]).encode()})
    verify(files)


def package(source, target, refresh=None):
    files = reviewed(source)
    if refresh:
        import os
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import edition
        revision = edition.git("rev-parse", "HEAD")
        check(revision == os.environ["GITHUB_SHA"], "Wrong checkout")
        # Only the read-only PR job can consume its own local report, without any deployment.
        if refresh == "--check-pr":
            check(os.environ["GITHUB_EVENT_NAME"] == "pull_request", "Expected a pull request")
            report = json.loads(Path(".runs/servo-dashboard/data.json").read_bytes())
        else:
            # Normalize tuples and numeric keys exactly as in the PR's saved JSON.
            report = json.loads(json.dumps(edition.dashboard.build(), allow_nan=False))
        data = edition.prepare(report, json.loads(files["dashboard/data.json"]), revision)
        data["complete"]["saved"] = edition.git("log", "-1", "--format=%cI", "--", "servo/results/full/runs.json")
        render(files, data, revision, os.environ["GITHUB_RUN_ID"])
    target.mkdir(exist_ok=False)
    for name, data in files.items():
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    print(f"Verified {len(files)} files, {sum(map(len, files.values()))} bytes")


if __name__ == "__main__":
    check(len(sys.argv) == 2 or (len(sys.argv) == 3 and sys.argv[2] in {"--refresh", "--check-pr"}),
          "Expected TARGET [--refresh | --check-pr]")
    package(Path("site"), Path(sys.argv[1]), *sys.argv[2:])
