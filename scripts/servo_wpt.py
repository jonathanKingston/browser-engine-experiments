"""Run the pinned Servo wptrunner product with focused URLs or a full shard."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import resource
import socket
import subprocess
import sys
import tempfile
import threading

TEST_TYPES = ["testharness", "reftest", "crashtest", "wdspec", "test262"]
WPT_PREFS = "resources/wpt-prefs.json"
# What servoshell's panic hook prints.
PANIC = re.compile(r".*\(thread .*, at .*:\d+\)$")


def stage_prefs(out, stage, source, *, required=False):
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
        if required:
            raise ValueError(f"Missing WPT preferences for {stage} at {source}")
        # An archived pin replays different trees, so use its checkout.
        return out / "servo" / WPT_PREFS
    prefs = out / f"wpt-prefs-{stage}.json"
    prefs.write_bytes(shown.stdout)
    return prefs


def dual_stack():
    """Whether aioquic's client can open its socket, which takes IPv6 even for IPv4 hosts."""
    try:
        with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as sock:
            sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
            sock.bind(("::", 0))
    except OSError:
        return False
    return True


async def connect_over_ipv4(host, port):
    """Ping WPT's HTTP/3 server, as its own startup check does, without IPv6."""
    import asyncio
    import ssl
    from aioquic.asyncio.protocol import QuicConnectionProtocol
    from aioquic.h3.connection import H3_ALPN
    from aioquic.quic.configuration import QuicConfiguration
    from aioquic.quic.connection import QuicConnection
    from webtransport.h3.webtransport_h3_server import _close_unusable_writer

    configuration = QuicConfiguration(alpn_protocols=H3_ALPN, is_client=True,
                                      server_name=host, verify_mode=ssl.CERT_NONE)
    loop = asyncio.get_running_loop()
    address = (await loop.getaddrinfo(host, port, family=socket.AF_INET, type=socket.SOCK_DGRAM))[0][4]
    transport, protocol = await loop.create_datagram_endpoint(
        lambda: QuicConnectionProtocol(QuicConnection(configuration=configuration),
                                       stream_handler=_close_unusable_writer),
        local_addr=("0.0.0.0", 0))
    try:
        protocol.connect(address)
        await protocol.wait_connected()
        await protocol.ping()
    finally:
        protocol.close()
        await protocol.wait_closed()
        transport.close()


def browser_processes(binary):
    """Find the mode flags of this runner's WebDrivers and count only their content processes."""
    shown = subprocess.check_output(["ps", "-axww", "-o", "pid=,ppid=,command="], text=True, errors="replace")
    browsers = {}
    children = []
    for line in shown.splitlines():
        fields = line.split(None, 2)
        if len(fields) != 3 or not fields[2].startswith(f"{binary} "):
            continue
        pid, parent, command = fields
        args = command[len(str(binary)):].split()
        if parent == str(os.getpid()) and any(arg.startswith("--webdriver=") for arg in args):
            browsers[pid] = tuple(arg for arg in args if arg in ("--single-process", "--multiprocess", "-M"))
        elif "--content-process" in args:
            children.append(parent)
    return set(browsers.values()), sum(parent in browsers for parent in children)


class Watch(threading.Thread):
    """Look for content processes, so that a flag without effect can't pass for a multiprocess run."""

    def __init__(self, binary):
        super().__init__(daemon=True)
        self.binary = binary
        self.most = 0
        self.flags = set()
        self.error = None
        self.done = threading.Event()

    def run(self):
        try:
            while not self.done.wait(1 if self.flags else 0.2):
                flags, count = browser_processes(self.binary)
                self.flags.update(flags)
                self.most = max(self.most, count)
        except (OSError, subprocess.SubprocessError) as error:
            self.error = error


def panics(log):
    """Count panics in a raw log.

    With --hard-fail any panic ends a single process. With --multiprocess only those of the script
    event loops do, because the constellation hears of them. Others would go unnoticed.
    """
    found = Counter()
    with log.open() as lines:
        for line in lines:
            entry = json.loads(line)
            if entry["action"] == "process_output" and PANIC.match(entry["data"]):
                found[entry["data"]] += 1
    return found


def main():
    # wptrunner workers put a different setup.py on sys.path.
    import servo_sanitizer
    from replay_servo import MEDIA, WEBRTC, binary_name, built_media, built_webrtc, default_webrtc, process_flags
    from servo_results import PROCESS_MODES, process_flag
    from servo_score import PINS, source_pins
    from setup import check_wpt

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="replay_servo.py directory")
    parser.add_argument("--wpt", type=Path, required=True, help="full clean WPT checkout")
    parser.add_argument("--series", type=Path, help="directory of the refreshed pins used for this build")
    parser.add_argument("--harness", choices=["servoprocess", "h2flow", "releaseactions", "reftestactions",
                                              "unhandledrejections"],
                        help="opt in to a separately pinned WPT runner or server patch")
    parser.add_argument("--stage", choices=["base", *(p["name"] for p in PINS["patches"])],
                        required=True)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--raw-log", type=Path,
                        help="also keep wptrunner's raw log, which holds the screenshots of "
                             "each reftest with an unexpected result")
    parser.add_argument("--processes", type=int)
    parser.add_argument("--timeout-multiplier", type=float,
                        help="lengthen WPT's timeouts, by 4 for --sanitizer unless this says otherwise")
    parser.add_argument("--sanitizer", choices=["asan", "tsan"],
                        help="run STAGE-asan or STAGE-tsan, which needs --raw-log to keep the sanitizer's reports")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--multiprocess", action="store_true",
                      help="run pages in content processes, and keep the browser's output beside the report")
    mode.add_argument("--process-mode", choices=PROCESS_MODES, help="require and verify a specific Servo process mode")
    parser.add_argument("--isolate", action="store_true", help="restart the browser for every focused URL")
    parser.add_argument("--webrtc", choices=WEBRTC,
                        help="WebRTC backend of the build to run, if it is not the default of replay_servo.py")
    parser.add_argument("--media-stack", choices=MEDIA, default="dummy",
                        help="media backend of the build to run")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--urls", type=Path)
    group.add_argument("--shard", type=int, choices=range(1, 7))
    group.add_argument("--check-process-mode", action="store_true", help="check the build's options without running WPT")
    args = parser.parse_args()
    if args.check_process_mode:
        if not args.process_mode or args.report or args.raw_log:
            parser.error("--check-process-mode needs --process-mode and takes no reports")
    elif not args.report:
        parser.error("Pass --report for a WPT run")
    if args.isolate and not args.urls:
        parser.error("--isolate needs --urls")
    if args.process_mode:
        args.multiprocess = args.process_mode == "process-per-site"

    out = args.out.resolve()
    engine = out / "servo"
    pins = json.loads((args.series / "pins.json").read_bytes()) if args.series else PINS
    if pins["wpt"] != PINS["wpt"] or args.stage not in source_pins(pins):
        parser.error("Wrong WPT pin or missing stage in the refreshed series")
    binary = engine / "target/release" / binary_name(
        args.stage, args.webrtc, pins, sanitizer=args.sanitizer, media_stack=args.media_stack)
    webrtc = args.webrtc or default_webrtc(args.stage, pins, sanitizer=args.sanitizer)
    if args.sanitizer and not args.raw_log:
        parser.error("--sanitizer needs --raw-log")
    if not binary.is_file():
        parser.error(f"Build {binary.name} first")
    # A build from before the default changed has the same name.
    if (built := built_webrtc(binary)) != webrtc:
        parser.error(f"{binary.name} has {built}, not {webrtc}. Build it again")
    # Builds with GStreamer had the plain name of their stage before.
    if (built := built_media(binary)) != args.media_stack:
        parser.error(f"{binary.name} has {built} media, not {args.media_stack}. Build it again")
    flags = process_flags(binary, args.multiprocess)
    usage = subprocess.run([binary, "--help"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if args.process_mode:
        flag = process_flag(args.stage, args.process_mode)
        supported = re.findall(rb"(?m)^[ \t]*(?:-\w,[ \t]*)?(--[\w-]+)(?=\s|$)", usage.stdout)
        if usage.returncode or flags != ([flag] if flag else []) or (flag and flag.encode() not in supported):
            parser.error(f"{binary.name} does not support {args.process_mode} as expected ({flag or 'legacy default'})")
        print(f"{args.stage}: {args.process_mode} ({flag or 'legacy default'})", file=sys.stderr)
        if args.check_process_mode:
            return
    if args.harness:
        from replay_servo_harness import check_harness
        wpt = check_harness(args.wpt.resolve(), PINS["wpt"], args.harness)
    else:
        wpt = check_wpt(args.wpt.resolve(), PINS["wpt"], full=True)
    report = args.report.resolve()
    # A failed observation must not leave a report the comparison accepts.
    output = report.with_name(report.name + ".partial") if args.process_mode else report
    log = report.with_suffix(".log")
    if args.process_mode and args.raw_log:
        log = args.raw_log.resolve()
    for path in [report, output, *([log] if args.multiprocess else [])]:
        if path.exists():
            parser.error(f"Report already exists at {path}")
    if args.raw_log and (args.raw_log.exists() or args.raw_log.resolve() in (report, output)):
        parser.error(f"Raw log needs its own unused path at {args.raw_log}")
    prefs = stage_prefs(out, args.stage, source_pins(pins)[args.stage]["servo"], required=bool(args.series))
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
        "--browser-version", args.stage, "--log-wptreport", str(output),
        "--log-mach=-", "--log-mach-level=warning",
        "--enable-webtransport-h3",
        "--processes", str(args.processes or (12 if args.shard else 6)),
    ]
    options += [f"--binary-arg={flag}" for flag in flags]
    if args.multiprocess:
        options += ["--log-raw", str(log)]
    if args.sanitizer:
        os.environ.update(servo_sanitizer.environment(os.environ))
    # A sanitizer build is slower, and naming the frames of a report takes seconds more.
    multiplier = args.timeout_multiplier or (4 if args.sanitizer else None)
    if multiplier:
        options += ["--timeout-multiplier", str(multiplier)]
    if args.raw_log and not (args.process_mode and args.multiprocess):
        options += ["--log-raw", str(args.raw_log.resolve())]
    if args.isolate:
        # WPT puts each URL in its own group and restarts the browser between groups.
        options += ["--fully-parallel"]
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
    # The runs of the other browsers use this time zone, and three test262 pages only pass in some.
    os.environ["TZ"] = "UTC"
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
        if args.multiprocess:
            info["multiprocess"] = True
        if args.process_mode:
            info["process_mode"] = args.process_mode
            info["process_flag"] = flag
        if args.isolate:
            info["isolated"] = True
        if args.sanitizer:
            info["sanitizer"] = args.sanitizer
        if webrtc != "rtc":
            info["webrtc"] = webrtc
        if args.media_stack != "dummy":
            info["media"] = args.media_stack
        return info

    wpttest.get_run_info = pinned_run_info
    servo.ServoBrowser.find_wpt_prefs = lambda self, logger: str(prefs)
    if not dual_stack():
        from webtransport.h3 import webtransport_h3_server
        webtransport_h3_server._connect_to_server = connect_over_ipv4
    with tempfile.TemporaryDirectory() as downloads:
        # Builds with this option save the downloads of tests, by default in the user's folder.
        if b"--download-dir" in usage.stdout:
            options.insert(-1, f"--binary-arg=--download-dir={downloads}")
        sys.argv[1:] = options
        if not (args.multiprocess or args.process_mode):
            return wptrunner.main()
        watch = Watch(binary)
        watch.start()
        try:
            status = wptrunner.main()
        finally:
            watch.done.set()
            watch.join()
    if watch.error:
        raise watch.error
    if args.multiprocess:
        for panic, times in panics(log).most_common():
            print(f"Panicked {times} times: {panic}", file=sys.stderr)
    if watch.flags != {tuple(flags)}:
        sys.exit(f"Expected Servo process flags {flags}, observed {watch.flags}")
    if args.multiprocess and not watch.most:
        sys.exit("No content process ran, so this was not a multiprocess run")
    if not args.multiprocess and watch.most:
        sys.exit("Content processes ran in single-process mode")
    print(f"Up to {watch.most} content processes ran at once", file=sys.stderr)
    if args.process_mode and not status:
        output.rename(report)
    return status


if __name__ == "__main__":
    sys.exit(main())
