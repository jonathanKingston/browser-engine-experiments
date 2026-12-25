"""Temporary, for macos-h264.yml: build and run the end of the series with every WebRTC entry."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
from servo_score import PINS

NAMES = ["rtch264"]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--build")
    parser.add_argument("--pages")
    parser.add_argument("--wpt")
    parser.add_argument("--report")
    parser.add_argument("--off", action="store_true")
    args = parser.parse_args()
    out = args.out.resolve()
    saved = out / "pending.json"

    if not args.build and not args.pages:
        from land_servo import pending
        from setup import git
        out.mkdir(parents=True)
        entries, stages = pending(out, NAMES)
        sources = {repo: rev for entry in entries for repo, rev in entry.get("sources", {}).items()}
        for repo, tree in stages[-1]["trees"].items():
            git(out / repo, "read-tree", "--reset", "-u", tree)
        saved.write_text(json.dumps([sources, stages]))
        return

    sources, stages = json.loads(saved.read_text())
    PINS.update(sources)
    PINS["patches"] += stages
    if args.build:
        from replay_servo import build
        build(out, NAMES[-1], 3, PINS, webrtc=args.build)
    else:
        import servo_wpt
        sys.argv[1:] = ["--out", str(out), "--wpt", args.wpt, "--harness", "h2flow", "--stage", NAMES[-1],
                        "--webrtc", args.pages, "--processes", "4", "--urls", str(HERE / "urls.txt"),
                        "--report", f".runs/{args.report}.json"]
        shown = servo_wpt.stage_prefs

        def without_h264(*args):
            path = shown(*args)
            path.write_text(json.dumps({**json.loads(path.read_text()), "dom_webrtc_h264_enabled": False}))
            return path

        if args.off:
            servo_wpt.stage_prefs = without_h264
        servo_wpt.main()


if __name__ == "__main__":
    main()
