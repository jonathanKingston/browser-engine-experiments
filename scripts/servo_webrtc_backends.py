"""Count WebRTC pages on Servo's two backends, `rtc` and libwebrtc.

The saved comparison has one build of each at the same stage. No score or estimate reads it.
"""
import gzip
import json

from servo_media import counts, group
from servo_results import status_digest
from servo_score import RESULTS, reference

STAGE = "hyphensproperty"
COMPARISON = RESULTS / "controls" / f"{STAGE}-rtc-libwebrtc.json.gz"
AREAS = ("webrtc", "webrtc-encoded-transform", "webrtc-extensions", "webrtc-ice", "webrtc-identity",
         "webrtc-priority", "webrtc-stats", "webrtc-svc")
BACKENDS = ("rtc", "libwebrtc")


def load(inventory, browsers, keep=dict):
    """Return the summary for the dashboard, which passes a filter to leave some tests out."""
    data = json.loads(gzip.decompress(COMPARISON.read_bytes()))
    if data["stages"] != [f"{STAGE}-rtc", STAGE]:
        raise ValueError("Unexpected builds in the comparison of the WebRTC backends")
    after = {**data["before"], **data["changed"]}
    if status_digest(after) != data["after_sha256"]:
        raise ValueError("Unexpected results in the comparison of the WebRTC backends")
    # The run has other pages too, such as those of MediaRecorder, which gain passes without any media.
    passes = {backend: keep({test: row[0] for test, row in rows.items() if group(test, AREAS)})
              for backend, rows in zip(BACKENDS, (data["before"], after))}
    return {"stage": STAGE, "os": data["platform"]["os"],
            "areas": counts({"wpt": data["wpt"], **passes}, inventory, browsers, AREAS, BACKENDS)}


def main():
    for row in load(*reference())["areas"]:
        print(json.dumps(row))


if __name__ == "__main__":
    main()
