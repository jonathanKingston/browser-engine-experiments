"""Verify a #75 Acid3 pair and unmodified PNGs offline. Prints only validated results."""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re

from PIL import Image, ImageChops

PIN = "c154e12b61df783fb65da501f1b414c4a35db3bb"
TEST = "/acid/acid3/test.html"
REF = "/acid/acid3/reference.sub.html"
NUMBERED = "/acid/acid3/numbered-tests.html"
LABELS = ("first", "second")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def check_pair(folder):
    summary = load(folder / "summary.json")
    stage, binary = summary["stage"], summary["binary_sha256"]
    require(summary["wpt"] == PIN and len(summary["runs"]) == 2, "Wrong revision or pair size")
    require(re.fullmatch("[0-9a-f]{64}", binary) and re.fullmatch("[a-zA-Z0-9_-]+", stage),
            "Invalid executable identity")
    require("servo" in summary["sources"] and all(re.fullmatch("[0-9a-f]{40}", s)
            for s in summary["sources"].values()), "Invalid source identities")
    for name, saved in zip(LABELS, summary["runs"]):
        sidecar = (folder / (name + ".sha256")).read_text().split()
        require(sidecar == [binary, stage], f"{name} executable digest or stage differs")
        raw = (folder / (name + ".json")).read_bytes()
        require(digest(raw) == saved["report_sha256"], f"{name} report SHA-256 differs")
        data = json.loads(raw)
        info = data["run_info"]
        platform = {k: info[k] for k in ("os", "processor", "os_version", "debug")}
        require((info["product"], info["browser_version"], info["revision"]) == ("servo", stage, PIN)
                and info["debug"] is False and info["os"] in ("mac", "linux")
                and info["processor"] and info["os_version"], f"{name} build or platform differs")
        rows = {row["test"]: row for row in data["results"]}
        require(len(data["results"]) == 2 and set(rows) == {NUMBERED, TEST}, f"{name} unexpected URLs")
        tests = rows[NUMBERED]["subtests"]
        expected = [f"Test {i}" for i in range(100)]
        statuses = {t["name"]: t["status"] for t in tests}
        require(rows[NUMBERED]["status"] == "OK" and len(tests) == 100 and set(statuses) == set(expected),
                f"{name} incomplete numbered harness")
        failed = [i for i, key in enumerate(expected) if statuses[key] != "PASS"]
        start, end = data["time_start"], data["time_end"]
        require(type(start) is int and type(end) is int and start < end and rows[TEST]["status"] in ("PASS", "FAIL"),
                f"{name} invalid interval or incomplete visual test")
        result = dict(platform=platform, start=start, end=end, numbered_passed=100-len(failed),
                      failed=failed, visual=rows[TEST]["status"], screenshots=rows[TEST].get("screenshots", {}),
                      report_sha256=digest(raw))
        require(saved == result, f"{name} summary conflicts with raw report")
    a, b = summary["runs"]
    require(a["platform"] == b["platform"] and a["end"] <= b["start"], "Mixed platforms or overlapping runs")
    require(summary["numbered_confirmed"] is (not a["failed"] and not b["failed"]), "Wrong numbered verdict")
    return summary


def measure(actual, reference):
    def decode(raw):
        with Image.open(BytesIO(raw), formats=["PNG"]) as image:
            require(not getattr(image, "is_animated", False), "Expected a single PNG frame")
            return image.convert("RGBA")
    left, right = map(decode, (actual, reference))
    require(left.size == right.size, f"Image dimensions differ. Actual {left.size}, reference {right.size}")
    r, g, b, alpha = ImageChops.difference(left, right).split()
    mask = ImageChops.lighter(ImageChops.lighter(r, g), b)
    pixels = mask.width * mask.height
    return dict(viewport_pixels=list(mask.size), total_pixels=pixels, different_pixels=pixels-mask.histogram()[0],
                bounds_ltrb_exclusive=mask.getbbox(), max_channel_delta=mask.getextrema()[1],
                max_delta_rgb=[band.getextrema()[1] for band in (r, g, b)],
                alpha_differences=pixels-alpha.histogram()[0])


def verify(folder, actual, reference, profile=None, binary_sha256=None, run="both", pins=None):
    evidence = check_pair(folder)
    if pins:
        source = load(pins)
        stages = {s["name"]: s["trees"] for s in source["patches"]}
        stages["base"] = {key: source[key] for key in ("servo", "stylo")}
        require(source["wpt"] == PIN and stages.get(evidence["stage"]) == evidence["sources"],
                "Stage does not match supplied source pins")
    if profile:
        capture = load(profile)
        require(capture["profile"] in ("runnerlike", "wpt") and capture["wpt"] == PIN and
                capture["binary"] == evidence["stage"], "Capture settings or stage differ")
        binary_sha256 = capture["binary_sha256"]
    require(binary_sha256 == evidence["binary_sha256"], "Capture binary SHA-256 differs")
    pngs = {TEST: actual.read_bytes(), REF: reference.read_bytes()}
    report_keys = {url: "sha1:" + hashlib.sha1(raw).hexdigest() for url, raw in pngs.items()}
    matches = {}
    for label, row in zip(LABELS, evidence["runs"]):
        if run in ("both", label):
            for url, expected in report_keys.items():
                require(row["screenshots"].get(url) == expected, f"{label} missing or different PNG hash for {url}")
            matches[label] = row
    require(matches, "Select first, second or both")
    result = measure(pngs[TEST], pngs[REF])
    return dict(wpt=PIN, stage=evidence["stage"], binary_sha256=binary_sha256, sources=evidence["sources"],
                pair_numbered_confirmed=evidence["numbered_confirmed"], matched_reports=matches,
                png_sha256={url: digest(raw) for url, raw in pngs.items()}, comparison=result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path, help="Original #75 evidence directory")
    parser.add_argument("actual", type=Path)
    parser.add_argument("reference", type=Path)
    identity = parser.add_mutually_exclusive_group(required=True)
    identity.add_argument("--profile", type=Path, help="Capture profile.json")
    identity.add_argument("--capture-sha256", help="Executable SHA-256 recorded when capturing the PNGs")
    parser.add_argument("--run", choices=(*LABELS, "both"), default="both")
    parser.add_argument("--pins", type=Path, help="Also verify the exact replay stage against servo/pins.json")
    args = parser.parse_args()
    try:
        result = verify(args.evidence, args.actual, args.reference, args.profile,
                        args.capture_sha256, args.run, args.pins)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, Image.DecompressionBombError) as exc:
        parser.exit(1, f"Unverified capture. {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
