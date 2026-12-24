"""Run JetStream and MotionMark in Servo and other browsers, and compare the scores.

Each sample starts a new headless browser and runs the benchmark's own page from a
local copy, served by the timing harness in servo/bench/compare. A small script in
the page reports each test as it starts and ends, so a run that hangs or crashes still
says where. Scores come from the benchmark's own code. Higher is better.

  git clone --depth 1 https://github.com/WebKit/JetStream.git .runs/ext/JetStream
  servo_benchmarks.py --suite jetstream --out FILE \\
      --browser series=PATH/STAGE-optimized --browser nightly=PATH/servoshell \\
      --browser chrome=PATH/chrome --rounds 5
  servo_benchmarks.py --summary FILE...
  servo_benchmarks.py --save FILE... --stage STAGE
  servo_benchmarks.py --table

--alone gives every test a browser of its own, which finds all the failures when the
whole page stops at the first. --only picks tests by name and --skip leaves them out.
"""
import argparse
from collections import defaultdict
from datetime import date
import json
import math
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys

from servo_pageload import machine, version
from servo_score import DATA, RESULTS
from setup import ROOT, git

sys.path.insert(0, str(DATA / "bench" / "compare"))
import perfrun  # noqa: E402

SAVED = RESULTS / "benchmarks.json"
SUITES = {
    "jetstream": {"name": "JetStream 3", "folder": "JetStream", "page": "index.html",
                  "query": "startAutomatically=true", "timeout": 1800, "alone": 180},
    "motionmark": {"name": "MotionMark", "folder": "MotionMark", "page": "MotionMark/index.html",
                   "query": "", "timeout": 900, "alone": 120},
}

# Runs after the harness script, in the benchmark's own page and not in the tests' frames.
REPORT = """
(function () {
  const params = new URLSearchParams(location.search);
  const only = params.get("__only") ? params.get("__only").split("|") : null;
  const post = window.__post;
  let current = null;
  const start = (test) => { current = test; post("start", {test}); };
  const score = (test, score, more) => post("score", Object.assign({test, score}, more));
  const fail = (error) => post("fail", {test: current, error: String(error && error.message || error).slice(0, 500)});
  const consoleError = console.error;
  console.error = function (...args) {
    if (String(args[0]).startsWith("Got unused source params")) return;
    post("log", {msg: "console.error " + args.map(String).join(" ").slice(0, 500)});
    consoleError.apply(console, args);
  };
  addEventListener("unhandledrejection", (event) => fail(event.reason));

  const list = (tests) => {
    post("tests", {tests});
    if (params.has("__list")) window.__done({});
  };

  if (params.get("__suite") === "jetstream") {
    // The driver has read its tests by now, and the load event has not started it yet.
    addEventListener("DOMContentLoaded", () => {
      const driver = window.JetStream;
      list(driver.benchmarks.map((test) => test.name));
      for (const test of driver.benchmarks) {
        const run = test.run;
        test.run = async function () {
          start(test.name);
          await run.apply(this, arguments);
          score(test.name, test.score, {parts: test.subScores(), ms: test.wallTime});
        };
      }
      const reportError = driver.reportError;
      driver.reportError = function (test, error) {
        fail(error);
        return reportError.apply(this, arguments);
      };
      const initialize = driver.initialize;
      driver.initialize = function () {
        return initialize.apply(this, arguments).catch((error) => { fail(error); throw error; });
      };
      addEventListener("JetStreamDone", () => {
        const scores = driver.benchmarks.map((test) => test.score);
        window.__done({score: geomeanScore(scores)});
      });
    });
  } else {
    const wait = setInterval(() => {
      const button = document.getElementById("start-button");
      if (!window.benchmarkController || !button || button.disabled) return;
      clearInterval(wait);
      for (const suite of Suites) if (only) suite.tests = suite.tests.filter((test) => only.includes(test.name));
      list(Suites.flatMap((suite) => suite.tests.map((test) => test.name)));
      const client = benchmarkRunnerClientClass.prototype;
      client.willRunTest = (suite, test) => start(test.name);
      const didRunTest = client.didRunTest;
      client.didRunTest = function (data) {
        didRunTest.call(this, data);
        const result = data[Strings.json.result];
        const samples = data[Strings.json.samples][Strings.json.complexity];
        score(current, result[Strings.json.score], {
          low: result[Strings.json.scoreLowerBound], high: result[Strings.json.scoreUpperBound],
          frames: samples && samples.data.length});
      };
      const options = benchmarkController.benchmarkDefaultParameters;
      const show = benchmarkController.showResults;
      benchmarkController.showResults = function () {
        const scores = this.runnerClient.scoreCalculator;
        window.__done({score: scores.score, fps: options["frame-rate"], detected: options["system-frame-rate"],
                       size: options[Strings.json.configuration], version: scores.version});
        return show.apply(this, arguments);
      };
      // The page aims for the rate it detects. Servo draws 125 frames a second on any desktop,
      // so without a shared target its score answers another question.
      if (params.get("__fps")) options["frame-rate"] = Number(params.get("__fps"));
      benchmarkController.startBenchmark();
    }, 100);
  }
})();
"""


class Handler(perfrun.Handler):
    def end_headers(self):
        # JetStream's own server sends these, which SharedArrayBuffer needs.
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Embedder-Policy", "require-corp")
        super().end_headers()


def job(suite, tests=(), fps=0):
    """Describe one page load. No tests means the benchmark's own default list."""
    info = SUITES[suite]
    query = [info["query"], f"__suite={suite}"]
    if tests:
        key, separator = ("test", ",") if suite == "jetstream" else ("__only", "|")
        query.append(key + "=" + perfrun.urllib.parse.quote(separator.join(tests)))
    if fps and suite == "motionmark":
        query.append(f"__fps={fps}")
    return {"id": suite,
            "url": f"/{suite}/{info['page']}?" + "&".join(part for part in query if part),
            "done": "done", "timeout": info["alone"] if len(tests) == 1 else info["timeout"]}


def reduce(result):
    """Keep what a sample says about each test, and name the test that ended it early."""
    tests, scores, parts, ms, errors, done = [], {}, {}, {}, [], {}
    current = None
    for event in result["events"]:
        if event["kind"] == "tests":
            tests = event["tests"]
        elif event["kind"] == "start":
            current = event["test"]
        elif event["kind"] == "score":
            scores[event["test"]] = event["score"]
            parts[event["test"]] = {key: event[key] for key in ("parts", "low", "high", "frames") if key in event}
            if "ms" in event:
                ms[event["test"]] = round(event["ms"])
            current = None
        elif event["kind"] == "fail":
            errors.append({"test": event["test"], "error": event["error"]})
        elif event["kind"] == "log" and event.get("msg", "").startswith(("ERROR", "console.error")):
            errors.append({"test": current, "error": event["msg"]})
        elif event["kind"] == "done":
            done = event["data"]
    # The harness stops waiting at a failure as well as at the end.
    status = "failed" if result["status"] == "ok" and not done else result["status"]
    sample = {"status": status, "seconds": round(result["wall_total"], 1),
              "tests": tests, "scores": scores, "detail": parts, "ms": ms, **done}
    if status != "ok":
        sample["stopped"] = current
        sample["output"] = result.get("stdout_tail", "")[-1500:]
    if errors:
        sample["errors"] = errors
    return sample


def ended(events, job):
    """A test that fails ends JetStream, so don't wait for the time limit."""
    return any(event["kind"] in ("done", "fail") for event in events)


def geomean(values):
    values = list(values)
    if not values or min(values) <= 0:
        return None
    return math.exp(statistics.fmean(map(math.log, values)))


def totals(samples):
    """The score of each round that ran and finished every test. A partial score would flatter a browser."""
    rounds = defaultdict(list)
    for sample in samples:
        rounds[sample.get("report"), sample["round"], sample["alone"]].append(
            None if sample.get("skipped") else sample.get("score"))
    return [geomean(scores) if len(scores) > 1 else scores[0] for scores in rounds.values() if all(scores)]


def spread(values):
    """Standard deviation as a share of the mean."""
    return statistics.stdev(values) / statistics.fmean(values) if len(values) > 1 else None


def summarize(records):
    """Combine the samples of one suite: each browser's score, its spread and its failures."""
    out = {}
    browsers = list(dict.fromkeys(record["browser"] for record in records))
    for browser in browsers:
        samples = [record for record in records if record["browser"] == browser]
        scores = defaultdict(list)
        failures = defaultdict(list)
        for sample in samples:
            for test, score in sample["scores"].items():
                scores[test].append(score)
            if sample["status"] != "ok" or not sample.get("score"):
                error = next((item["error"] for item in sample.get("errors", ())), sample["status"])
                failures[sample.get("stopped") or sample["test"]].append(error)
        found = totals(samples)
        out[browser] = {
            "score": statistics.median(found) if found else None,
            "runs": [round(score, 3) for score in found],
            "spread": spread(found),
            "tests": {test: {"score": statistics.median(values), "runs": len(values), "spread": spread(values)}
                      for test, values in sorted(scores.items())},
            "failures": {test: {"runs": len(errors), "error": errors[0]} for test, errors in sorted(failures.items())},
        }
    return out


def shared(summary):
    """Score every browser on the tests that all of them finished."""
    tests = set.intersection(*(set(browser["tests"]) for browser in summary.values())) if summary else set()
    return sorted(tests), {name: geomean(browser["tests"][test]["score"] for test in tests)
                           for name, browser in summary.items()}


def number(value):
    return "none" if value is None else f"{value:.1f}" if value >= 10 else f"{value:.2f}"


def percent(value):
    return "" if value is None else f"{value:.1%}"


def table(suite, summary):
    tests, common = shared(summary)
    lines = [f"| {SUITES[suite]['name']} | Score | Runs | Spread | Tests finished | Score on the {len(tests)} shared tests |",
             "|---|---:|---:|---:|---:|---:|"]
    for name, browser in summary.items():
        lines.append(f"| {name} | {number(browser['score'])} | {len(browser['runs'])} | {percent(browser['spread'])} "
                     f"| {len(browser['tests'])} | {number(common[name])} |")
    lines += ["", "| Test | " + " | ".join(summary) + " |", "|---|" + "---:|" * len(summary)]
    for test in sorted({test for browser in summary.values() for test in (*browser["tests"], *browser["failures"])}):
        cells = []
        for browser in summary.values():
            cell = number(browser["tests"][test]["score"]) if test in browser["tests"] else ""
            if test in browser["failures"]:
                cell = f"{cell} failed {browser['failures'][test]['runs']}".strip()
            cells.append(cell)
        lines.append(f"| {test} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def read(paths):
    """Group the samples of report files by suite, with the setup they must share."""
    suites = {}
    for path in paths:
        lines = [json.loads(line) for line in Path(path).read_text().splitlines()]
        setup = lines[0]
        entry = suites.setdefault(setup["suite"], {"setup": setup, "records": []})
        for key in ("source", "machine", "fps"):
            if entry["setup"].get(key) != setup.get(key):
                raise ValueError(f"{path} has another {key}")
        entry["setup"] = {**entry["setup"], "browsers": {**entry["setup"]["browsers"], **setup["browsers"]}}
        entry["records"] += [{**line, "report": str(path)} for line in lines[1:]]
    return suites


def save(paths, stage, path=SAVED):
    """Replace the saved results of each suite in these reports. The stage is the last patch in the Servo build."""
    data = json.loads(path.read_text()) if path.exists() else {}
    for suite, entry in read(paths).items():
        summary = summarize(entry["records"])
        for browser in summary.values():
            for key in ("score", "spread"):
                browser[key] = browser[key] and round(browser[key], 4)
            for test in browser["tests"].values():
                test["score"] = round(test["score"], 3)
                test["spread"] = test["spread"] and round(test["spread"], 4)
        setup = {key: value for key, value in entry["setup"].items() if key != "suite"}
        data[suite] = {"date": setup.pop("date"), "stage": stage, **setup, "results": summary}
    path.write_text(json.dumps(data, indent=1) + "\n")


def run(args):
    source = args.source or ROOT / ".runs" / "ext" / SUITES[args.suite]["folder"]
    perfrun.MOUNTS[f"/{args.suite}/"] = source
    perfrun.HARNESS += REPORT
    perfrun.Handler = Handler
    perfrun.finished = ended
    # Reading memory several times a second would disturb the scores.
    perfrun.group_rss_mb = lambda pgid: 0
    names = []
    for spec in args.browser:
        name, _, path = spec.partition("=")
        perfrun.BROWSERS[name] = perfrun.browser_path(name, path)
        if not os.access(perfrun.BROWSERS[name], os.X_OK):
            raise SystemExit(f"{name}: {perfrun.BROWSERS[name]} is not an executable")
        names.append(name)
    server = perfrun.serve(0)
    port = server.server_address[1]
    every = test_names(args.suite, names[-1], port)
    picked = [test for test in every if re.search(args.only or "", test)]
    skips = {name: skipped(args.skip, name) for name in names}
    if unknown := set().union(*skips.values()) - set(every):
        raise SystemExit(f"No test {', '.join(sorted(unknown))}")
    with args.out.open("x") as out:
        def write(record):
            out.write(json.dumps(record) + "\n")
            out.flush()

        fps = {"fps": args.fps} if args.suite == "motionmark" else {}
        write({"suite": args.suite, **fps, "date": date.today().isoformat(), "source": git(source, "rev-parse", "HEAD"),
               "machine": machine(), "browsers": {name: version(perfrun.BROWSERS[name]) for name in names}})
        for index in range(args.rounds):
            # Drift on the machine should not fall on the same browser every round.
            order = names[index % len(names):] + names[:index % len(names)]
            for name in order:
                chosen = [test for test in picked if test not in skips[name]]
                loads = [[test] for test in chosen] if args.alone else [chosen if chosen != every else []]
                for tests in loads:
                    task = job(args.suite, tests, args.fps)
                    extra = args.servo_arg if name not in ("chrome", "firefox") else []
                    result = perfrun.run_one(name, task, port, index, extra)
                    sample = {"browser": name, "round": index, "test": tests[0] if args.alone else "all",
                              "alone": args.alone, **reduce(result)}
                    if chosen != every:
                        sample["skipped"] = [test for test in every if test not in chosen]
                    write(sample)
                    last = sample.get("score") or len(sample["scores"])
                    note = "; ".join(item["error"] for item in sample.get("errors", ()))[:120]
                    print(f"#{index} {name:10} {sample['test']:32} {sample['status']:9} {sample['seconds']:7.1f}s "
                          f"{last:9.3f} {sample.get('stopped') or ''} {note}", flush=True)
    server.shutdown()


def skipped(specs, browser):
    """The tests to leave out in this browser. A plain name leaves the test out in all of them."""
    return {test for name, _, test in (spec.rpartition("=") for spec in specs) if name in ("", browser)}


def test_names(suite, browser, port):
    """Ask the benchmark's page for its default tests, without running them."""
    task = job(suite)
    task["url"] += "&__list=1"
    result = perfrun.run_one(browser, task, port, "list")
    names = reduce(result)["tests"]
    if not names:
        raise SystemExit(f"{browser} did not load the page: {result['status']} {result.get('stdout_tail', '')}")
    return names


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--suite", choices=SUITES)
    parser.add_argument("--source", type=Path, help="clone of the benchmark, by default under .runs/ext")
    parser.add_argument("--browser", action="append", default=[], metavar="NAME=PATH",
                        help="chrome, firefox or any name for a Servo build")
    parser.add_argument("--rounds", type=int, default=1)
    parser.add_argument("--fps", type=int, default=60,
                        help="frame rate MotionMark aims for; 0 leaves it to the page (default: 60)")
    parser.add_argument("--only", help="regular expression for the names of tests to run")
    parser.add_argument("--skip", action="append", default=[], metavar="[NAME=]TEST",
                        help="test to leave out, in one browser or in all")
    parser.add_argument("--alone", action="store_true", help="start a browser for every test")
    parser.add_argument("--servo-arg", action="append", default=[])
    parser.add_argument("--out", type=Path)
    parser.add_argument("--summary", nargs="+", type=Path, metavar="FILE")
    parser.add_argument("--save", nargs="+", type=Path, metavar="FILE")
    parser.add_argument("--stage", help="last patch in the timed build of the series, needed with --save")
    parser.add_argument("--table", action="store_true", help="print the saved results")
    args = parser.parse_args()
    if args.summary:
        for suite, entry in read(args.summary).items():
            print(table(suite, summarize(entry["records"])))
    elif args.save:
        if not args.stage:
            parser.error("--save needs --stage")
        save(args.save, args.stage)
    elif args.table:
        for suite, entry in json.loads(SAVED.read_text()).items():
            print(table(suite, entry["results"]))
    elif args.suite and args.browser and args.out:
        run(args)
    else:
        parser.error("name a --suite, a --browser and an --out file, or a report to read")


if __name__ == "__main__":
    main()
