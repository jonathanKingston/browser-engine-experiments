"""Run the libraries' own browser tests, and Speedometer 3 as pass or fail.

  python3 servo/libraries/suites.py jquery|vue|speedometer --browser servo=PATH --browser chromium=PATH \
      --source CHECKOUT --out REPORT.json

servo/notes/library-trial.md says how to prepare each checkout.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

from driver import Browser, Failure, Gone, Quiet, REPORTER, free_port
from http.server import SimpleHTTPRequestHandler

JQUERY = ("ajax animation attributes basic callbacks core css data deferred deprecated dimensions effects event "
          "manipulation offset queue ready selector serialize support traversing tween wrap").split()
# QUnit keeps each finished test in its page. Failed assertions are listed inside.
RESULTS = """return [...document.querySelectorAll('#qunit-tests > li')].map((li) => ({
  name: li.querySelector('.module-name')?.textContent + ': ' + li.querySelector('.test-name')?.textContent,
  pass: li.classList.contains('pass'), state: li.className,
  why: [...li.querySelectorAll('.qunit-assert-list > li.fail')].map((x) => x.textContent.slice(0, 400)).slice(0, 4) }))"""


def poll(browser, script, timeout):
    """The value of script once it is true, or None after the timeout."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = browser.js(script)
        if value:
            return value
        time.sleep(0.5)
    return None


def jquery_module(make, base, module, timeout):
    browser = make()
    try:
        browser.start()
        browser.open(f"{base}/test/index.html?module={module}")
        done = poll(browser, "return !!document.querySelector('#qunit-testresult')?.textContent.includes('completed')", timeout)
        tests = {}
        for row in browser.js(RESULTS):
            tests[f"{module} | {row['name']}"] = "pass" if row["pass"] else f"fail: {row['state']}: {row['why']}"
        if not done:
            tests[f"{module} | (page)"] = "fail: did not finish: " + str(browser.text("#qunit-testresult"))[:300]
        return tests
    except (Gone, Failure) as error:
        return {f"{module} | (page)": f"fail: {type(error).__name__}: {error}"}
    finally:
        browser.stop()


def jquery(make, args):
    port = free_port()
    server = subprocess.Popen(["npx", "jtr", "serve", "-m", "test/middleware-mockserver.cjs", "-p", str(port), "-q"],
                              cwd=args.source, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT, start_new_session=True)
    try:
        deadline = time.monotonic() + 60
        while True:
            try:
                socket.create_connection(("localhost", port), 1).close()
                break
            except OSError:
                if time.monotonic() > deadline or server.poll() is not None:
                    raise SystemExit("jQuery's test server did not start")
                time.sleep(0.2)
        modules = [m for m in JQUERY if not args.only or re.search(args.only, m)]
        with ThreadPoolExecutor(args.jobs) as pool:
            tests = {}
            for part in pool.map(lambda m: jquery_module(make, f"http://localhost:{port}", m, args.timeout), modules):
                tests.update(part)
        return tests
    finally:
        os.killpg(server.pid, 15)


def vue(make, args):
    """Vitest's preview provider opens a URL and needs nothing else from the browser."""
    with tempfile.TemporaryDirectory() as temporary:
        temporary = Path(temporary)
        opener, link, report = temporary / "open.sh", temporary / "url", temporary / "report.json"
        opener.write_text(f"#!/bin/sh\nfor url; do :; done\nprintf %s \"$url\" > '{link}'\n")
        opener.chmod(0o755)
        config = args.source / "vitest.preview.config.ts"
        config.write_text("""import { mergeConfig } from 'vitest/config'
import { preview } from '@vitest/browser-preview'
import base from './vitest.config'

const project: any = base.test!.projects!.find((p: any) => p.test.name === 'e2e-browser')
export default mergeConfig(
  { ...base, test: { ...base.test, projects: undefined } },
  {
    define: project.define,
    test: { ...project.test, browser: { enabled: true, provider: preview(), headless: false, instances: [{ browser: 'chromium' }] } },
  },
)
""")
        env = {**os.environ, "BROWSER": str(opener), "CI": ""}
        vitest = subprocess.Popen(["npx", "vitest", "run", "--config", config.name, "--reporter=json", f"--outputFile={report}"],
                                  cwd=args.source, env=env, stdout=(temporary / "log").open("wb"),
                                  stderr=subprocess.STDOUT, start_new_session=True)
        browser = make()
        try:
            deadline = time.monotonic() + 60
            while not (link.exists() and link.read_text()):
                if time.monotonic() > deadline or vitest.poll() is not None:
                    raise SystemExit("Vitest did not open a page:\n" + (temporary / "log").read_text()[-3000:])
                time.sleep(0.3)
            browser.start()
            browser.open(link.read_text())
            try:
                vitest.wait(args.timeout)
            except subprocess.TimeoutExpired:
                log = (temporary / "log").read_text()[-1500:]
                return {"(page)": f"fail: did not finish: {browser.js('return document.body.innerText')[:500]} {log}"}
            tests = {}
            for file in json.loads(report.read_text())["testResults"]:
                for test in file["assertionResults"]:
                    message = " ".join(test["failureMessages"])[:500]
                    tests[f"{Path(file['name']).name} | {test['fullName']}"] = (
                        "pass" if test["status"] == "passed" else f"{'skip' if test['status'] != 'failed' else 'fail'}: {message}")
                if file["message"]:
                    tests[f"{Path(file['name']).name} | (file)"] = "fail: " + file["message"][:500]
            return tests
        except (Gone, Failure) as error:
            return {"(page)": f"fail: {type(error).__name__}: {error}"}
        finally:
            browser.stop()
            try:
                os.killpg(vitest.pid, 9)
            except ProcessLookupError:
                pass
            config.unlink()


def speedometer(make, args):
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *rest):
            super().__init__(*rest, directory=str(args.source))

        def log_message(self, *rest):
            pass

        def do_GET(self):
            path = Path(self.translate_path(self.path))
            if path.is_dir():
                path /= "index.html"
            if path.suffix != ".html" or not path.is_file():
                return super().do_GET()
            # Report errors from the suite's frame to the top page.
            script = REPORTER.replace(b"window.__errors = [];", b"window.__errors = window.top.__errors ??= [];")
            body = re.sub(rb"(<head[^>]*>|<!doctype[^>]*>)", lambda m: m[0] + script, path.read_bytes(), count=1, flags=re.I)
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = Quiet(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    source = (args.source / "resources/tests.mjs").read_text()
    names = [n for n in re.findall(r'^    name: "([^"]+)"', source, re.M) if not args.only or re.search(args.only, n)]

    def one(name):
        browser = make()
        try:
            browser.start()
            browser.open(f"http://127.0.0.1:{server.server_port}/index.html?startAutomatically=true&iterationCount=1&suites={name}")
            done = poll(browser, "return window.benchmarkClient?._hasResults ? { valid: Object.keys(benchmarkClient._metrics).length > 0 } : null", args.timeout)
            errors = [e for e in browser.js("return window.__errors ?? []") if not e.startswith("console.warn")]
            if not done:
                return f"fail: did not finish; {errors[:3]}"
            return "pass" if done["valid"] and not errors else f"fail: finished={done}; {errors[:3]}"
        except (Gone, Failure) as error:
            return f"fail: {type(error).__name__}: {error}"
        finally:
            browser.stop()

    with ThreadPoolExecutor(args.jobs) as pool:
        return dict(zip(names, pool.map(one, names)))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("suite", choices=["jquery", "vue", "speedometer"])
    parser.add_argument("--browser", action="append", required=True, metavar="NAME=PATH")
    parser.add_argument("--chromedriver", default=shutil.which("chromedriver"))
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--only", help="regular expression for jQuery modules or Speedometer suites")
    parser.add_argument("--timeout", type=int, default=90)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    args.source = args.source.resolve()
    results = {}
    for spec in args.browser:
        name, _, path = spec.partition("=")
        kind = "chromium" if name == "chromium" else "servo"
        results[name] = globals()[args.suite](lambda: Browser(kind, Path(path).resolve(), args.chromedriver), args)
        counts = [r.split(":")[0] for r in results[name].values()]
        print(name, {state: counts.count(state) for state in sorted(set(counts))})
        for test, result in results[name].items():
            if result.startswith("fail"):
                print(f"  {test}: {result[:500]}")
    if args.out:
        args.out.write_text(json.dumps(results, indent=1) + "\n")


if __name__ == "__main__":
    sys.exit(main())
