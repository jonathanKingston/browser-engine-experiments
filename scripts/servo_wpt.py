"""Run the pinned Servo wptrunner product with focused URLs or a full shard."""
import argparse
import os
from pathlib import Path
import resource
import subprocess
import sys

TEST_TYPES = ["testharness", "reftest", "crashtest", "wdspec", "test262"]
WPT_PREFS = "resources/wpt-prefs.json"


def stage_prefs(out, stage, source):
    """Write the WPT preferences from this stage's own tree.

    Servo panics on a preference it does not know, so an earlier build can't
    read the file from a later stage's checkout.
    """
    # servo_acid3.py points Git at the WPT checkout through the environment.
    env = {key: value for key, value in os.environ.items()
           if key not in ("GIT_DIR", "GIT_WORK_TREE")}
    shown = subprocess.run(["git", "show", f"{source}:{WPT_PREFS}"], cwd=out / "servo",
                           env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    if shown.returncode:
        # An archived pin replays different trees, so use its checkout.
        return out / "servo" / WPT_PREFS
    prefs = out / f"wpt-prefs-{stage}.json"
    prefs.write_bytes(shown.stdout)
    return prefs


def main():
    # wptrunner workers put a different setup.py on sys.path.
    from servo_score import PINS, source_pins
    from setup import check_wpt

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="replay_servo.py directory")
    parser.add_argument("--wpt", type=Path, required=True, help="full clean WPT checkout")
    parser.add_argument("--harness", choices=["servoprocess", "h2flow"],
                        help="opt in to a separately pinned WPT runner or server patch")
    parser.add_argument("--stage", choices=["base", *(p["name"] for p in PINS["patches"])],
                        required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--processes", type=int)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--urls", type=Path)
    group.add_argument("--shard", type=int, choices=range(1, 7))
    args = parser.parse_args()

    out = args.out.resolve()
    if args.harness:
        from replay_servo_harness import check_harness
        wpt = check_harness(args.wpt.resolve(), PINS["wpt"], args.harness)
    else:
        wpt = check_wpt(args.wpt.resolve(), PINS["wpt"], full=True)
    engine = out / "servo"
    binary = engine / "target/release" / args.stage
    if not binary.is_file():
        parser.error(f"Build {args.stage} first")
    if args.report.exists():
        parser.error(f"Report already exists at {args.report}")
    prefs = stage_prefs(out, args.stage, source_pins()[args.stage]["servo"])
    meta = out / "meta"
    meta.mkdir(exist_ok=True)
    certs = wpt / "tools/certs"
    options = [
        "--product=servo", "--headless", "--no-install-fonts", "--no-manifest-download",
        "--no-fail-on-unexpected", "--no-restart-on-unexpected", "--no-pause-after-test",
        "--tests", str(wpt), "--metadata", str(meta), "--run-info", str(wpt),
        "--ca-cert-path", str(certs / "cacert.pem"),
        "--host-key-path", str(certs / "web-platform.test.key"),
        "--host-cert-path", str(certs / "web-platform.test.pem"),
        "--binary", str(binary), "--webdriver-binary", str(binary),
        "--binary-arg=--pref=network_http_proxy_uri=", "--binary-arg=--pref=network_https_proxy_uri=",
        "--browser-version", args.stage, "--log-wptreport", str(args.report.resolve()),
        "--log-mach=-", "--log-mach-level=warning",
        "--enable-webtransport-h3",
        "--processes", str(args.processes or (12 if args.shard else 6)),
    ]
    if args.urls:
        if not args.urls.read_text().strip():
            parser.error("Empty URL list")
        options += ["--include-file", str(args.urls.resolve())]
    else:
        options += ["--chunk-type", "id_hash", "--total-chunks", "6", "--this-chunk", str(args.shard)]
    options += ["--manifest-update" if not (meta / "MANIFEST.json").exists()
                else "--no-manifest-update", "--test-types", *TEST_TYPES, "--"]

    # Run from Servo, as ./mach test-wpt does, while using the external WPT pin.
    os.chdir(engine)
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    if soft < 8192:
        resource.setrlimit(resource.RLIMIT_NOFILE, (min(8192, hard if hard > 0 else 8192), hard))
    os.environ["RAYON_NUM_THREADS"] = "3"
    for key in ("GH_TOKEN", "GITHUB_TOKEN", "GITHUB_CONTEXT", "CARGO_REGISTRY_TOKEN"):
        os.environ.pop(key, None)
    sys.path.insert(0, str(wpt / "tools"))
    import localpaths  # Registers this WPT checkout's Python packages.
    sys.path.insert(0, str(wpt))
    from wptrunner import wptrunner, wpttest
    from wptrunner.browsers import servo
    run_info = wpttest.get_run_info

    def pinned_run_info(*values, **kwargs):
        # wptrunner reads the revision from the current directory, which is Servo's.
        info = run_info(*values, **kwargs)
        info["revision"] = PINS["wpt"]
        if args.harness:
            info["harness"] = args.harness
        return info

    wpttest.get_run_info = pinned_run_info
    servo.ServoBrowser.find_wpt_prefs = lambda self, logger: str(prefs)
    sys.argv[1:] = options
    return wptrunner.main()


if __name__ == "__main__":
    sys.exit(main())
