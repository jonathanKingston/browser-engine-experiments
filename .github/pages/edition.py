"""Derive the public Skim edition from reviewed, local evidence. Never read a workflow artifact."""
from datetime import date, datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import servo_dashboard as dashboard
from servo_dashboard import (MAJOR, PINS, RESULTS, servo_benchmarks, servo_extra_results,
                             servo_libraries, servo_screenreader, servo_sites)
from compare import outcomes
from servo_score import machine, run_name

PROJECT = "https://github.com/jonathanKingston/skim-engine"
# This one historical pair predates binary metadata. See servo/notes/screen-readers.md.
ORIGINAL_ATSPI = "93080ac8d87260cb02924da7ad834e3e5a5ec09da05a0c367b6a11a2b4651425"
STAGES = dashboard.stages()
STAMP = "%d %b %Y, %H:%M UTC"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def previous(path):
    """Use the previous version on main even if this push only changed the site."""
    name = str(path.relative_to(ROOT))
    commits = git("log", "--first-parent", "-2", "--format=%H", "--", name).splitlines()
    if len(commits) == 2:
        return json.loads(git("show", f"{commits[1]}:{name}"))


def stage(row):
    n = STAGES[row["stage"]]
    require(n > 0 and row.get("number", n) == n, "Wrong measured stage")
    return n


def check_run(row, floor, old=None):
    """Compare chronology and identity, never require the new score to be higher."""
    require(row.get("status", "ok") == "ok" and row.get("complete", True) is True,
            "Unsuccessful or incomplete measurement")
    day = date.fromisoformat(row["date"])
    require(day <= datetime.now(timezone.utc).date(), "Future measurement")
    for before in (floor, old):
        if before:
            require(stage(row) >= stage(before) and day >= date.fromisoformat(before["date"]),
                    "Older stage or measurement date")
    return stage(row)


def label(row, platform, current):
    n = stage(row)
    state = "Current" if n == current else "Older"
    return " · ".join(filter(None, [state, f"stage {n}", platform, row.get("date")]))


def full_run(data, floor, ledger, old):
    last, total, full = data["runs"][-1], data["totals"], data["complete"]
    require(full["report_sha256"] == ledger[-1]["sha256"], "Mixed full reports")
    require(not old or ledger[:len(old)] == old, "Full run history must be append-only")
    require([r["name"] for r in data["runs"]] == [run_name(r) for r in ledger] and
            last["stage"] == stage(ledger[-1]) <= data["patches"] and
            last["stage"] >= floor["runs"][-1]["stage"], "Wrong or older full run")
    require(data["pins"]["wpt"] == floor["pins"]["wpt"] == PINS["wpt"] and
            machine(data["platform"]) == machine(floor["platform"]) and
            (total["urls"], total["tentative"]) == (floor["totals"]["urls"], floor["totals"]["tentative"]),
            "Review a change of WPT population or platform separately")
    require(full["urls"] == total["urls"] + total["tentative"] and 0 <= last["passed"] <= total["urls"] and
            0 <= full["passed"] - last["passed"] <= total["tentative"], "Invalid inventory totals")
    rows = full["webdriver"]
    require(set(rows) == {"classic", "bidi", "interop"}, "Missing WebDriver suite")
    combined = next(c for g in data["readiness"] for c in g["checks"] if c["name"] == "WebDriver")
    for key in ("passed", "urls", *MAJOR):
        def count(item):
            return item["browsers"][key] if key in MAJOR else item[key]

        require(sum(map(count, rows.values())) == count(combined) and
                all(0 <= count(row) <= row["urls"] and row["urls"] > 0 for row in rows.values()),
                "WebDriver breakdown differs from the full run")


def bidi_trial(path=ROOT / "servo/pending/wdbidiwindowrealms/focused.json.gz"):
    """Both endpoints include pending patches. Keep the pair outside full-run counts."""
    stage = {"name": "wdbidiwindowrealms",
             "focused_sha256": "80d29bdeab8ab2aac5a80dcf48e7b2f138cb7955fa868d99639164fc59a44407"}
    inventory, _ = dashboard.reference()
    before, after = dashboard.load_pair("wdfocusorder", stage, inventory, path)

    def counts(prefix, assertions):
        def selected(rows):
            return {key: status for url, row in rows.items() if url.startswith(prefix)
                    for key, status in outcomes(url, row) if bool(key[2]) == assertions}

        left, right = selected(before), selected(after)
        require(left and left.keys() == right.keys(), "Unmatched WebDriver selection")
        a = {key for key in left if left[key] == "PASS"}
        b = {key for key in right if right[key] == "PASS"}
        return {"before": len(a), "after": len(b), "total": len(left), "lost": len(a - b)}

    bidi = "webdriver/tests/bidi/"
    classic = "webdriver/tests/classic/"
    require(all(url.startswith((bidi, classic)) for url in before), "Unexpected WebDriver suite")
    require(all(before[url] == after[url] for url in before if url.startswith(classic)),
            "Classic control changed")
    return {"date": "2027-01-01", "files": counts(bidi, False), "assertions": counts(bidi, True),
            "classic": counts(classic, True)}


def layout_trial(path=RESULTS / "batches/layout-3213.json.gz"):
    """Summarize the one matched pair, independently of estimates and full runs."""
    stage = {"name": "combined3213",
             "focused_sha256": "7d01d4e0678709c984d377ba2f8c55645066e7133fb3b3bc03fd223ced793cab"}
    inventory, _ = dashboard.reference()
    before, after = dashboard.load_pair("texsuboffset", stage, inventory, path)
    delta = dashboard.transitions(before, after, set())
    return {"date": "2026-12-31", "urls": len(before),
            "before": sum(row[0] == "PASS" for row in before.values()),
            "after": sum(row[0] == "PASS" for row in after.values()),
            "gains": delta["url+"], "losses": delta["url-"],
            "sub_gains": delta["sub+"], "sub_losses": delta["sub-"]}


def table_trial(path=ROOT / "servo/bench/compare/keptrowboxes/mac-3213.json"):
    """Keep this one reviewed experiment separate from speed scores and full runs."""
    saved = path.read_bytes()
    require(sha256(saved).hexdigest() == "b5e2ef05fe36ee2155bef8f24cb220784bdc2260e6a3dfc3da2a26f79d74a24f",
            "Unexpected table trial hash")
    return json.loads(saved)


def native(path, old):
    """Require complete AT-SPI fixtures, one binary, both modes and a Chrome control."""
    servo_screenreader.check(path)
    raw = path.read_bytes()
    saved = json.loads(raw)
    on, off, chrome = (saved[k] for k in ("series", "series-default", "chrome"))
    require(on["prefs"] == ["accessibility_enabled=true"] and off["prefs"] == chrome["prefs"] == [] and
            on["browser"] == off["browser"] and on["date"] == off["date"] and
            on["total"] == off["total"] == chrome["total"] == 155 and len(on["failed"]) == 10,
            "Mismatched AT-SPI modes or population")
    if sha256(raw).hexdigest() == ORIGINAL_ATSPI:
        on.update(stage="svgcsstransform", platform="Linux")
    else:
        require(on["platform"].startswith("Linux ") and re.fullmatch("[a-f0-9]{64}", on["sha256"]) and
                all(on[k] == off[k] for k in ("stage", "platform", "sha256")) and
                on["browser"].startswith("Servo ") and on["browser"].endswith(PINS["servo"][:9]) and
                all(r.get("status", "ok") == "ok" and r.get("complete", True) is True for r in (off, chrome)),
                "Expected a complete AT-SPI pair from the same Linux binary")
    before = (old or {}).get("series", {})
    check_run(on, {"stage": "svgcsstransform", "date": "2026-12-23"}, before if "stage" in before else None)
    return {"date": on["date"], "platform": on["platform"], "stage": on["stage"],
            "default": off["passed"], "enabled": on["passed"], "total": on["total"],
            "chrome": chrome["passed"], "control_date": chrome["date"]}


def benchmark(key, saved, floor, old):
    run = saved["runs"][-1]
    require(saved["source"] == servo_benchmarks.SOURCES[key], "Different benchmark version")
    before = old["runs"][-1] if old else None
    check_run(run, floor, before)
    require(run["machine"] == floor["machine"], "Review a different machine separately")
    results = run["results"]
    needed = {"series", *MAJOR} | ({"base"} if key == "speedometer" else set())
    require(needed <= results.keys() == run["browsers"].keys(), "Missing benchmark browser")
    names = set(results["series"]["ms"])
    rounds = len(results["series"]["scores"])
    require(rounds >= floor["series"]["rounds"] and names and
            (not before or names == set(before["results"]["series"]["ms"])), "Different benchmark population")
    for result in results.values():
        require(set(result["ms"]) == names, "Incomplete benchmark suites")
        for values in (result["scores"], *result["ms"].values()):
            require(len(values) == rounds and all(type(v) in (int, float) and math.isfinite(v) and v > 0
                                                 for v in values), "Missing or failed benchmark round")
    return run


def libraries(lib, floor, old):
    build, apps = lib["build"], lib["apps"]
    number = check_run(build, floor["build"], (old or {}).get("build"))
    require(build.keys() == floor["build"].keys() and build["trees"] == PINS["patches"][number - 1]["trees"] and
            build["platform"] == floor["build"]["platform"] and
            [(a["name"], a["total"]) for a in apps] == [(a["name"], a["total"]) for a in floor["apps"]] and
            all(a["missing"] == 0 and a["passed"] + len(a["failed"]) + len(a["flaky"]) == a["total"]
                for a in apps), "Incomplete or mismatched library run")
    return build, apps


def sites(sample, floor, old):
    check_run(sample, floor, old)
    servo_sites.check(sample)
    require(sample["platform"] == floor["platform"] and sample["limit"] == floor["limit"] and
            sample["browsers"].keys() == floor["browsers"].keys() and
            [r["url"] for r in sample["sites"]] == [r["url"] for r in floor["sites"]] and
            sample["counts"] == servo_sites.counts(sample) and sample["counts"]["reference"] > 0,
            "Different or unusable real-site sample")
    # Publish only display fields. Never forward recording bytes, diagnostics, host or error strings.
    rows = []
    for row in sample["sites"]:
        record = row["recorded"]
        require(record.keys() <= {"status", "answers", "error"} and
                (record["status"] is None or type(record["status"]) is int), "Unexpected recording data")
        visits = {}
        for browser, v in row["visits"].items():
            require(v.keys() <= {"status", "shown", "text", "ms", "elements", "height", "host",
                                 "signature", "error"} and type(v.get("text", 0)) is int and
                    v.get("text", 0) >= 0 and type(v["shown"]) is bool, "Unexpected visit data")
            visits[browser] = {k: v[k] for k in ("status", "shown", "text") if k in v}
        rows.append({"url": row["url"], "recorded": {"status": record["status"], "error": bool(record.get("error"))},
                     "visits": visits, "reached": row["reached"]})
    return {**{k: sample[k] for k in ("date", "stage", "number", "platform", "limit", "counts")},
            "browsers": dict.fromkeys(sample["browsers"]), "sites": rows}


def public_fields(obj):
    if isinstance(obj, list):
        for item in obj:
            public_fields(item)
    elif isinstance(obj, dict):
        for key, item in obj.items():
            require(key.lower() not in {"html", "recording", "raw", "authorization", "password", "cookie",
                                        "token", "secret", "private", "__proto__"}, "Unexpected report field")
            if isinstance(item, str) and (key in {"link", "file"} or item.startswith("https://")):
                url = urlsplit(item)
                require(url.scheme == "https" and url.hostname and not url.username and not url.password,
                        "Invalid public link")
            public_fields(item)
    elif isinstance(obj, str):
        require(not re.search(r"(?i)^\s*(?:javascript|file):|^\s*data:\S|/(?:Users|home|workspace|private|tmp)/|"
                              r"</(?:script|html)>|<script\s+src=|<!doctype html|-----BEGIN .*PRIVATE KEY|github_pat_",
                              obj), "Unsafe text in report")


def prepare(data, floor, revision, prior=previous):
    """Keep the renderer's results. Add the provenance that belongs to each individual check."""
    require(re.fullmatch("[0-9a-f]{40}", revision), "Invalid source revision")
    require(data.keys() == floor.keys() | {"complete"}, "Unexpected public report fields")
    require(datetime.strptime(data["updated"], STAMP) >= datetime.strptime(floor["updated"], STAMP),
            "Report predates reviewed edition")
    ledger = RESULTS / "full/runs.json"
    full_run(data, floor, json.loads(ledger.read_bytes()), prior(ledger))
    current = data["patches"]
    require(current == len(PINS["patches"]), "Patch list differs from pins")
    checks = {c["name"]: c for g in data["readiness"] for c in g["checks"]}
    baseline = {c["name"]: c for g in floor["readiness"] for c in g["checks"]}
    definitions = {c["name"]: c for g in json.loads(dashboard.READINESS.read_bytes()) for c in g["checks"]}
    require(checks.keys() == baseline.keys() == definitions.keys(), "Review a changed checklist")
    for name, check in checks.items():
        definition = definitions[name]
        for key in ("followup_validations", "validation_blockers", "candidates"):
            check.pop(key, None)
        for key in ("urls", "score", "count", "seconds", "value"):
            if key in baseline[name]:
                require(check.get(key) is not None, "Missing measurement for " + name)
        if "urls" in check:
            if name not in {"Sample of top sites", "Interop focus areas", "Baseline features"}:
                require(check["urls"] == baseline[name]["urls"], "Review changed population for " + name)
            require(type(check["urls"]) is int and check["urls"] > 0 and
                    all(type(n) is int and 0 <= n <= check["urls"]
                        for n in (check["passed"], *check.get("browsers", {}).values())), "Invalid count for " + name)
        if definition.get("directories") or definition.get("measure") in {
                "priority", "interop", "acid3", "acid_rendering", "crashes", "timeouts", "baseline"}:
            check["stamp"] = f"Full WPT · stage {data['runs'][-1]['stage']}"
        elif name in ("Fuzzing", "Downloads"):
            check["stamp"] = "Historical · manual report"
        elif check.get("historical"):
            check["stamp"] = "Historical · see report"

    def record(name, row, platform, source):
        checks[name].update(stamp=label(row, platform, current), link=f"{PROJECT}/blob/{revision}/servo/{source}")
        return checks[name]

    sample = sites(data["sites"], floor["sites"], prior(servo_sites.SAVED))
    data["sites"] = sample
    for name in ("Sample of top sites", "Crashes and hangs on real sites"):
        record(name, sample, sample["platform"], "results/sites.json")
    counts = sample["counts"]
    require(checks["Sample of top sites"]["passed"] == counts["browsers"]["servo"]["shown"] and
            checks["Sample of top sites"]["urls"] == counts["reference"] and
            checks["Crashes and hangs on real sites"]["count"] == counts["browsers"]["servo"]["stuck"],
            "Site counts disagree")

    build, apps = libraries(data["libraries"], floor["libraries"], prior(servo_libraries.SAVED))
    row = record("Current libraries", build, build["platform"], "libraries/series.json")
    row.update(value=f"{sum(a['passed'] for a in apps)}/{sum(a['total'] for a in apps)}",
               note="Steps passing on the first try across the five production library apps. Retries are listed below.")

    at = native(servo_screenreader.SAVED, prior(servo_screenreader.SAVED))
    row = record("Screen readers", at, at["platform"], "results/screenreader.json")
    require((row["passed"], row["urls"], row["browsers"]["chrome"]) == (at["enabled"], at["total"], at["chrome"]),
            "Wrong native count")
    row.update(default=at["default"], enabled=at["enabled"],
               note=f"Linux AT-SPI checks on ten pages. Chrome control from {at['control_date']}. "
                    "Listening with a screen reader remains unmeasured.")
    parts = {r["name"]: f"{r['latest']}/{r['urls']}" for r in data["tops"]}
    checks["Accessibility tests"]["note"] = (
        f"Settled WPT with test preferences. Core-AAM {parts['core-aam']}, HTML-AAM {parts['html-aam']}. "
        "Native platform checks and focused experiments are separate.")
    checks["Interop focus areas"]["note"] = "Whole pages in every year’s areas. Official Interop scores use assertions."
    checks["Acid2 and Acid3 rendering"]["note"] = "Two page screenshots compared with reference pictures."

    for key, path in servo_benchmarks.HISTORIES.items():
        def latest(source):
            return next(s["runs"][-1] for s in source["speed"] if s["key"] == key)

        run = benchmark(key, json.loads(path.read_bytes()), latest(floor), prior(path))
        title = {"speedometer": "Speedometer", "jetstream": "JetStream"}[key]
        row = record(title, run, run["machine"]["arch"], "results/" + path.name)
        require(row["score"] == latest(data)["series"]["score"] == statistics.median(run["results"]["series"]["scores"])
                and latest(data)["stage"] == run["stage"], "Benchmark score or stage mismatch")
    path = servo_benchmarks.SAVED
    motion = json.loads(path.read_bytes())["motionmark"]
    tests = motion["results"]["series"]
    require(motion["source"] == "cb20f44c86a472c7df4188e4708146a0a70db81e" and
            len(set(tests["tests"]) | set(tests["failures"])) == baseline["MotionMark"]["urls"] and
            "score" not in checks["MotionMark"], "MotionMark is a completion check only")
    check_run(motion, {"stage": "svgcsstransform", "date": "2026-12-24"}, (prior(path) or {}).get("motionmark"))
    record("MotionMark", motion, motion["machine"]["arch"], "results/benchmarks.json").update(
        note="Tests that ran to completion. This is a coverage measure, with no performance score.")
    for key, name in (("pageload", "Page load on recorded sites"), ("footprint", "Memory, start-up and size")):
        report = json.loads((RESULTS / key / "run.json").read_bytes())
        record(name, {**report["servo"], "date": report["date"]}, report["machine"]["arch"], f"results/{key}/run.json")
    for key, name in (("privacy", "Privacy protections"), ("tls", "TLS and certificates")):
        report = json.loads((RESULTS / (key + ".json")).read_bytes())
        record(name, report, report["platform"], f"results/{key}.json")
    gpu = servo_extra_results.load(RESULTS / "extra/webgpu.tsv.gz")
    require(len({r["url"] for r in gpu}) == len(gpu) == 282 and
            all(len(servo_extra_results.parse(r["querytransition"])) == 2 for r in gpu), "Partial WebGPU sample")
    passed = sum(servo_extra_results.verdict(r["querytransition"]) == "pass" for r in gpu)
    checks["WebGPU conformance"].update(value=f"Sample {passed}/{len(gpu)}", stamp="Historical · stage 1143",
                                       note="Linux software rendering. A sampled variant must pass both runs.")

    # Older formats often have a build but no test date. Do not infer a date from publication.
    checks["Media with real codecs"].update(stamp=label(data["media"], data["media"]["os"], current),
                                            note="GStreamer coverage on the recorded media subset.")
    checks["WebGL conformance"]["stamp"] = label(data["webgl"], "software", current)
    wide = dashboard.servo_modes.load()["wide"]
    checks["Multiprocess mode"]["stamp"] = label(wide, wide["os"], current)
    for name, folder in (("Flaky results", "flaky"), ("Sandbox and site isolation", "isolation")):
        saved = [json.loads(p.read_bytes()) for p in (RESULTS / folder).glob("*.json")]
        build = max((row["build"] for row in saved if row["build"] in STAGES), key=STAGES.get)
        checks[name]["stamp"] = label({"stage": build}, None, current)
    tools = json.loads((RESULTS / "devtools.json").read_bytes())
    build = max(STAGES.keys() & tools["browsers"].keys(), key=STAGES.get)
    checks["Developer tools"]["stamp"] = label({"stage": build}, None, current)
    advisories = json.loads((RESULTS / "advisories.json").read_bytes())
    checks["Advisories in dependencies"]["stamp"] = label(advisories, "dependency audit", current)
    reports = json.loads((RESULTS / "site-reports.json").read_bytes())
    checks["Reports of broken sites"]["stamp"] = "Upstream through " + reports["last"]
    releases = json.loads((RESULTS / "releases.json").read_bytes())
    checks["Release channels and updates"]["stamp"] = "Upstream through " + releases["nightlies"]["until"]
    checks["Patches carried"]["stamp"] = "Current series · count only"
    data["bidi_trial"] = bidi_trial()
    data["layout_trial"] = layout_trial()
    data["table_trial"] = table_trial()
    public_fields(data)
    return data
