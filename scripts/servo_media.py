"""Save and count media pages on Servo's dummy and GStreamer media backends.

Scored runs use the dummy backend, which plays nothing. These results only show
what the same stage does with codecs. No score or estimate reads them.
"""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path

from servo_results import encode, read
from servo_score import PINS, RESULTS, reference

MEDIA = RESULTS / "media.json.gz"
ELEMENTS = "html/semantics/embedded-content/"
AREAS = (ELEMENTS + "media-elements", ELEMENTS + "the-audio-element",
         ELEMENTS + "the-video-element", "webvtt")
BACKENDS = ("dummy", "gstreamer")


def group(test):
    return next((name for name in AREAS if test.startswith(name + "/")), None)


def save(path, stage, dummy, gstreamer):
    """Keep one status per page from two reports of the same stage and platform."""
    data = {"wpt": PINS["wpt"], "stage": stage}
    for backend, report in zip(BACKENDS, (dummy, gstreamer)):
        rows, platform = read([report], stage)
        if data.setdefault("platform", platform) != platform:
            raise ValueError("Different platforms for the two media backends")
        data[backend] = {test: row[0] for test, row in rows.items() if group(test)}
    counts(data, *reference())
    path.write_bytes(gzip.compress(encode(data), mtime=0))


def counts(data, inventory, browsers):
    """Count the passes in each area, on all pages and on those Chrome and Safari both pass."""
    if data["wpt"] != PINS["wpt"]:
        raise ValueError("Media results use another WPT revision")
    tests = data["dummy"].keys()
    if not tests or tests != data["gstreamer"].keys() or tests - inventory.keys():
        raise ValueError("Media backends ran different or unknown URLs")
    priority = browsers["chrome"] & browsers["safari"]
    rows = {name: Counter(urls=0) for name in AREAS}
    for test in tests:
        row = rows[group(test)]
        shared = test in priority
        row["urls"] += 1
        row["priority"] += shared
        for backend in BACKENDS:
            passed = data[backend][test] == "PASS"
            row[backend] += passed
            row[f"priority_{backend}"] += passed and shared
    keys = ("urls", "priority", *BACKENDS, *(f"priority_{backend}" for backend in BACKENDS))
    return [{"name": name, **{key: row[key] for key in keys}} for name, row in rows.items()]


def load(inventory, browsers, keep=dict):
    """Return the summary for the dashboard, which passes a filter to leave some tests out."""
    data = json.loads(gzip.decompress(MEDIA.read_bytes()))
    data.update({backend: keep(data[backend]) for backend in BACKENDS})
    return {"stage": data["stage"], "os": data["platform"]["os"],
            "areas": counts(data, inventory, browsers)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", nargs=3, metavar=("STAGE", "DUMMY", "GSTREAMER"),
                        help="replace the saved results with two wptrunner reports")
    args = parser.parse_args()
    if args.save:
        stage, dummy, gstreamer = args.save
        save(MEDIA, stage, Path(dummy), Path(gstreamer))
    for row in load(*reference())["areas"]:
        print(json.dumps(row))


if __name__ == "__main__":
    main()
