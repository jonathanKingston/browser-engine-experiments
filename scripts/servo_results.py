"""Record paired Servo WPT results and compare individual assertions."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import sys

from parity import changes, same_urls, score
from replay_interop import status_digest
from servo_score import (
    MULTIPROCESS_STAGE, PINS, PREVIOUS, REBASES, RESULTS, focused_stages, measured_base, reference,
    source_pins, url_status,
)

FOCUS = RESULTS / "focused"
PROCESS_MODES = ("process-per-site", "single-process")
HEADER = (
    "| Patch or batch | Before | After | URLs + | URLs − | Priority + | Priority − | "
    "Subtests + | Subtests − | Left CRASH | New CRASH | New TIMEOUT | New ERROR |",
    "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
)


def process_flag(stage, mode):
    """Before the default changed, one process was implicit and --single-process was unknown."""
    if mode == "process-per-site":
        return "--multiprocess"
    names = ["base", *(patch["name"] for patch in PINS["patches"])]
    return "--single-process" if MULTIPROCESS_STAGE in names[:names.index(stage) + 1] else None


def read(paths, stage, process_mode=None, *, isolated=False):
    rows = {}
    platform = None
    for path in paths:
        report = json.loads(path.read_bytes())
        info = report["run_info"]
        if (info["product"], info["browser_version"], info["revision"]) != (
                "servo", stage, PINS["wpt"]):
            raise ValueError(f"Wrong Servo stage or WPT revision in {path}")
        mode = info.get("process_mode")
        if process_mode and mode != process_mode:
            raise ValueError(f"Expected {process_mode} and its Servo flag in {path}")
        for key in ("isolated", "multiprocess"):
            if key in info and not isinstance(info[key], bool):
                raise ValueError(f"Invalid {key} in {path}")
        if "process_mode" in info or "process_flag" in info:
            # A verified single-process run before the default changed has a null flag.
            # Older reports only wrote multiprocess when it was true.
            if (mode not in PROCESS_MODES or "process_flag" not in info or
                    info.get("multiprocess", False) != (mode == "process-per-site") or
                    info["process_flag"] != process_flag(stage, mode)):
                raise ValueError(f"Expected {mode} and its Servo flag in {path}")
            info["multiprocess"] = mode == "process-per-site"
        if isolated and info.get("isolated") is not True:
            raise ValueError(f"Expected a fresh browser per URL in {path}")
        host = {key: info[key] for key in ("os", "processor", "os_version", "debug")}
        # A patched WPT checkout can change results without any engine change.
        # So can running pages in content processes, in a sanitizer build or with another WebRTC or media backend.
        # Compare effective settings, not the stage-specific flag spelling.
        # Absent legacy settings stay unknown, distinct from explicit False.
        for key in ("harness", "multiprocess", "isolated", "sanitizer", "webrtc", "media"):
            if key in info:
                host[key] = info[key]
        if platform and host != platform:
            raise ValueError("Different platforms in the same run")
        platform = host
        for row in report["results"]:
            test = row["test"].removeprefix("/")
            if test in rows:
                raise ValueError(f"Duplicate result for {test}")
            subs = [[s["name"], s["status"]] for s in row.get("subtests", [])]
            rows[test] = [url_status(row), subs]
    if not rows:
        raise ValueError("Empty run")
    return rows, platform


def save_pair(before, after, stages):
    left, platform = read([before], stages[0])
    right, other = read([after], stages[1])
    if platform != other:
        raise ValueError("Different platforms in a focused pair")
    same_urls(left, right)
    # Keep each baseline in full. A changed URL can have added, missing or
    # repeated subtests, so keep the complete replacement row too.
    return {
        "wpt": PINS["wpt"], "stages": stages, "platform": platform,
        "before": left, "changed": {t: row for t, row in right.items() if left[t] != row},
        "after_sha256": status_digest(right),
    }


def encode(data):
    return json.dumps(data, separators=(",", ":"), sort_keys=True).encode()


def warn_replay(previous, stage, trees):
    """Keep --pair usable by the build workflow, even when it cannot reproduce the saved run."""
    if "recorded_sources" not in stage:
        return
    base = measured_base(previous, stage)
    record = stage["recorded_sources"]
    name = stage["name"]
    print(f"Warning: saved comparison {base} -> {name} used different sources from "
          f"current replay {previous} -> {name}.", file=sys.stderr)
    for label, saved, replay in (("before", record["before"], trees),
                                 ("after", record["after"], stage["trees"])):
        for repo in sorted(saved.keys() | replay.keys()):
            if saved.get(repo) != replay.get(repo):
                print(f"  {label} {repo}: saved {saved.get(repo)}, replay {replay.get(repo)}",
                      file=sys.stderr)


def load_pair(previous, stage, inventory, path=None):
    raw = gzip.decompress((path or FOCUS / (stage["name"] + ".json.gz")).read_bytes())
    if hashlib.sha256(raw).hexdigest() != stage.get("focused_sha256"):
        raise ValueError("Unexpected focused report hash")
    data = json.loads(raw)
    if data["wpt"] != PINS["wpt"] or data["stages"] != [
            measured_base(previous, stage), stage["name"]]:
        raise ValueError("Unexpected WPT revision or stage order")
    if data.get("extra_args"):
        raise ValueError("Keep nonstandard controls separate from focused comparisons")
    if not {"os", "processor", "os_version", "debug"} <= data.get("platform", {}).keys():
        raise ValueError("Missing focused platform")
    before = data["before"]
    after = {**before, **data["changed"]}
    same_urls(before, after)
    if not before or before.keys() - inventory.keys():
        raise ValueError("Unknown or empty focused inventory")
    if status_digest(after) != data["after_sha256"]:
        raise ValueError("Unexpected focused results")
    return before, after


def transitions(before, after, priority):
    """Count the URLs, assertions and crashes that changed, by direction."""
    delta = Counter()
    for test, _, occurrence, left, right in changes(before, after):
        for status, direction in ((left, "-"), (right, "+")):
            if not occurrence and status in ("CRASH", "TIMEOUT", "ERROR"):
                delta[status.lower() + direction] += 1
            if status == "PASS":
                delta[("sub" if occurrence else "url") + direction] += 1
                if not occurrence and test in priority:
                    delta["priority" + direction] += 1
    return delta


def summary(name, before, after, priority):
    delta = transitions(before, after, priority)

    def support(rows):
        return score(rows.keys(), {test for test, row in rows.items() if row[0] == "PASS"})

    return (f"| {name} | {support(before)} | {support(after)} | "
            f"{delta['url+']:,} | {delta['url-']:,} | "
            f"{delta['priority+']:,} | {delta['priority-']:,} | "
            f"{delta['sub+']:,} | {delta['sub-']:,} | "
            f"{delta['crash-']:,} | {delta['crash+']:,} | "
            f"{delta['timeout+']:,} | {delta['error+']:,} |")


def comparisons(stages):
    """Yield one before/after pair per measured build, including single fixes."""
    previous = "base"
    pending = []
    for stage in stages:
        name = stage["name"]
        end = stage.get("batch", name)
        if pending and end != pending[0]["batch"]:
            raise ValueError(f"Discontinuous batch at {name}")
        pending.append(stage)
        if end != name:
            if "focused_sha256" in stage:
                raise ValueError(f"Unexpected intermediate report for {name}")
            continue
        yield previous, pending
        previous = name
        pending = []
    if pending:
        raise ValueError("Unfinished batch")


def render():
    inventory, browsers = reference()
    priority = browsers["chrome"] & browsers["safari"]
    lines = [
        "# Focused Servo comparisons", "",
        "Each row compares two builds on identical URLs. Ranges cover all patches from the first "
        "named stage through the last. Only the combined change was measured for a range. "
        "The runs overlap and vary in scope. "
        "Use the [full support table](progress.md) for the browser comparison. "
        "Priority counts URLs that Chrome Stable and Safari Stable both pass. "
        "A page leaving CRASH can still fail or time out. "
        "New TIMEOUT and New ERROR count pages that end that way after and did not before, "
        "which the URL columns show only when the page passed before.", "",
        f"Pairs through `{PREVIOUS['through']}` were measured on `{PREVIOUS['servo'][:10]}`. " +
        " ".join(f"Later pairs through `{r['through']}` use `{r['from'][:10]}`."
                 for r in REBASES) + " " +
        f"Current replay uses `{PINS['servo'][:10]}`. "
        "See the [separate upstream comparison](progress.md#focused-rebase-comparison).", "",
        *HEADER,
    ]
    for previous, stages in comparisons(focused_stages()):
        before, after = load_pair(previous, stages[-1], inventory)
        name = stages[-1]["name"]
        label = name if len(stages) == 1 else f"{stages[0]['name']} – {name}"
        label = f"[{label}](focused/{name}.json.gz)"
        if "recorded_sources" in stages[-1]:
            label += f" on `{measured_base(previous, stages[-1])}` (recorded trees)"
        lines.append(summary(label, before, after, priority))
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true")
    group.add_argument("--changes", metavar="STAGE")
    group.add_argument("--urls", metavar="STAGE")
    group.add_argument("--pair", metavar="STAGE", nargs="?", const=PINS["patches"][-1]["name"],
                       help="print the two current replay builds, by default the last pair")
    group.add_argument("--measured-pair", metavar="STAGE",
                       help="print the stage names in the saved comparison")
    group.add_argument("--save", nargs=3, metavar=("STAGE", "BEFORE", "AFTER"))
    group.add_argument("--compare", nargs=3, metavar=("STAGE", "BEFORE", "AFTER"))
    args = parser.parse_args()
    pair = args.save or args.compare
    selected = args.urls or args.changes or args.pair or args.measured_pair or (pair and pair[0])
    if selected:
        for previous, stages in comparisons(focused_stages()):
            stage = stages[-1]
            if stage["name"] == selected:
                break
            if any(item["name"] == selected for item in stages):
                parser.error(f"{selected} was measured in the batch ending at {stage['name']}")
        else:
            parser.error(f"Unknown stage {selected}")
        if "recorded_sources" in stage:
            warn_replay(previous, stage, source_pins()[previous])
        if args.pair or args.measured_pair:
            print(measured_base(previous, stage) if args.measured_pair else previous, selected)
            return
        inventory, browsers = reference()
        if pair:
            data = save_pair(Path(pair[1]), Path(pair[2]), [previous, selected])
            if data["before"].keys() - inventory.keys():
                raise ValueError("Unknown URL in focused pair")
        if args.save:
            raw = encode(data)
            FOCUS.mkdir(exist_ok=True)
            with (FOCUS / (selected + ".json.gz")).open("xb") as stream:
                stream.write(gzip.compress(raw, mtime=0))
            print(hashlib.sha256(raw).hexdigest())
            return
        before, after = load_pair(previous, stage, inventory)
        if args.compare:
            same_urls(before, data["before"])
            before = data["before"]
            after = {**before, **data["changed"]}
            print(summary(selected, before, after, browsers["chrome"] & browsers["safari"]))
        if args.urls:
            for test in sorted(before):
                print("/" + test)
        else:
            for change in changes(before, after):
                print(json.dumps(change, ensure_ascii=False))
        return

    path = RESULTS / "focused.md"
    table = render()
    if args.check:
        if path.read_text() != table:
            raise ValueError(f"Stale {path}")
    else:
        path.write_text(table)


if __name__ == "__main__":
    main()
