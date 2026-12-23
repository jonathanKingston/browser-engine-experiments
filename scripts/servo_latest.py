"""Count the newest public runs of each browser on the URLs behind the dashboard.

The charts keep the runs in browsers.json, at the WPT revision of our own runs.
This writes a separate latest.json, which the dashboard shows beside them.

One chart line counts the URLs that the newest builds of Chrome and Safari both
pass. It uses a saved copy, so that it only moves when --save rewrites that copy.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import gzip
import json
import lzma
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

from servo_score import PINS, RESULTS, reference, targets
from setup import ROOT


API = "https://wpt.fyi/api/runs?"
# The label on wpt.fyi and the name each vendor gives its newest build.
CHANNELS = {
    "chrome": {"stable": "stable", "experimental": "Canary"},
    "firefox": {"stable": "stable", "experimental": "Nightly"},
    "safari": {"stable": "stable", "experimental": "preview"},
    "ladybird": {"experimental": "nightly"},
    "servo": {"experimental": "nightly"},
}
NIGHTLIES = RESULTS / "nightlies.json.xz"


def fetch(url):
    with urlopen(url, timeout=60) as response:
        raw = response.read()
    # Cloud Storage may have already decompressed the response.
    return json.loads(gzip.decompress(raw) if raw.startswith(b"\x1f\x8b") else raw)


def summary_pass(row):
    """Apply the URL rule of parity.browser_pass to a row of a wpt.fyi summary."""
    passed, total = row["c"]
    return row["s"] == "P" and not total or row["s"] == "O" and 0 < total == passed


def count(summary, inventory):
    rows = {test.removeprefix("/"): row for test, row in summary.items()}
    found = inventory & rows.keys()
    return {"passed": sum(summary_pass(rows[test]) for test in found),
            "missing": len(inventory) - len(found)}


def newest(product, label):
    """Describe the newest run and fetch its summary."""
    query = {"product": product, "labels": f"{label},master", "max-count": 1}
    run = fetch(API + urlencode(query))[0]
    return {"product": product, "channel": CHANNELS[product][label],
            "version": run["browser_version"], "date": run["time_start"][:10],
            "url": f"https://wpt.fyi/results/?run_id={run['id']}"}, fetch(run["results_url"])


def build(inventory):
    """Leave out a run that cannot be read, so that the others still show."""
    def attempt(job):
        try:
            run, summary = newest(*job)
            return {**run, **count(summary, inventory)}
        except (OSError, ValueError, LookupError) as error:
            print(f"Skipped {' '.join(job)}: {error!r}", file=sys.stderr)

    jobs = [(product, label) for product, labels in CHANNELS.items() for label in labels]
    with ThreadPoolExecutor(4) as pool:
        return [run for run in pool.map(attempt, jobs) if run]


def save_nightlies(path=NIGHTLIES):
    """Keep how the URLs that both newest builds pass differ from the priority set."""
    inventory, browsers = reference()
    runs, passes = [], []
    for product in ("chrome", "safari"):
        run, summary = newest(product, "experimental")
        runs.append(run)
        passes.append({test.removeprefix("/") for test, row in summary.items() if summary_pass(row)})
    both = set(inventory).intersection(*passes)
    priority, _ = targets(browsers)
    data = {"reference": PINS["reference_sha256"], "runs": runs,
            "added": sorted(both - priority), "dropped": sorted(priority - both)}
    path.write_bytes(lzma.compress(json.dumps(data, separators=(",", ":")).encode(), preset=9))


def nightlies(priority, path=NIGHTLIES):
    """Return the saved runs and the URLs that both pass."""
    data = json.loads(lzma.decompress(path.read_bytes()))
    if data["reference"] != PINS["reference_sha256"]:
        raise ValueError("The reference results changed. Run scripts/servo_latest.py --save")
    return data["runs"], priority - set(data["dropped"]) | set(data["added"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / ".runs" / "servo-dashboard",
                        help="directory of the dashboard")
    parser.add_argument("--save", action="store_true",
                        help="rewrite the saved URLs that the newest Chrome and Safari both pass instead")
    args = parser.parse_args()
    if args.save:
        save_nightlies()
        return
    out = args.out
    runs = build(reference()[0].keys())
    if not runs:
        raise SystemExit("No public run could be read")
    out.mkdir(parents=True, exist_ok=True)
    checked = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    (out / "latest.json").write_text(json.dumps({"checked": checked, "runs": runs}, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
