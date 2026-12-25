"""Load popular sites in Servo and in the Mac's own WebKit, and rank them by how much they differ.

Run it on a Mac. Safari only takes a proxy from the system's settings, so the engine it uses is
driven through a small web view instead, built from servo/bench/safari/webview.swift.

WebKit first loads each home page once through mitmdump, which records every answer. Then both
browsers load the page from that recording, so they get the same bytes. The browsers can pick different
files for one picture, so --fill loads each page in Servo and adds what WebKit didn't ask for.

  servo_safari.py --record DIR
  servo_safari.py --fill DIR --servo CHECKOUT/target/release/STAGE
  servo_safari.py --replay DIR --servo CHECKOUT/target/release/STAGE --out PAGES --report run.json

--act FILE runs a script on both loaded pages before they are measured, to compare what they do. See
scroll.js and use.js in servo/bench/safari.

--repeat loads each page twice in WebKit, and compares WebKit with itself. That says how much a
page changes on its own. The recordings and pages hold other people's work. Keep them in .runs.
"""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from functools import cache
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time

import servo_browser
from servo_browser import Browser, WebDriverError
from servo_site_compare import layout, pixels
from servo_sites import free_port, recording, replay, sites, SITES, SIZE
from setup import ROOT

FOLDER = ROOT / "servo/bench/safari"
OBSERVE = ROOT / "servo/bench/site-compare/observe.js"
MEASURE = FOLDER / "measure.js"
# The web view has overlay scrollbars. Servo's take up 15px, which would move most boxes.
SCROLLBARS = "layout_css_scrollbars_enabled"
servo_browser.WINDOW = SIZE


def build(folder):
    program = folder / "webview"
    source = FOLDER / "webview.swift"
    if not program.exists() or program.stat().st_mtime < source.stat().st_mtime:
        subprocess.run(["swiftc", "-swift-version", "5", "-O", source, "-o", program], check=True)
    return program


def webkit(program, url, shot, port, limit, settle, act=None):
    done = subprocess.run([program, url, shot, MEASURE, "--proxy", str(port), "--observe", OBSERVE,
                           "--limit", str(limit), "--settle", str(settle),
                           *(["--act", act] if act else [])],
                          capture_output=True, text=True, timeout=limit + 60)
    if done.returncode:
        return {"status": "error", "error": "no answer"}
    record = json.loads(done.stdout)
    if "page" in record:
        record["page"] = json.loads(record["page"])
    if "act" in record:
        record["act"] = json.loads(record["act"])
    return record


@cache
def has_scrollbars(binary):
    """Older builds stop at a preference they don't know."""
    return SCROLLBARS.encode() in Path(binary).read_bytes()


def servo(binary, url, shot, port, certificate, limit, settle, act=None):
    with tempfile.TemporaryDirectory() as temp:
        scripts = Path(temp, "scripts")
        scripts.mkdir()
        shutil.copy(OBSERVE, scripts)
        log = shot.with_suffix(".log")
        args = [f"--userscripts={scripts}", "--hard-fail", "--config-dir", f"{temp}/config",
                f"--certificate-path={certificate}", f"--pref=network_http_proxy_uri=http://127.0.0.1:{port}",
                f"--pref=network_https_proxy_uri=http://127.0.0.1:{port}"]
        if has_scrollbars(binary):
            args.append(f"--pref={SCROLLBARS}=false")
        record = {"status": "load"}
        try:
            with Browser(binary, None, args, log, {"RUST_BACKTRACE": "1"}) as browser:
                browser.call("POST", "/timeouts", {"pageLoad": limit * 1000, "script": 20000})
                start = time.monotonic()
                try:
                    browser.call("POST", "/url", {"url": url}, limit + 10)
                except (WebDriverError, OSError) as error:
                    record = {"status": "timeout" if "time" in str(error).lower() else "error",
                              "error": str(error)[:200]}
                record["ms"] = round((time.monotonic() - start) * 1000)
                time.sleep(settle)
                try:
                    if act:
                        record["act"] = browser.run(act.read_text(), timeout=30)
                        time.sleep(settle)
                    record["page"] = browser.run(MEASURE.read_text(), timeout=30)
                    shot.write_bytes(base64.b64decode(browser.call("GET", "/screenshot", timeout=30)))
                except (WebDriverError, OSError) as error:
                    record["measured"] = str(error)[:200]
                if not browser.alive:
                    record["status"] = "crash"
        except WebDriverError as error:
            record = {"status": "error", "error": str(error)[:200]}
        return record


def record_site(program, url, folder, limit):
    """Load a page through a recording proxy."""
    port = free_port()
    mitmdump = Path(sys.executable).with_name("mitmdump")
    process = subprocess.Popen([mitmdump, "-q", "--listen-host", "127.0.0.1", "-p", str(port),
                                "-s", str(Path(__file__).with_name("servo_record.py")),
                                "--set", f"hardump={recording(folder, url)}",
                                "--set", f"confdir={folder / 'mitmproxy'}"],
                               stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)
    try:
        found = webkit(program, url, folder / f"{recording(folder, url).stem}.png", port, limit, 5)
    finally:
        process.send_signal(signal.SIGINT)
        try:
            process.wait(30)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
    entry = {"status": None, "loaded": found["status"]}
    if "error" in found:
        entry["error"] = found["error"]
    try:
        entries = json.loads(recording(folder, url).read_text())["log"]["entries"]
    except (OSError, ValueError):
        return {**entry, "answers": 0}
    # The page is the last answer before the first one that isn't a redirect.
    for item in entries:
        same = item["request"]["url"].split("#")[0].rstrip("/") == url.rstrip("/")
        if same or entry["status"] in (301, 302, 303, 307, 308):
            entry["status"] = item["response"]["status"]
        if entry["status"] and not 300 <= entry["status"] < 400:
            break
    return {**entry, "answers": len(entries), "text": len(found.get("page", {}).get("text", ""))}


def fill(args, url):
    """Load a recorded page in Servo, and add the answers that the recording lacks."""
    with tempfile.TemporaryDirectory() as temp:
        process, (port, certificate) = replay(args.fill, url, temp, fill="true")
        try:
            found = servo(args.servo, url, Path(temp, "servo.png"), port, certificate, args.limit, 5)
        finally:
            process.terminate()
            process.wait()
        return {"status": found["status"], **json.loads(Path(temp, "tally.json").read_text())}


def flat(page):
    return {name: item["box"] for name, item in page["boxes"].items() if not item["plain"]}


def compare(mine, theirs, shots):
    """Summarise a visit against WebKit's visit to the same page."""
    row = {"status": mine["status"], "ms": mine.get("ms")}
    if "page" not in mine or "page" not in theirs:
        return row
    page, other = mine["page"], theirs["page"]
    same, shared = layout(flat(page), flat(other))
    row.update(boxes=round(same, 3), shared=round(shared, 3),
               text=[len(page["text"]), len(other["text"])], height=[page["size"][1], other["size"][1]],
               errors=[len(page["errors"] or []), len(other["errors"] or [])],
               images=[sum(1 for image in each["images"] if image[1] and image[2]) for each in (page, other)])
    if "act" in mine or "act" in theirs:
        row["act"] = [mine.get("act"), theirs.get("act")]
    if all(shot.exists() for shot in shots):
        row["pixels"] = round(pixels(*shots), 3)
    return row


def visit(args, program, url, recorded):
    name = recording(args.replay, url).stem
    out = args.out / name
    out.mkdir(parents=True, exist_ok=True)
    row = {"url": url, "recorded": recorded}
    with tempfile.TemporaryDirectory() as temp:
        process, (port, certificate) = replay(args.replay, url, temp)
        try:
            shots = {each: out / f"{each}.png" for each in ("servo", "safari", "again")}
            for shot in shots.values():
                shot.unlink(missing_ok=True)
            with ThreadPoolExecutor(3) as pool:
                rest = args.limit, args.settle, args.act
                jobs = {"servo": pool.submit(servo, args.servo, url, shots["servo"], port, certificate, *rest),
                        "safari": pool.submit(webkit, program, url, shots["safari"], port, *rest)}
                if args.repeat:
                    jobs["again"] = pool.submit(webkit, program, url, shots["again"], port, *rest)
                found = {each: job.result() for each, job in jobs.items()}
        finally:
            process.terminate()
            process.wait()
    (out / "records.json").write_text(json.dumps({"url": url, **found}))
    row["safari"] = {"status": found["safari"]["status"]}
    for each in found.keys() - {"safari"}:
        row[each] = compare(found[each], found["safari"], (shots[each], shots["safari"]))
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sites", type=Path, default=SITES)
    parser.add_argument("--only", help="load only sites whose address holds this")
    parser.add_argument("--record", type=Path, metavar="DIR")
    parser.add_argument("--fill", type=Path, metavar="DIR")
    parser.add_argument("--replay", type=Path, metavar="DIR")
    parser.add_argument("--servo", type=Path)
    parser.add_argument("--out", type=Path, help="private folder for screenshots and page details")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--limit", type=int, default=30, help="seconds a page has to load")
    parser.add_argument("--settle", type=float, default=3, help="seconds to wait after load")
    parser.add_argument("--jobs", type=int, default=4, help="sites to load at once")
    parser.add_argument("--act", type=Path, metavar="FILE", help="script to run on the loaded page")
    parser.add_argument("--repeat", action="store_true")
    args = parser.parse_args()
    folder = args.record or args.fill or args.replay
    if not folder or args.fill and not args.servo or args.replay and not (args.servo and args.out and args.report):
        parser.error("give --record, --fill with --servo, or --replay with --servo, --out and --report")
    folder.mkdir(parents=True, exist_ok=True)
    program = build(folder)
    urls = [url for url in sites(args.sites) if not args.only or any(part in url for part in args.only.split(","))]
    index = folder / "index.json"
    known = json.loads(index.read_text()) if index.exists() else {}

    def one(url):
        try:
            if args.record:
                found = record_site(program, url, folder, args.limit)
            elif args.fill:
                found = fill(args, url)
            else:
                found = visit(args, program, url, known.get(url))
        except Exception as error:
            found = {"url": url, "failed": repr(error)[:200]}
        print(url, json.dumps({key: value for key, value in found.items() if key != "url"}), flush=True)
        return found

    with ThreadPoolExecutor(args.jobs) as pool:
        rows = list(pool.map(one, urls))
    if args.record:
        index.write_text(json.dumps({**known, **dict(zip(urls, rows))}, indent=1) + "\n")
    elif args.replay:
        report = {"date": datetime.now(timezone.utc).date().isoformat(), "sites": rows}
        args.report.write_text(json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    main()
