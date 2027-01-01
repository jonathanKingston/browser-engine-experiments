"""Replay both Servo revisions and compare the affected pages and each resolved batch."""
import gzip
import json
from pathlib import Path
import subprocess
import tempfile

from parity import same_urls
from replay_servo import build, prepare
from replay_servo_harness import prepare as prepare_harness
from servo_combined import delta
from servo_full import losses
from servo_rebase_record import check_series
from servo_results import comparisons, encode, load_pair, read
from servo_score import DATA, PINS, reference, source_pins
from setup import ROOT


def selections(urls, resolved):
    """A conflict can affect more than the pages that changed status in its saved pair."""
    inventory, _ = reference()
    affected = {url.removeprefix("/") for url in urls}
    if affected - inventory.keys():
        raise ValueError("Unknown affected URL")
    pending = set(resolved)
    tip = PINS["patches"][-1]["name"]
    for previous, stages in comparisons(PINS["patches"]):
        names = {stage["name"] for stage in stages}
        last = stages[-1]
        if pending & names:
            pending -= names
            before, _ = load_pair(previous, last, inventory)
            affected.update(before)
            yield previous, last["name"], set(before)
    if pending:
        raise ValueError(f"Unknown resolution: {', '.join(sorted(pending))}")
    if not affected:
        # A change outside the measured files still needs a nonempty comparison.
        before, _ = load_pair(previous, last, inventory)
        affected.update(before)
    yield "base", tip, affected


def measure(directory, checkout, data, wpt, stage, pages, repeat):
    """Use each build's preferences, even after the checkout has advanced to a later stage."""
    urls = directory / "urls.txt"
    report = directory / f"{checkout.name}-{stage}.json"
    subprocess.run([checkout / "servo/.venv/bin/python", ROOT / "scripts/servo_wpt.py",
                    "--out", checkout, "--series", data, "--wpt", wpt, "--harness", "h2flow",
                    "--stage", stage, "--webrtc", "rtc", "--urls", urls, "--report", report,
                    *(["--isolate"] if repeat else [])], check=True)
    rows, host = read([report], stage, isolated=repeat)
    # Check the intended policy per pass before comparing first runs with repeats.
    if host.pop("isolated", None) is not repeat:
        raise ValueError(f"Unexpected browser restart policy in {report}")
    same_urls(dict.fromkeys(pages), rows)
    if host.get("harness") != "h2flow" or host["debug"] is not False:
        raise ValueError(f"Unexpected WPT harness or build in {report}")
    return rows, host


def regressions(before, after, upstream, rebased):
    """Check individual assertions. Also catch a patch undoing a new upstream pass."""
    return {
        "patched": list(losses(after, rebased)),
        "local": sorted(set(losses(upstream, rebased)) - set(losses(before, after))),
    }


def validate(out: Path, series: Path, urls: list[str], resolved=()) -> Path:
    """Return a fresh four-way report only when every selection passed its regression checks."""
    out, series = out.resolve(), series.resolve()
    new = json.loads((series / "pins.json").read_bytes())
    check_series(new)
    pairs = list(selections(urls, resolved))
    out.mkdir(parents=True, exist_ok=True)
    results = Path(tempfile.mkdtemp(prefix="reports-", dir=out))
    print(f"Servo rebase comparisons in {results}", flush=True)
    wpt = out / "wpt"
    prepare_harness(wpt, name="h2flow")
    platform = None
    failed = []
    # Each checkout advances in series order. Only Cargo's cache and the checked WPT
    # tree survive a rerun. Neither a binary nor a report counts as a completed build.
    with tempfile.TemporaryDirectory(dir=out) as temp:
        builds = [(Path(temp) / "old", PINS, DATA), (Path(temp) / "new", new, series)]
        needed = {stage for previous, last, _ in pairs for stage in (previous, last)}
        for checkout, pins, data in builds:
            checkout.mkdir()
            for stage in source_pins(pins):
                if stage not in needed:
                    continue
                prepare(checkout, through=stage, pins=pins, data=data)
                binary = build(checkout, stage, 12, pins=pins, webrtc="rtc", target=out / checkout.name)
                release = checkout / "servo/target/release"
                release.mkdir(parents=True, exist_ok=True)
                binary.replace(release / binary.name)

        def compare(directory, stages, pages, repeat=False):
            nonlocal platform
            directory.mkdir()
            (directory / "urls.txt").write_text("".join("/" + url + "\n" for url in sorted(pages)))
            runs = []
            for checkout, _, data in builds:
                for stage in stages:
                    rows, host = measure(directory, checkout, data, wpt, stage, pages, repeat)
                    if platform is not None and platform != host:
                        raise ValueError(f"Different platforms in {directory}")
                    platform = host
                    runs.append(rows)
            return runs

        for index, (previous, last, pages) in enumerate(pairs):
            directory = results / f"{index}-{previous}-{last}"
            runs = compare(directory, (previous, last), pages)
            found = regressions(*runs)
            lost = {row[0] for rows in found.values() for row in rows}
            if lost:
                again = compare(directory / "repeat", (previous, last), lost, repeat=True)
                detail = {"first": found, "repeat": regressions(*again)}
                (directory / "losses.json").write_text(json.dumps(detail, indent=1) + "\n")
                failed.append(f"{previous} to {last} on {len(lost)} URLs")
        if failed:
            raise ValueError(f"Servo losses in {results}: " + ", ".join(failed))

    # The last selection is the entire series. Store all three deltas against the old base.
    sources = [source_pins(p)[name] for p in (PINS, new) for name in ("base", last)]
    suite = [runs[0], *(delta(runs[0], rows) for rows in runs[1:])]
    raw = encode({"platform": platform, "wpt": PINS["wpt"], "sources": sources,
                  "suites": {"affected" + new["servo"][:10]: suite}})
    report = results / "rebase.json.gz"
    report.write_bytes(gzip.compress(raw, mtime=0))
    return report
