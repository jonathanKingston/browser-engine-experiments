"""Temporary, for macos-webrtc.yml: build and run the end of the series with every WebRTC entry."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
from servo_score import PINS

# Their ancestors come with them.
NAMES = ["observerinit", "rtcparameters", "rtclibplatforms", "rtclibnotices"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--build")
    parser.add_argument("--pages")
    parser.add_argument("--urls", type=Path, default=HERE / "webrtc-urls.txt")
    parser.add_argument("--wpt")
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
        return None

    sources, stages = json.loads(saved.read_text())
    PINS.update(sources)
    PINS["patches"] += stages
    stage = stages[-1]["name"]
    if args.build:
        from replay_servo import build
        return build(out, stage, 3, PINS, webrtc=args.build)
    import servo_wpt
    sys.argv[1:] = ["--out", str(out), "--wpt", args.wpt, "--harness", "h2flow", "--stage", stage,
                    "--webrtc", args.pages, "--processes", "4", "--urls", str(args.urls),
                    "--report", f".runs/{args.urls.stem}-{args.pages}.json"]
    return servo_wpt.main()


# WPT starts its servers and runners by importing this file again.
if __name__ == "__main__":
    sys.exit(main())
