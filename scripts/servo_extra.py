"""Run the WebGL and WebGPU conformance suites that Servo carries, in Servo or Chrome.

These suites are outside the shared WPT inventory. Nothing here changes a score.
"""
import argparse
from collections import defaultdict
from hashlib import sha256
import os
from pathlib import Path
import re
import resource
import shlex
import sys

# Servo keeps both suites beside its WPT copy, at these addresses.
SUITES = {"webgl": "/_webgl/", "webgpu": "/_webgpu/"}
# Servo's own metadata sets the WebGPU preferences. We use none of its metadata,
# because it also disables most of the WebGL 2 suite.
SERVO_ARGS = {"webgl": [], "webgpu": ["--pref=dom_webgpu_enabled=true"]}
# Draw WebGL with the system's OpenGL driver, as Servo does, not Chrome's SwiftShader.
# After a page crashes the GPU process, Chrome refuses WebGL to the pages that follow.
# Chromium's own WebGL tests turn that off with the same two switches.
KEEP_GPU = ["--disable-domain-blocking-for-3d-apis", "--disable-gpu-process-crash-limit"]
CHROME_ARGS = {
    "webgl": ["--use-gl=angle", "--use-angle=gl-egl", "--ignore-gpu-blocklist", *KEEP_GPU],
    # Chrome only offers its own SwiftShader here, and draws a WebGPU canvas only with both.
    "webgpu": ["--enable-unsafe-webgpu", "--enable-features=Vulkan", "--ignore-gpu-blocklist",
               "--use-angle=swiftshader", "--use-vulkan=swiftshader",
               *KEEP_GPU],
}


def config(suite, engine, meta):
    """Mount one suite as an extra wptrunner manifest with empty metadata."""
    return (f"[products]\n\n[manifest:{suite}]\n"
            f"tests = {engine / 'tests/wpt' / suite / 'tests'}\n"
            f"metadata = {meta / suite}\nurl_base = {SUITES[suite]}\n")


def driver_wrapper(driver, path):
    """Start chromedriver on the port wptrunner picked.

    wptrunner asks chromedriver to choose its own port. Without IPv6 it then
    reports port 0, and every test fails to start.
    """
    path.write_text('#!/bin/sh\nfor arg do\n  shift\n'
                    '  [ "$arg" = --ignore-explicit-port ] || set -- "$@" "$arg"\ndone\n'
                    f'exec {shlex.quote(str(driver))} "$@"\n')
    path.chmod(0o755)
    return path


def sample(page, count):
    """Pick the same COUNT WebGPU variants from each main group, in no chosen order.

    Hashing the URL fixes the sample without anyone picking pages. Groups with
    fewer variants are taken whole. The suite's own examples are not tests.
    """
    from servo_extra_results import group

    groups = defaultdict(list)
    for query in re.findall(r"<meta name=variant content='([^']+)'", page.read_text()):
        url = f"{SUITES['webgpu']}webgpu/{page.name}{query}"
        if "," in group(url):
            groups[group(url)].append(url)
    return sorted(url for urls in groups.values()
                  for url in sorted(urls, key=lambda u: sha256(u.encode()).digest())[:count])


def options(args, engine, wpt, meta):
    certs = wpt / "tools/certs"
    chosen = [
        f"--product={'chrome' if args.chrome else 'servo'}",
        "--headless", "--no-install-fonts", "--no-manifest-download",
        "--no-fail-on-unexpected", "--no-restart-on-unexpected", "--no-pause-after-test",
        "--config", str(meta / f"{args.suite}.ini"),
        "--tests", str(wpt), "--metadata", str(meta), "--run-info", str(wpt),
        "--ca-cert-path", str(certs / "cacert.pem"),
        "--host-key-path", str(certs / "web-platform.test.key"),
        "--host-cert-path", str(certs / "web-platform.test.pem"),
        "--log-wptreport", str(args.report.resolve()),
        "--log-mach=-", "--log-mach-level=warning",
        "--processes", str(args.processes), "--timeout-multiplier", str(args.timeout_multiplier),
        "--no-manifest-update" if (meta / args.suite / "MANIFEST.json").exists() else "--manifest-update",
    ]
    if args.chrome:
        chosen += ["--binary", str(args.chrome), "--webdriver-binary", str(args.chromedriver),
                   "--browser-version", args.label]
        # Chrome's sandbox can't start as root. Only local test pages are loaded.
        extra = CHROME_ARGS[args.suite] + (["--no-sandbox"] if os.geteuid() == 0 else [])
    else:
        from replay_servo import process_flags
        binary = str(engine / "target/release" / args.stage)
        chosen += ["--binary", binary, "--webdriver-binary", binary, "--browser-version", args.stage,
                   "--binary-arg=--pref=network_http_proxy_uri=",
                   "--binary-arg=--pref=network_https_proxy_uri="]
        extra = [*process_flags(binary), *SERVO_ARGS[args.suite]]
    chosen += [f"--binary-arg={value}" for value in [*extra, *args.binary_arg]]
    if args.urls:
        chosen += ["--include-file", str(args.urls.resolve())]
    else:
        chosen += ["--include", SUITES[args.suite]]
    if args.shard:
        this, total = args.shard.split("/")
        chosen += ["--chunk-type", "id_hash", "--total-chunks", total, "--this-chunk", this]
    return [*chosen, "--test-types", "testharness", "--"]


def main():
    # wptrunner's workers import this file again, when WPT's own setup.py is on the path.
    # Import our modules only inside functions.
    from servo_score import PINS
    from setup import check_wpt

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=SUITES)
    parser.add_argument("--out", type=Path, required=True, help="replay_servo.py directory")
    parser.add_argument("--wpt", type=Path, required=True, help="full clean WPT checkout")
    browser = parser.add_mutually_exclusive_group(required=True)
    browser.add_argument("--stage", help="a Servo build saved by replay_servo.py")
    browser.add_argument("--chrome", type=Path, help="a Chrome or Chromium executable")
    parser.add_argument("--chromedriver", type=Path)
    parser.add_argument("--label", default="chrome", help="name for the Chrome run")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--urls", type=Path, help="signed URLs, one per line")
    parser.add_argument("--sample", type=int, help="run this many WebGPU variants from each main group")
    parser.add_argument("--shard", help="N/TOTAL")
    parser.add_argument("--processes", type=int, default=os.cpu_count())
    parser.add_argument("--timeout-multiplier", type=float, default=1)
    parser.add_argument("--binary-arg", action="append", default=[])
    args = parser.parse_args()
    if args.chrome and not args.chromedriver:
        parser.error("Pass the --chromedriver that matches --chrome")
    if args.report.exists():
        parser.error(f"Report already exists at {args.report}")
    if args.urls and not args.urls.read_text().strip():
        parser.error("Empty URL list")
    if args.sample and (args.suite != "webgpu" or args.urls or args.shard):
        parser.error("--sample picks its own pages, and only from webgpu")
    for name in ("chrome", "chromedriver"):
        if getattr(args, name):
            setattr(args, name, getattr(args, name).absolute())

    engine = args.out.resolve() / "servo"
    wpt = check_wpt(args.wpt.resolve(), PINS["wpt"], full=True)
    meta = args.out.resolve() / "extra-meta"
    (meta / args.suite).mkdir(parents=True, exist_ok=True)
    # Every process that starts together writes the same bytes.
    (meta / f"{args.suite}.ini").write_text(config(args.suite, engine, meta))
    if args.sample:
        args.urls = meta / f"sample-{args.sample}.txt"
        page = engine / "tests/wpt/webgpu/tests/webgpu/cts.https.html"
        args.urls.write_text("\n".join(sample(page, args.sample)) + "\n")
    if args.chrome:
        args.chromedriver = driver_wrapper(args.chromedriver, meta / "chromedriver")
    chosen = options(args, engine, wpt, meta)

    os.chdir(engine)
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    if soft < 8192:
        resource.setrlimit(resource.RLIMIT_NOFILE, (min(8192, hard if hard > 0 else 8192), hard))
    for key in ("GH_TOKEN", "GITHUB_TOKEN", "GITHUB_CONTEXT", "CARGO_REGISTRY_TOKEN"):
        os.environ.pop(key, None)
    # The test servers are on this machine. Servo gets the same from its preferences.
    for key in ("no_proxy", "NO_PROXY"):
        os.environ[key] = ",".join(filter(None, (os.environ.get(key), ".test")))
    sys.path.insert(0, str(wpt / "tools"))
    import localpaths  # Registers this WPT checkout's Python packages.
    sys.path.insert(0, str(wpt))
    from wptrunner import wptrunner
    sys.argv[1:] = chosen
    return wptrunner.main()


if __name__ == "__main__":
    sys.exit(main())
