"""Run the library apps in Servo and Chromium and compare each step.

  python3 servo/libraries/run.py --browser servo=PATH --browser chromium=PATH [--repeat 3]
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import threading
import time

from driver import Browser, Failure, Gone, serve
from steps import STEPS

ROOT = Path(__file__).resolve().parents[2]
APPS = ("react", "react-dev", "vue", "vue-dev", "svelte", "svelte-dev", "angular", "angular-dev", "jquery")
# Messages a development build prints on purpose.
EXPECTED = ("Download the React DevTools", "Angular is running in development mode",
            "flush_sync_ignored")


def attempt(browser, base, app, step):
    library = app.replace("-dev", "")
    try:
        if browser.process is None:
            browser.start()
        browser.open(f"{base}/{app}/{step['page']}")
        if not step["page"].endswith(".html"):
            browser.until("return !!document.querySelector('#view-text')", True, timeout=10)
        step["run"](browser, library)
        errors = [e for e in browser.js("return window.__errors") if not any(m in e for m in EXPECTED)]
        return f"page error: {errors[0]}" if errors else None
    except Failure as failure:
        try:
            errors = browser.js("return window.__errors") or []
        except (Failure, Gone):
            errors = []
        return str(failure) + (f" [page errors: {errors[:3]}]" if errors else "")
    except Gone as gone:
        browser.stop()
        return f"CRASH OR HANG: {gone}"


def run_app(make, base, app, repeat, only):
    """Repeat each failure, so that a flaky step shows as 1/3 and not as a failure."""
    browser, rows = make(), []
    try:
        for step in STEPS:
            if app.replace("-dev", "") not in step["libraries"] or (only and only not in step["name"]):
                continue
            reason = attempt(browser, base, app, step)
            tries, failures = 1, int(reason is not None)
            while failures and tries < repeat:
                browser.stop()  # A fresh browser rules out state left by other steps.
                again = attempt(browser, base, app, step)
                tries, failures, reason = tries + 1, failures + (again is not None), again or reason
            rows.append({"app": app, "feature": step["feature"], "step": step["name"],
                         "tries": tries, "failures": failures, "reason": reason})
    finally:
        browser.stop()
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--browser", action="append", required=True, metavar="NAME=PATH",
                        help="chromium=PATH, or any other name for a Servo build")
    parser.add_argument("--chromedriver", default=shutil.which("chromedriver"))
    parser.add_argument("--apps", nargs="*", default=APPS, choices=APPS)
    parser.add_argument("--only", help="run the steps whose name contains this")
    parser.add_argument("--dist", type=Path, default=ROOT / ".runs/libraries")
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--jobs", type=int, default=min(3, os.cpu_count() or 1))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    base = serve(args.dist)
    results = {}
    lock = threading.Lock()
    for spec in args.browser:
        name, _, path = spec.partition("=")
        kind = "chromium" if name == "chromium" else "servo"

        def job(app):
            started = time.monotonic()
            rows = run_app(lambda: Browser(kind, Path(path).resolve(), args.chromedriver), base, app, args.repeat, args.only)
            failed = [r for r in rows if r["failures"]]
            with lock:
                print(f"{name:10} {app:12} {len(rows) - len(failed)}/{len(rows)} in {time.monotonic() - started:.0f}s", flush=True)
                shown = set()
                for row in failed:
                    reason = "same reason" if row["reason"] in shown else row["reason"][:700]
                    shown.add(row["reason"])
                    print(f"    {row['step']} ({row['failures']}/{row['tries']}): {reason}", flush=True)
            return rows

        with ThreadPoolExecutor(args.jobs) as pool:
            results[name] = [row for rows in pool.map(job, args.apps) for row in rows]
    if args.out:
        args.out.write_text(json.dumps(results, indent=1) + "\n")


if __name__ == "__main__":
    main()
