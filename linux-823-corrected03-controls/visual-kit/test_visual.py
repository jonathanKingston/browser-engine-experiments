"""Exercise the verifier on a saved #75 pair and two direct runs with identical PNGs and distinct binaries."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
from acid3_visual import check_pair, measure, require, verify

pair, capture, other = (Path(a) for a in sys.argv[1:])
test, ref, profile = (capture / x for x in ("acid3.png", "acid3-ref.png", "profile.json"))


def reject(reason, callback):
    try:
        callback()
    except ValueError as exc:
        require(reason in str(exc), str(exc))
        print("Rejected", reason)
    else:
        raise AssertionError("Accepted invalid evidence")


out = verify(pair, test, ref, profile=profile)
stats = out["comparison"]
require(len(out["matched_reports"]) == 2, "Missing results")
print("Accepted both reports", out["stage"], out["binary_sha256"], stats)
first = verify(pair, test, ref, binary_sha256=out["binary_sha256"], run="first")
require(list(first["matched_reports"]) == ["first"], "Run selection failed")
require(measure(test.read_bytes(), test.read_bytes())["different_pixels"] == 0, "Self diff")
require(all((other / p.name).read_bytes() == p.read_bytes() for p in (test, ref)),
        "For this negative test use a different build with identical PNGs")
reject("Capture settings or stage differ", lambda: verify(pair, test, ref, profile=other / "profile.json"))
different = json.loads((other / "profile.json").read_bytes())["binary_sha256"]
reject("Capture binary SHA-256 differs", lambda: verify(pair, test, ref, binary_sha256=different))
reject("missing or different PNG hash", lambda: verify(pair, ref, test, profile=profile))
reject("missing or different PNG hash", lambda: verify(pair, test, test, profile=profile))
with tempfile.TemporaryDirectory() as tmp:
    dest = Path(tmp)
    for file in ("first.json", "second.json", "first.sha256", "second.sha256", "summary.json"):
        shutil.copyfile(pair / file, dest / file)
    (dest / "second.json").write_bytes((pair / "first.json").read_bytes())
    reject("second report SHA-256 differs", lambda: verify(dest, test, ref, profile=profile, run="first"))
    shutil.copyfile(pair / "second.json", dest / "second.json")
    (dest / "second.sha256").write_text(different + "  " + out["stage"])
    reject("second executable digest or stage differs", lambda: check_pair(dest))
    shutil.copyfile(pair / "second.sha256", dest / "second.sha256")
    summary = json.loads((pair / "summary.json").read_bytes())
    summary["runs"][1]["screenshots"] = {}
    (dest / "summary.json").write_text(json.dumps(summary))
    reject("second summary conflicts", lambda: check_pair(dest))
