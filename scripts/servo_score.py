"""Score Servo beside the public browser runs on the same WPT URLs, including every skip."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import io
import json
import lzma
from pathlib import Path

from parity import browser_pass, changes, same_urls, samples, score, table, work_queue
from setup import ROOT

DATA = ROOT / "servo"
RESULTS = DATA / "results"
PINS = json.loads((DATA / "pins.json").read_text())
PREVIOUS = json.loads((DATA / "previous.json").read_text())
REBASES = json.loads((DATA / "rebases.json").read_text())
BROWSERS = json.loads((RESULTS / "browsers.json").read_text())
REFERENCE = RESULTS / "reference.tsv.gz"
FULL = RESULTS / "full"
# What can change between full runs: the backends of the build, and pages in processes of their own.
SETUP = ("webrtc", "media", "multiprocess")
# Servo gives each site a process of its own by default from this stage on.
MULTIPROCESS_STAGE = "multiprocessdefault"
PRODUCTS = ("chrome", "safari", "firefox", "ladybird")


def url_status(row):
    if browser_pass(row):
        return "PASS"
    # A PASS with failing or incomplete subtests cannot earn a URL pass.
    return "FAIL" if row["status"] == "PASS" else row["status"]


def check_inventory(tests):
    urls = "".join("/" + test + "\n" for test in sorted(tests))
    if hashlib.sha256(urls.encode()).hexdigest() != PINS["inventory_sha256"]:
        raise ValueError("URL inventory differs from the pinned wptrunner manifest")


def report_rows(path, product):
    run = BROWSERS[product]
    raw = path.read_bytes()
    if raw.startswith(b"\x1f\x8b"):
        raw = gzip.decompress(raw)
    if hashlib.sha256(raw).hexdigest() != run["report_sha256"]:
        raise ValueError(f"Unexpected {product} report hash")
    report = json.loads(raw)
    info = report["run_info"]
    if (info["product"], info["browser_version"], info["revision"]) != (
            product, run["browser_version"], PINS["wpt"]):
        raise ValueError(f"Wrong engine or WPT revision in {path}")
    return report["results"]


def statuses(rows):
    result = {}
    for row in rows:
        test = row["test"].removeprefix("/")
        if test in result:
            raise ValueError(f"Duplicate result for {test}")
        result[test] = url_status(row)
    return result


def build_reference(directory):
    """Retain all Servo URLs. Chrome and Firefox also run extra variants."""
    servo = statuses(report_rows(directory / "servo.json", "servo"))
    check_inventory(servo)
    browsers = {}
    for product in PRODUCTS:
        rows = statuses(report_rows(directory / (product + ".json"), product))
        if product == "ladybird":
            same_urls(servo, rows)
        missing = servo.keys() - rows.keys()
        if missing:
            raise ValueError(f"Missing {len(missing)} {product} URLs")
        browsers[product] = {t for t in servo if rows[t] == "PASS"}

    out = io.StringIO()
    writer = csv.writer(out, delimiter="\t", lineterminator="\n")
    writer.writerow(["url", "servo", *PRODUCTS])
    for test in sorted(servo):
        writer.writerow([test, servo[test], *(int(test in browsers[p]) for p in PRODUCTS)])
    return out.getvalue().encode()


def reference():
    raw = gzip.decompress(REFERENCE.read_bytes())
    if hashlib.sha256(raw).hexdigest() != PINS["reference_sha256"]:
        raise ValueError("Reference results changed")
    reader = csv.reader(io.StringIO(raw.decode()), delimiter="\t")
    if next(reader) != ["url", "servo", *PRODUCTS]:
        raise ValueError("Unexpected reference columns")
    servo = {}
    browsers = {product: set() for product in PRODUCTS}
    for test, status, *passes in reader:
        if test in servo:
            raise ValueError(f"Duplicate URL {test}")
        servo[test] = status
        if len(passes) != len(PRODUCTS):
            raise ValueError(f"Missing or extra browser at {test}")
        for product, passed in zip(PRODUCTS, passes):
            if passed == "1":
                browsers[product].add(test)
            elif passed != "0":
                raise ValueError(f"Invalid pass flag for {test}")
    check_inventory(servo)
    return servo, browsers


def archived_pins(rebase):
    """Keep measured source trees and patch digests independent of current main."""
    archive = DATA / rebase["archive"]
    raw = (archive / "index.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != rebase["archive_sha256"]:
        raise ValueError("Unexpected archive index hash")
    index = json.loads(raw)
    raw = (archive / "pins.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != index["pins_sha256"]:
        raise ValueError("Unexpected archived pins hash")
    pins = json.loads(raw)
    stages = pins["patches"]
    names = [stage["name"] for stage in stages]
    current = [stage["name"] for stage in PINS["patches"]]
    shared = min(len(names), len(current))
    if (pins["servo"], pins["wpt"], names[-1]) != (
            rebase["from"], PINS["wpt"], rebase["through"]):
        raise ValueError("Unexpected archived revision or cutoff")
    if names[:shared] != current[:shared] or len(names) != len(set(names)):
        raise ValueError("Changed archived stage order")
    files = {file for stage in stages for file in stage["files"].values()}
    if files != index["patches"].keys():
        raise ValueError("Missing or extra archived patch digest")
    hashes = {file: saved["sha256"] for file, saved in index["patches"].items()}
    commits = {file: saved["commit"] for file, saved in index["patches"].items() if "commit" in saved}
    if "previous_sha256" in index:
        raw = (archive / "previous.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != index["previous_sha256"]:
            raise ValueError("Unexpected archived previous pins hash")
        pins["previous"] = json.loads(raw)
    return {**pins, "patch_sha256": hashes, "patch_commit": index["commit"], "patch_commits": commits}


def pins_for_revision(revision):
    if revision == PINS["servo"]:
        return PINS
    for rebase in REBASES:
        if revision == rebase["from"]:
            return archived_pins(rebase)
    raise ValueError(f"No archived pins for {revision}")


def first_rebase_pins():
    return archived_pins(REBASES[0]) if REBASES else PINS


def previous_pins():
    """Rebuild the old series from the same patch files and its original Servo trees."""
    pins = first_rebase_pins()
    previous = pins.get("previous", PREVIOUS)
    stages = pins["patches"][:len(previous["trees"])]
    names = [stage["name"] for stage in stages]
    if names != list(previous["trees"]) or names[-1] != previous["through"]:
        raise ValueError("Changed historical stage order")
    patches = [{**stage, "trees": {**stage["trees"], "servo": previous["trees"][stage["name"]]}}
               for stage in stages]
    return {**pins, "servo": previous["servo"], "patches": patches}


def source_pins(pins=PINS):
    return {"base": {repo: pins[repo] for repo in ("servo", "stylo")},
            **{stage["name"]: stage["trees"] for stage in pins["patches"]}}


def full_sources():
    sources = source_pins()
    for rebase in REBASES:
        archived = source_pins(archived_pins(rebase))
        for name in rebase["full_runs"]:
            sources[name] = archived[name]
    historical = source_pins(previous_pins())
    for name in PREVIOUS["full_runs"]:
        sources[name] = historical[name]
    return sources


def recorded_sources(stage, sources, digest, records=None):
    """Keep the original input trees for reports measured before rustfmt."""
    if records is None:
        records = PREVIOUS["formatted_sources"]
    record = records.get(stage)
    if not record or record["sha256"] != digest:
        return sources
    expected = sources.copy()
    for repo, trees in record["trees"].items():
        if sources.get(repo) not in (trees["formatted"], trees["recorded"]):
            raise ValueError(f"Unexpected formatted {repo} tree for {stage}")
        expected[repo] = trees["recorded"]
    return expected


def full_revision(stage):
    if stage in PREVIOUS["full_runs"]:
        return PREVIOUS["servo"]
    for rebase in REBASES:
        if stage in rebase["full_runs"]:
            return rebase["from"]
    return PINS["servo"]


def measured_base(previous, stage):
    """Check the link from a saved comparison to the sources it measured."""
    if "recorded_sources" not in stage:
        return previous
    record = stage["recorded_sources"]
    names = record.get("stages", [])
    if (len(names) != 2 or names[1] != stage["name"] or
            record.get("sha256") != stage["focused_sha256"] or
            not record.get("before") or not record.get("after")):
        raise ValueError("Unexpected focused source record")
    return names[0]


def focused_sources(previous, stage):
    """Original focused pairs keep their measured base across subsequent rebases."""
    pins = PINS
    if stage in PREVIOUS["trees"]:
        pins = previous_pins()
    else:
        for rebase in REBASES:
            archived = archived_pins(rebase)
            if any(item["name"] == stage for item in archived["patches"]):
                pins = archived
                break
    sources = source_pins(pins)
    item = next(item for item in pins["patches"] if item["name"] == stage)
    if record := item.get("recorded_sources"):
        if previous != measured_base(previous, item):
            # A caller iterating today's series sees the replay predecessor.
            replay = "base"
            for current in PINS["patches"]:
                if current["name"] == stage:
                    break
                if current.get("batch") != stage:
                    replay = current["name"]
            if previous != replay or record != current.get("recorded_sources"):
                raise ValueError("Unexpected focused source record")
        return record["before"].copy(), record["after"].copy()
    return sources[previous], sources[stage]


def focused_stages():
    stages = PINS["patches"]
    for rebase in REBASES:
        archived = archived_pins(rebase)["patches"]
        for old, current in zip(archived, stages):
            if any(old.get(key) != current.get(key) for key in ("name", "batch", "focused_sha256")):
                raise ValueError("Changed archived focused provenance")
    return stages


def machine(platform):
    """Leave out the setup, the part of a platform that can change between full runs."""
    return {key: value for key, value in platform.items() if key not in SETUP}


def run_name(entry):
    """Name a full run after its stage, and after what is new if the stage was run again with another setup."""
    return entry["stage"] + (f"-{entry['build']}" if "build" in entry else "")


def follows(stages, entry, platform, previous, before):
    """Whether a full run can come after another: at a later stage, or at the same one with another setup."""
    step = stages.index(entry["stage"]) - stages.index(previous["stage"])
    return step > 0 or step == 0 and platform != before and run_name(entry) != run_name(previous)


def one_process(stages, entry, platform):
    """Whether a full run kept every site in one process although the stage separates them by default."""
    return (MULTIPROCESS_STAGE in stages and stages.index(entry["stage"]) >= stages.index(MULTIPROCESS_STAGE)
            and not platform.get("multiprocess"))


def check_processes(stages, entry, platform, previous, before):
    """Score the default process mode. One process only counts as the first half of the pair that shows the change."""
    if one_process(stages, entry, platform) and before.get("multiprocess"):
        raise ValueError(f"Run {run_name(entry)} with --multiprocess, like the full run before it")
    if one_process(stages, previous, before) and entry["stage"] != previous["stage"]:
        raise ValueError(f"Repeat {run_name(previous)} with --multiprocess before a full run of a later stage")


def local_runs(directory=FULL):
    """Rebuild full runs in patch order. Only changed rows are stored after base."""
    sources = full_sources()
    stages = list(sources)
    previous = {}
    parent = None
    platform = None
    entries = json.loads((directory / "runs.json").read_text())
    if not entries:
        raise ValueError("Missing local base run")
    for entry in entries:
        name = entry["stage"]
        if name not in sources or (parent is None and name != "base"):
            raise ValueError(f"Invalid full run stage {name}")
        raw = lzma.decompress((directory / (run_name(entry) + ".json.xz")).read_bytes())
        if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
            raise ValueError(f"Unexpected full report hash for {name}")
        data = json.loads(raw)
        del raw
        expected = recorded_sources(name, sources[name], entry["sha256"])
        if (data["wpt"], data["stage"], data["sources"], data["parent"]) != (
                PINS["wpt"], name, expected, parent):
            raise ValueError(f"Unexpected revision, sources or parent for {name}")
        if parent and not follows(stages, entry, data["platform"], parent, platform):
            raise ValueError(f"Out-of-order full run {run_name(entry)}")
        if parent:
            check_processes(stages, entry, data["platform"], parent, platform)
        if parent and machine(data["platform"]) != machine(platform):
            raise ValueError("Different platforms in full runs")
        platform = data["platform"]
        rows = data["rows"]
        if parent:
            if rows.keys() - previous.keys():
                raise ValueError(f"New URLs in full run {name}")
            rows = {**previous, **rows}
        else:
            check_inventory(rows)
        yield entry, platform, rows
        previous = rows
        parent = entry


def full_scores(nightly, directory=FULL):
    runs = [("Servo nightly", nightly)]
    for entry, platform, rows in local_runs(directory):
        name = run_name(entry)
        runs.append((f"Local [{name}](full/{name}.json.xz)", {t: row[0] for t, row in rows.items()}))
    if one_process(list(full_sources()), entry, platform):
        raise ValueError(f"Repeat {name} with --multiprocess, because the last full run is the one that counts")
    return runs


def targets(browsers):
    chrome = browsers["chrome"]
    safari = browsers["safari"]
    return chrome & safari, chrome | safari | browsers["firefox"]


def settled(tests):
    """Leave out the tests that WPT marks as tentative, because no agreed specification covers them.

    WPT puts the word in the file name or in a folder's name.
    """
    if isinstance(tests, dict):
        return {test: row for test, row in tests.items() if "tentative" not in test}
    return {test for test in tests if "tentative" not in test}


def passing(results):
    return {test for test, status in results.items() if status == "PASS"}


REBASE_DELTAS = (("upstream", 0, 2), ("local-old", 0, 1), ("local-new", 2, 3), ("patched", 1, 3))
REBASE_SUITES = {
    "upstreamfocus": "Upstream areas",
    "pincontrol": "Shared source files",
    "rtcconfig": "WebRTC enabled",
    "glfocus": "Khronos WebGL",
}


def rebase_runs(path=None, rebase=None):
    if rebase is None:
        expected_hash = PREVIOUS["rebase_sha256"]
        pins = (previous_pins(), first_rebase_pins())
        comparison = PREVIOUS["comparison"]
        suites = REBASE_SUITES
        filename = "rebase.json.gz"
    else:
        expected_hash = rebase["report_sha256"]
        pins = (archived_pins(rebase), pins_for_revision(rebase["to"]))
        comparison = rebase["comparison"]
        suites = rebase["suites"]
        filename = rebase["report"]
    if path is None:
        path = RESULTS / filename
    raw = gzip.decompress(path.read_bytes())
    if hashlib.sha256(raw).hexdigest() != expected_hash:
        raise ValueError("Unexpected rebase report hash")
    report = json.loads(raw)
    sources = [source_pins(p)[stage] for p in pins for stage in ("base", comparison)]
    if rebase is None:
        sources = [recorded_sources(stage, sources[i], expected_hash)
                   for i, stage in enumerate(("base", comparison) * 2)]
    else:
        for i, stage in enumerate(("base", comparison), 2):
            sources[i] = recorded_sources(stage, sources[i], expected_hash,
                                          rebase.get("formatted_sources", {}))
    if report["wpt"] != PINS["wpt"] or report["sources"] != sources:
        raise ValueError("Wrong sources for the rebase comparison")
    if report["suites"].keys() != suites.keys():
        raise ValueError("Missing or extra rebase selection")
    for name in suites:
        # Each of the other three runs is relative to the unpatched old pin.
        base, patched, upstream, rebased = report["suites"][name]
        runs = [base, *({**base, **delta} for delta in (patched, upstream, rebased))]
        for run in runs[1:]:
            same_urls(base, run)
        yield name, runs


def rebase_table(rebase=None):
    def delta(before, after):
        gains = [0, 0]
        losses = [0, 0]
        for _, _, occurrence, left, right in changes(before, after):
            index = int(bool(occurrence))
            gains[index] += right == "PASS"
            losses[index] += left == "PASS"
        return ", ".join(f"+{g}/−{l}" for g, l in zip(gains, losses))

    if rebase is None:
        old, new = PREVIOUS["servo"], first_rebase_pins()["servo"]
        comparison, filename = PREVIOUS["comparison"], "rebase.json.gz"
        heading, suites = "Focused rebase comparison", REBASE_SUITES
        note = ("The first two rows use benchmark settings. WebRTC uses an extra preference. "
                "The Khronos suite is outside the shared inventory. Selections overlap.")
    else:
        old, new = rebase["from"], rebase["to"]
        comparison, filename = rebase["comparison"], rebase["report"]
        heading = f"Focused rebase comparison: {old[:10]} → {new[:10]}"
        suites = rebase["suites"]
        note = (f"All four builds use {rebase.get('platform', 'macOS arm64')}, the same release "
                "settings, dummy media and experimental WPT options. "
                "Selections overlap and are not a full-suite score.")
    lines = [
        f"## {heading}", "",
        f"Both patched builds stop at `{comparison}`. "
        f"[Old Servo](https://github.com/servo/servo/tree/{old}) and "
        f"[new Servo](https://github.com/servo/servo/tree/{new}) use the same WPT pin. "
        "Each change cell shows URL gains/losses, then assertion gains/losses. "
        f"These [focused results]({filename}) do not update the full score.", "",
        "| Selection | Old base | Old patched | New base | New patched | Upstream alone | "
        "Local on old | Local on new | Patched change |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, runs in rebase_runs(rebase=rebase):
        title = suites[name]
        cells = [score(rows.keys(), {t for t, row in rows.items() if row[0] == "PASS"})
                 for rows in runs]
        cells += [delta(runs[i], runs[j]) for _, i, j in REBASE_DELTAS]
        lines.append(f"| {title} | " + " | ".join(cells) + " |")
    extra = rebase.get("notes", []) if rebase else []
    return [*lines, "", note, "", *(line for text in extra for line in (text, ""))]


def render(runs, browsers):
    priority, broader = targets(browsers)
    tests = set(runs[0][1])
    lines = [
        "# Servo WPT support", "",
        f"Every full run uses the same {len(tests):,} URLs at "
        f"[WPT {PINS['wpt'][:10]}](https://github.com/web-platform-tests/wpt/tree/{PINS['wpt']}). "
        "Priority covers URLs that Chrome Stable and Safari Stable both pass. "
        "The broader target includes every URL passed by Chrome, Safari or Firefox Stable.", "",
        "| Full run | Priority | Broader target | All URLs | Timeouts | Crashes | Skips |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, results in runs:
        same_urls(runs[0][1], results)
        passed = passing(results)
        counts = Counter(results.values())
        lines.append(f"| {name} | {score(priority, passed)} | {score(broader, passed)} | "
                     f"{score(tests, passed)} | "
                     f"{counts['TIMEOUT']:,} | {counts['CRASH']:,} | {counts['SKIP']:,} |")

    lines += [
        "", f"## {name}", "",
        "Each column counts that engine’s passes on the same URLs. "
        "See [scores by area](areas.csv) and [reproduction instructions](../README.md).", "",
        *samples("Servo", [
            ("Chrome and Safari", priority),
            ("All three stable browsers", priority & browsers["firefox"]),
            ("Any stable browser", broader), ("All URLs", tests),
        ], passed, browsers), "",
        *rebase_table(),
        *(line for rebase in REBASES for line in rebase_table(rebase)),
        "## Local runs", "",
        "Local runs use macOS arm64 with Servo’s experimental WPT options. "
        "They use dummy media and the `rtc` build for WebRTC, unless the run repeats a stage or comes after one that does. "
        "A repeat is named after what it changed: `libwebrtc` can send audio and video, and `gstreamer` plays media. "
        "The full runs from base through tryorder use the original Servo revision. "
        "Later full runs include upstream changes. The public runs use "
        "different platforms and builds. The [run index](full/runs.json) pins each compressed report "
        "by its uncompressed SHA-256. Each report preserves assertion names, order and duplicates.", "",
        "## Public runs", "",
        "The public Servo result and the browser comparisons come from wpt.fyi. "
        "The [report pins](browsers.json) include the OS, download URL and uncompressed SHA-256 for each browser.", "",
    ]
    for product, run in BROWSERS.items():
        lines.append(f"- [{product} {run['browser_version']}](https://wpt.fyi/results/?run_id={run['id']}) "
                     f"on {run['os_name']} {run['os_version']}")
    areas = io.StringIO()
    writer = csv.writer(areas, lineterminator="\n")
    writer.writerow(["area", "urls", "servo", "servo_pct", "priority", "priority_pass", "priority_pct",
                     "priority_gaps", "broader", "broader_pass", *browsers])
    writer.writerows(table(tests, passed, browsers, priority, broader))
    return {"progress.md": "\n".join(lines) + "\n", "areas.csv": areas.getvalue()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--import-reports", type=Path, metavar="DIR")
    group.add_argument("--check", action="store_true")
    group.add_argument("--queue", action="store_true", help="print an include-file in priority order")
    suites = [*REBASE_SUITES, *(name for rebase in REBASES for name in rebase["suites"])]
    group.add_argument("--rebase-urls", choices=suites)
    group.add_argument("--rebase-changes", choices=suites)
    args = parser.parse_args()
    if args.rebase_urls or args.rebase_changes:
        selection = args.rebase_urls or args.rebase_changes
        rebase = next((item for item in REBASES if selection in item["suites"]), None)
        runs = dict(rebase_runs(rebase=rebase))[selection]
        if args.rebase_urls:
            for test in sorted(runs[0]):
                print("/" + test)
        else:
            for label, i, j in REBASE_DELTAS:
                for change in changes(runs[i], runs[j]):
                    print(json.dumps([label, *change], ensure_ascii=False))
        return
    if args.import_reports:
        raw = build_reference(args.import_reports)
        if hashlib.sha256(raw).hexdigest() != PINS["reference_sha256"]:
            raise ValueError("Unexpected reference results")
        REFERENCE.write_bytes(gzip.compress(raw, mtime=0))
    servo, browsers = reference()
    runs = full_scores(servo)
    if args.queue:
        current = runs[-1][1]
        for test in work_queue(current, passing(current), browsers):
            print("/" + test)
        return
    for filename, contents in render(runs, browsers).items():
        path = RESULTS / filename
        if args.check:
            if path.read_text() != contents:
                raise ValueError(f"Stale {path}")
        else:
            path.write_text(contents)


if __name__ == "__main__":
    main()
