"""Run JetStream, MotionMark and Speedometer in Servo and other browsers, and compare the scores.

Each sample starts a new headless browser and runs the benchmark's own page from a
local copy, served by the timing harness in servo/bench/compare. A small script in
the page reports each test as it starts and ends, so a run that hangs or crashes still
says where. Scores come from the benchmark's own code. Higher is better.

  git clone https://github.com/WebKit/JetStream.git .runs/ext/JetStream
  servo_benchmarks.py --suite jetstream --out FILE \\
      --browser series=PATH/STAGE-optimized --browser nightly=PATH/servoshell \\
      --browser chrome=PATH/chrome --rounds 5
  servo_benchmarks.py --summary FILE...
  servo_benchmarks.py --save FILE... --stage STAGE
  servo_benchmarks.py --table

--alone gives every test a browser of its own, which finds all the failures when the
whole page stops at the first. --only picks tests by name and --skip leaves them out.
--pref trial=NAME=true changes only the Servo build named trial. These control runs
stay separate from the default benchmark results. To keep their scores and per-test
times together use --trial FILE --stage STAGE --out JSON for Speedometer or JetStream.

Speedometer and JetStream can have a history with one entry for each stage, which the dashboard
charts. --history saves to it. Give the browsers the names it expects:

  git clone https://github.com/WebKit/Speedometer.git .runs/ext/speedometer
  servo_benchmarks.py --suite speedometer --rounds 5 --out FILE \\
      --browser series=PATH/STAGE-optimized --browser base=PATH/base-optimized --browser safari=webkit \\
      --browser chrome=PATH/chrome --browser firefox=PATH/firefox
  servo_benchmarks.py --history FILE... --stage STAGE

safari=webkit builds the web view in servo/bench/safari, which needs a Mac. A run starts only
on an idle machine, unless --busy is given.
"""
import argparse
from collections import defaultdict
from datetime import date
import itertools
import json
import math
import os
from pathlib import Path
import plistlib
import re
import statistics
import subprocess
import sys
import time

from servo_pageload import machine, version
from servo_safari import build as build_webkit
from servo_score import DATA, PINS, RESULTS
from setup import ROOT, git

sys.path.insert(0, str(DATA / "bench" / "compare"))
import perfrun  # noqa: E402
from perfrun import browser_prefs, pref_args  # noqa: E402

SAVED = RESULTS / "benchmarks.json"
# The benchmarks with a history. Scores from different versions of one can't share a chart.
HISTORIES = {"speedometer": RESULTS / "speedometer.json", "jetstream": RESULTS / "jetstream.json"}
SOURCES = {"speedometer": "a9ba16a2e6536c0d0aa44d3af271154d96ba12d0",
           "jetstream": "3ed0cccc7602113e29229b7aba5a8c238522c03a"}
# JetStream divides this by a time in milliseconds to get a score.
JETSTREAM_SCALE = 5000
# A run waits for the one-minute load to fall below this share of the cores.
IDLE = 0.15
SUITES = {
    "jetstream": {"name": "JetStream 3", "folder": "JetStream", "page": "index.html",
                  "query": "startAutomatically=true", "timeout": 1800, "alone": 180},
    "motionmark": {"name": "MotionMark", "folder": "MotionMark", "page": "MotionMark/index.html",
                   "query": "", "timeout": 900, "alone": 120},
    "speedometer": {"name": "Speedometer 3", "folder": "speedometer", "page": "index.html",
                    "query": "startAutomatically", "timeout": 900, "alone": 300},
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
  const suite = params.get("__suite");
  // Speedometer handles these itself.
  if (suite !== "speedometer") addEventListener("unhandledrejection", (event) => fail(event.reason));

  const list = (tests) => {
    post("tests", {tests});
    if (params.has("__list")) window.__done({});
  };

  if (suite === "jetstream") {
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
  } else if (suite === "speedometer") {
    // The timing harness reports the results. A request before each test could disturb the times,
    // so only a failure says which test it was.
    addEventListener("SpeedometerReady", async () => {
      const client = window.benchmarkClient;
      const willRunTest = client.willRunTest;
      client.willRunTest = function (suite) {
        current = suite.name;
        return willRunTest.apply(this, arguments);
      };
      const handleError = client.handleError;
      client.handleError = function (error) {
        fail(error);
        return handleError.apply(this, arguments);
      };
      if (!params.has("__list")) return;
      const {benchmarkConfigurator} = await import("./resources/benchmark-configurator.mjs");
      list(benchmarkConfigurator.suites.filter((suite) => suite.enabled).map((suite) => suite.name));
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
        key, separator = {"jetstream": ("test", ","), "speedometer": ("suites", ",")}.get(suite, ("__only", "|"))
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
        elif event["kind"] == "log" and event.get("msg", "").startswith(("ERROR", "console.error")) \
                and "Got unused search params" not in event["msg"]:
            errors.append({"test": current, "error": event["msg"]})
        elif event["kind"] == "done":
            done = event["data"]
            if "Geomean" in done:
                # Speedometer gives times, and scores only their mean. Its own rule turns a time into a score.
                ms = {name: round(value["mean"], 3) for name, value in done.items()
                      if "/" not in name and not name.startswith("Iteration-") and name not in ("Geomean", "Score")}
                scores = {name: 1000 / value for name, value in ms.items()}
                done = {"score": done["Score"]["mean"]}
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
        for key in ("source", "machine", "fps", "prefs", "servo_args", "builds"):
            if entry["setup"].get(key) != setup.get(key):
                raise ValueError(f"{path} has another {key}")
        entry["setup"] = {**entry["setup"], "browsers": {**entry["setup"]["browsers"], **setup["browsers"]}}
        entry["records"] += [{**line, "report": str(path)} for line in lines[1:]]
    return suites


def whole_run(entry, stage):
    """Keep every browser's score and times in each round so they can be compared in pairs.

    A round that failed is null. JetStream only gives scores, so its times are worked out from them.
    Unpatched Servo can't finish JetStream, so a browser may leave tests out there, and the run says which."""
    setup = entry["setup"]
    suite = setup["suite"]
    if suite not in SOURCES or setup["source"] != SOURCES[suite]:
        raise ValueError("Expected a pinned Speedometer or JetStream run")
    rounds = sorted({(record["report"], record["round"]) for record in entry["records"]})
    results = {}
    for browser in setup["browsers"]:
        found = {(record["report"], record["round"]): record for record in entry["records"]
                 if record["browser"] == browser and record["status"] == "ok"}
        if not found:
            raise ValueError(f"{browser} finished no round")
        left_out = {tuple(record.get("skipped", ())) for record in found.values()}
        if any(record["alone"] for record in found.values()) or len(left_out) > 1 or (left_out != {()} and suite != "jetstream"):
            raise ValueError("The history only has whole runs")
        times = {key: record["ms"] if suite == "speedometer" else
                 {test: round(JETSTREAM_SCALE / score, 3) for test, score in record["scores"].items()}
                 for key, record in found.items()}
        tests = sorted(set().union(*times.values()))
        if any(set(sample) != set(tests) for sample in times.values()):
            raise ValueError(f"{browser} ran different tests across rounds")
        results[browser] = {
            "scores": [found[key]["score"] and round(found[key]["score"], 3) if key in found else None for key in rounds],
            "ms": {test: [times[key][test] if key in found else None for key in rounds] for test in tests}}
        if skipped := left_out.pop():
            results[browser]["skipped"] = list(skipped)
    return {"stage": stage, "date": setup["date"], "machine": setup["machine"], "browsers": setup["browsers"],
            "results": results}


def save_trial(report, stage, path):
    """Save a comparison separately from the default score history."""
    entry, = read([report]).values()
    setup = entry["setup"]
    run = whole_run(entry, stage)
    if not {"series", "trial"} <= run["results"].keys():
        raise ValueError("Name the control series and the experimental build trial")
    tests = run["results"]["series"]["ms"].keys()
    if not tests or any(result.get("skipped") or result["ms"].keys() != tests for result in run["results"].values()):
        raise ValueError("The comparison needs every test")
    trials = {key: setup[key] for key in ("suite", "source", "prefs", "servo_args", "builds") if key in setup}
    with path.open("x") as out:
        json.dump({**trials, **run}, out, allow_nan=False)
        out.write("\n")


def add_run(entry, stage, path=None):
    """Add a run to its benchmark's history, in place of an earlier one of the same stage."""
    setup = entry["setup"]
    if setup.get("prefs") or setup.get("servo_args") or "trial" in setup["browsers"]:
        raise ValueError("Keep trials, extra preferences and flags out of the benchmark history")
    run = whole_run(entry, stage)
    suite = setup["suite"]
    path = path or HISTORIES[suite]
    history = json.loads(path.read_text())["runs"] if path.exists() else []
    names = [patch["name"] for patch in PINS["patches"]]
    runs = [old for old in history if old["stage"] != stage] + [run]
    runs.sort(key=lambda run: names.index(run["stage"]))
    # One line for each run keeps the file readable and its changes small.
    rows = ",\n".join(json.dumps(run, separators=(",", ":")) for run in runs)
    path.write_text(f'{{"source": "{SOURCES[suite]}", "runs": [\n{rows}\n]}}\n')


def save(paths, stage, path=SAVED):
    """Replace the saved results of each suite in these reports. The stage is the last patch in the Servo build."""
    data = json.loads(path.read_text()) if path.exists() else {}
    for suite, entry in read(paths).items():
        setup = entry["setup"]
        if setup.get("prefs") or setup.get("servo_args") or "trial" in setup["browsers"]:
            raise ValueError("Keep trials, extra preferences and flags out of the default results")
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


def browsers(specs, folder):
    names = []
    for spec in specs:
        name, _, path = spec.partition("=")
        if not name or not path or name in names or "@" in name:
            raise ValueError(f"Expected a unique NAME=PATH, got {spec!r}")
        if spec == "safari=webkit":
            path = build_webkit(folder)
        binary = perfrun.browser_path(name, path)
        if not binary.is_file() or not os.access(binary, os.X_OK):
            raise ValueError(f"{name}: {binary} is not an executable")
        perfrun.BROWSERS[name] = binary
        names.append(name)
    return names


def build_names(names):
    """The version string is often identical for different stages and compiler profiles."""
    return {name: perfrun.BROWSERS[name].name for name in names if name not in perfrun.OTHERS}


def run(args):
    source = args.source or ROOT / ".runs" / "ext" / SUITES[args.suite]["folder"]
    perfrun.MOUNTS[f"/{args.suite}/"] = source
    perfrun.HARNESS += REPORT
    if args.suite != "speedometer":
        perfrun.Handler = Handler
    perfrun.finished = ended
    # Reading memory several times a second would disturb the scores.
    perfrun.group_rss_mb = lambda pgid: 0
    if args.suite in SOURCES and git(source, "rev-parse", "HEAD") != SOURCES[args.suite]:
        raise SystemExit(f"Check out {SOURCES[args.suite]} in {source}")
    names = browsers(args.browser, args.out.resolve().parent)
    prefs = browser_prefs(args.pref, names)
    server = perfrun.serve(0)
    port = server.server_address[1]
    every = test_names(args.suite, names[-1], port)
    picked = [test for test in every if re.search(args.only or "", test)]
    skips = {name: skipped(args.skip, name) for name in names}
    if unknown := set().union(*skips.values()) - set(every):
        raise SystemExit(f"No test {', '.join(sorted(unknown))}")
    if not picked:
        raise ValueError("No test matches --only")
    with args.out.open("x") as out:
        def write(record):
            out.write(json.dumps(record) + "\n")
            out.flush()

        fps = {"fps": args.fps} if args.suite == "motionmark" else {}
        write({"suite": args.suite, **fps, **({"prefs": prefs} if prefs else {}),
               **({"builds": build_names(names)} if "trial" in names else {}),
               **({"servo_args": args.servo_arg} if args.servo_arg else {}),
               "date": date.today().isoformat(), "source": git(source, "rev-parse", "HEAD"),
               "machine": machine(), "browsers": {name: browser_version(name) for name in names}})
        for index in range(args.rounds):
            # Drift on the machine should not fall on the same browser every round.
            order = names[index % len(names):] + names[:index % len(names)]
            for name in order:
                if not args.busy:
                    wait_until_idle()
                chosen = [test for test in picked if test not in skips[name]]
                loads = [[test] for test in chosen] if args.alone else [chosen if chosen != every else []]
                for tests in loads:
                    task = job(args.suite, tests, args.fps)
                    extra = args.servo_arg + pref_args(prefs, name) if name not in perfrun.OTHERS else []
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


def browser_version(name):
    if name != "safari":
        return version(perfrun.BROWSERS[name])
    # The web view runs the system's WebKit, which comes with this Safari.
    with open("/Applications/Safari.app/Contents/Info.plist", "rb") as file:
        return "Safari " + plistlib.load(file)["CFBundleShortVersionString"]


def wait_until_idle(limit=1800):
    """Other work on the machine makes every browser slower, and not evenly."""
    most = max(1, IDLE * os.cpu_count())
    for waited in itertools.count(step=15):
        load = os.getloadavg()[0]
        if load < most:
            return
        if waited >= limit:
            raise SystemExit(f"The machine is still busy after {limit // 60} minutes, with a load of {load:.1f}")
        if not waited:
            print(f"Waiting for other work to finish. The load is {load:.1f}.", flush=True)
        time.sleep(15)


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
                        help="chrome, firefox, safari=webkit or any name for a Servo build")
    parser.add_argument("--rounds", type=int, default=1)
    parser.add_argument("--fps", type=int, default=60,
                        help="frame rate MotionMark aims for; 0 leaves it to the page (default: 60)")
    parser.add_argument("--only", help="regular expression for the names of tests to run")
    parser.add_argument("--skip", action="append", default=[], metavar="[NAME=]TEST",
                        help="test to leave out, in one browser or in all")
    parser.add_argument("--alone", action="store_true", help="start a browser for every test")
    parser.add_argument("--busy", action="store_true", help="don't wait for other work on the machine to finish")
    parser.add_argument("--servo-arg", action="append", default=[])
    parser.add_argument("--pref", action="append", default=[], metavar="BROWSER=KEY=VALUE",
                        help="override a preference in just one named Servo build")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--trial", type=Path, metavar="FILE", help="write a whole-run experiment to --out")
    parser.add_argument("--summary", nargs="+", type=Path, metavar="FILE")
    parser.add_argument("--save", nargs="+", type=Path, metavar="FILE")
    parser.add_argument("--history", nargs="+", type=Path, metavar="FILE", help="save to the benchmark's history")
    parser.add_argument("--stage", help="last patch in the timed build of the series, needed with --save and --history")
    parser.add_argument("--table", action="store_true", help="print the saved results")
    args = parser.parse_args()
    if args.trial:
        if not args.out or not args.stage:
            parser.error("--trial needs --out and --stage")
        try:
            save_trial(args.trial, args.stage, args.out)
        except ValueError as error:
            parser.error(str(error))
    elif args.summary:
        for suite, entry in read(args.summary).items():
            print(table(suite, summarize(entry["records"])))
    elif args.save or args.history:
        if not args.stage:
            parser.error("--save and --history need --stage")
        if args.save:
            save(args.save, args.stage)
        for entry in read(args.history or ()).values():
            add_run(entry, args.stage)
    elif args.table:
        for suite, entry in json.loads(SAVED.read_text()).items():
            print(table(suite, entry["results"]))
    elif args.suite and args.browser and args.out:
        try:
            run(args)
        except ValueError as error:
            parser.error(str(error))
    else:
        parser.error("name a --suite, a --browser and an --out file, or a report to read")


if __name__ == "__main__":
    main()
