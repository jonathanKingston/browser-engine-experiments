"""Load a sample of popular sites in Servo and other browsers, and count what loads.

Live sites change between visits and turn away browsers they don't know, above all from
a data centre. So Chrome first loads each home page once and records every answer. Each
browser then loads the page from that recording, at the same time, in a new process
driven through WebDriver. Chrome is the reference: a site counts only when Chrome was
let in and shows text again from the recording.

  servo_sites.py --record DIR --browser chrome=/usr/bin/google-chrome
  servo_sites.py --replay DIR --browser servo=CHECKOUT/target/release/STAGE \\
      --browser chrome=/usr/bin/google-chrome --browser firefox=/usr/bin/firefox --report run.json
  servo_sites.py --summary run.json
  servo_sites.py --save STAGE run.json

Without --replay the browsers visit the live sites. Recording needs the playwright
package and replaying needs mitmdump. A browser named chrome or firefox needs
chromedriver or geckodriver on the path. Any other name is a Servo build. A saved report
names the patched build servo, and counts an upstream build named nightly beside it.

The recordings hold other people's pages. Keep them out of the repository.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import http.client
import json
import multiprocessing
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit

from replay_servo import process_flags
from servo_fuzz import signature
from servo_score import DATA, PINS, RESULTS

SITES = DATA / "sites.txt"
REPLAY = Path(__file__).with_name("servo_replay.py")
SAVED = RESULTS / "sites.json"
SIZE = (1280, 800)
STATUSES = ("load", "timeout", "crash", "error")
GRACE = 10  # Seconds past the limit before a browser that hasn't answered counts as hung.
DRIVERS = {"chrome": "chromedriver", "firefox": "geckodriver"}
# What the page holds once loading stops. The text is what a reader could select.
# Servo answers a failed load with a page of its own, and so does Chrome for some failures.
# Firefox answers those with an error.
STATS = r"""const text = document.body ? document.body.innerText : "";
const root = document.documentElement;
const failed = "Could not load the requested page: ";
const failure = location.protocol == "chrome-error:" ? "net::" + (/ERR_\w+/.exec(text) || ["ERR_FAILED"])[0]
    : document.title == "Error loading page" && text.startsWith(failed) ? text.slice(failed.length)
    : document.title == "Certificate error" && document.getElementById("allow") ? "certificate" : null;
return {elements: document.getElementsByTagName("*").length, text: text.length,
        height: root ? root.scrollHeight : 0, host: location.host, failure};"""


def sites(path=SITES):
    return [line for line in path.read_text().splitlines() if line and not line.startswith("#")]


def free_port():
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        return server.getsockname()[1]


def recording(folder, url):
    return folder / f"{urlsplit(url).hostname}.har"


def capture(chrome, url, folder, limit, found):
    """Load one site in a new Chrome and keep every answer as a HAR file. Put how the load went in a queue."""
    # Its own group, so that stopping this process stops the ones it starts.
    os.setsid()
    from playwright.sync_api import Error, sync_playwright

    with sync_playwright() as playwright:
        # Sites treat a headless browser differently, so use a window when there is a display.
        browser = playwright.chromium.launch(executable_path=str(chrome), headless=not os.environ.get("DISPLAY"))
        # A service worker would answer requests before the recorder sees them.
        context = browser.new_context(record_har_path=recording(folder, url), record_har_content="embed",
                                      service_workers="block", viewport=dict(zip(("width", "height"), SIZE)))
        answers = []
        context.on("response", answers.append)
        entry = {"status": None}
        try:
            page = context.new_page()
            response = page.goto(url, wait_until="load", timeout=limit * 1000)
            entry["status"] = response and response.status
            # Pages go on asking for more after they load.
            page.wait_for_timeout(3000)
        except Error as error:
            entry["error"] = error.message.split("\n")[0][:80]
        context.close()
        browser.close()
    found.put({**entry, "answers": len(answers)})


def record(chrome, urls, folder, limit, capture=capture):
    """Record each site in Chrome.

    Now and then the recorder hangs on a site, whatever limit the page has. So each site has its own process, which is
    stopped after four times the limit and tried once more. A site that hangs twice is kept without answers.
    """
    folder.mkdir(parents=True, exist_ok=True)
    index = {}
    processes = multiprocessing.get_context("spawn")
    for number, url in enumerate(urls, 1):
        for _ in range(2):
            found = processes.Queue()
            process = processes.Process(target=capture, args=(chrome, url, folder, limit, found))
            process.start()
            process.join(limit * 4)
            if process.exitcode is None:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    process.kill()
                process.join()
            elif process.exitcode:
                raise RuntimeError(f"Chrome can't record {url}")
            else:
                index[url] = found.get(timeout=10)
                break
        else:
            recording(folder, url).write_text('{"log": {"entries": []}}')
            index[url] = {"status": None, "error": "The recorder hung", "answers": 0}
        print(f"{number}/{len(urls)}", url, *index[url].values(), flush=True)
    (folder / "index.json").write_text(json.dumps(index, indent=1) + "\n")


def replay(folder, url, temp, **extra):
    """Start a proxy that answers from a site's recording. Return it with its port and certificate."""
    port = free_port()
    settings = {"recording": recording(folder, url), "tally": f"{temp}/tally.json", "confdir": folder / "mitmproxy",
                # Make certificates from the host a browser asks for, without asking the real site.
                "connection_strategy": "lazy", "upstream_cert": "false", **extra}
    # mitmdump is often installed beside this interpreter, in a virtual environment.
    mitmdump = shutil.which("mitmdump", path=os.pathsep.join([str(Path(sys.executable).parent), os.environ["PATH"]]))
    tally = Path(settings["tally"])
    tally.unlink(missing_ok=True)
    process = subprocess.Popen([mitmdump, "-q", "--listen-host", "127.0.0.1", "-p", str(port), "-s", str(REPLAY),
                                *(part for item in settings.items() for part in ("--set", "{}={}".format(*item)))],
                               stdin=subprocess.DEVNULL)
    # The proxy listens before it has read the recording, and writes its tally once it has.
    for _ in range(600):
        with socket.socket() as probe:
            if process.poll() is not None or tally.exists() and not probe.connect_ex(("127.0.0.1", port)):
                break
        time.sleep(0.2)
    else:
        process.kill()
        process.wait()
    if process.poll() is not None:
        raise RuntimeError(f"mitmdump can't replay {url}")
    return process, (port, settings["confdir"] / "mitmproxy-ca-cert.pem")


def launch(name, binary, port, temp, proxy=None):
    """Return the command that serves WebDriver for a browser, and its capabilities.

    A proxy is a replay's port and certificate. The browser then sends every request there.
    """
    width, height = SIZE
    address = proxy and f"127.0.0.1:{proxy[0]}"
    through = {"acceptInsecureCerts": True,
               "proxy": {"proxyType": "manual", "httpProxy": address, "sslProxy": address}} if proxy else {}
    if name == "chrome":
        args = ["--headless=new", "--no-sandbox", "--mute-audio", f"--window-size={width},{height}",
                # Local pages go through the proxy too.
                *(["--proxy-bypass-list=<-loopback>"] if proxy else [])]
        return [DRIVERS[name], f"--port={port}"], {"goog:chromeOptions": {"binary": str(binary), "args": args},
                                                  **through}
    if name == "firefox":
        options = {"binary": str(binary), "args": ["-headless", f"--width={width}", f"--height={height}"],
                   "prefs": {"network.proxy.allow_hijacking_localhost": True} if proxy else {}}
        return [DRIVERS[name], "--port", str(port)], {"moz:firefoxOptions": options, **through}
    # The fuzzer's flags. It also starts a browser for each page, and a panic ends the process.
    return [str(binary), *process_flags(binary), f"--webdriver={port}", "--headless", "--hard-fail", "--temporary-storage",
            "--enable-experimental-web-platform-features", "--config-dir", f"{temp}/config",
            "--window-size", f"{width}x{height}",
            *([f"--certificate-path={proxy[1]}", f"--pref=network_http_proxy_uri=http://{address}",
               f"--pref=network_https_proxy_uri=http://{address}"] if proxy else []), "about:blank"], {}


def command(port, method, path, body=None, limit=10):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=limit)
    try:
        connection.request(method, path, None if body is None else json.dumps(body),
                           {"Content-Type": "application/json"})
        response = connection.getresponse()
        return response.status, json.loads(response.read())["value"]
    finally:
        connection.close()


def drive(process, port, capabilities, url, limit):
    """Open a session, load the page and read what it holds."""
    for _ in range(150):
        try:
            command(port, "GET", "/status", limit=2)
            break
        except (OSError, ValueError):
            if process.poll() is not None:
                return {"status": "crash"}
            time.sleep(0.2)
    else:
        return {"status": "error", "error": "no WebDriver"}
    session = None
    try:
        status, value = command(port, "POST", "/session", {"capabilities": {"alwaysMatch": capabilities}}, 60)
        if status != 200:
            return {"status": "error", "error": value["error"]}
        session = "/session/" + value["sessionId"]
        # A browser that enforces the limit answers with a timeout error and keeps the page.
        command(port, "POST", session + "/timeouts", {"pageLoad": limit * 1000})
        start = time.monotonic()
        status, value = command(port, "POST", session + "/url", {"url": url}, limit + GRACE)
        result = {"status": "load", "ms": round((time.monotonic() - start) * 1000)}
        if status != 200:
            message = value.get("message", "")
            if "crash" in message.lower():
                return {"status": "crash"}
            if value["error"] != "timeout":
                # Chrome and Firefox name the network error in the message.
                reason = re.search(r"net::\w+|(?<=[?&]e=)\w+", message)
                return {"status": "error", "error": reason[0] if reason else value["error"]}
            result = {"status": "timeout"}
        status, value = command(port, "POST", session + "/execute/sync", {"script": STATS, "args": []})
        if status == 200:
            failure = value.pop("failure", None)
            result.update(value)
            if failure is not None:
                result = {"status": "error", "error": failure[:200]}
        # Catch a panic in the last paint or a worker.
        time.sleep(0.5)
        return {"status": "crash"} if process.poll() is not None else result
    except TimeoutError:
        return {"status": "timeout"}
    except (OSError, ValueError):
        # A panic takes a moment to end the process.
        try:
            process.wait(2)
            return {"status": "crash"}
        except subprocess.TimeoutExpired:
            return {"status": "error", "error": "no answer"}
    finally:
        if session and process.poll() is None:
            try:
                command(port, "DELETE", session, limit=5)
            except (OSError, ValueError):
                pass


def visit(name, binary, url, limit, proxy=None):
    """Load one page in a new browser process and say how it went."""
    with tempfile.TemporaryDirectory() as temp:
        line, capabilities = launch(name, binary, port := free_port(), temp, proxy)
        log = Path(temp) / "log"
        with log.open("wb") as out:
            process = subprocess.Popen(line, stdout=out, stderr=out, stdin=subprocess.DEVNULL,
                                       start_new_session=True, env={**os.environ, "RUST_BACKTRACE": "1"})
            try:
                result = drive(process, port, capabilities, url, limit)
            finally:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
        if result["status"] == "crash" and (found := signature(log.read_text(errors="replace"))):
            result["signature"] = found
    return result


def run(browsers, urls, limit, folder=None):
    """Visit every site in every browser. The browsers load a site at the same time.

    With a folder of recordings, they load each site from its recording and not from the network.
    """
    rows = []
    recorded = json.loads((folder / "index.json").read_text()) if folder else {}
    with ThreadPoolExecutor(len(browsers)) as pool, tempfile.TemporaryDirectory() as temp:
        for number, url in enumerate(urls, 1):
            row = {"url": url}
            proxy = None
            if folder:
                row["recorded"] = recorded[url]
                server, proxy = replay(folder, url, temp)
            try:
                row["visits"] = dict(zip(browsers, pool.map(
                    lambda name: visit(name, browsers[name], url, limit, proxy), browsers)))
            finally:
                if folder:
                    # The proxy writes its tally as it stops.
                    server.terminate()
                    server.wait()
                    row["replayed"] = json.loads(Path(temp, "tally.json").read_text())
            rows.append(row)
            print(f"{number}/{len(urls)}", url,
                  *(f"{name}={found['status']}" for name, found in row["visits"].items()), flush=True)
    return rows


def version(binary):
    try:
        done = subprocess.run([binary, "--version"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout.strip().split("\n")[0]


def check(data):
    """Reject a report that isn't one visit to every sampled site in Servo and Chrome."""
    names = data["browsers"].keys()
    if not {"servo", "chrome"} <= names:
        raise ValueError("A saved report needs the browsers servo and chrome")
    if [site["url"] for site in data["sites"]] != sites():
        raise ValueError(f"The report doesn't visit the sites in {SITES.name}, in order")
    for site in data["sites"]:
        visits = site["visits"]
        if visits.keys() != names or any(found["status"] not in STATUSES for found in visits.values()):
            raise ValueError(f"Missing or unknown results for {site['url']}")


def shows(found, chrome):
    """Whether a visit ended with at least half the text Chrome ended with."""
    return found["status"] == "load" and 2 * found.get("text", 0) >= chrome.get("text", 0)


def reached(site):
    """Whether the site let Chrome in when it was recorded, and Chrome loads it with text to compare."""
    status = site.get("recorded", {"status": 200})["status"]
    chrome = site["visits"]["chrome"]
    return chrome["status"] == "load" and chrome.get("text", 0) > 0 and status is not None and status < 400


def counts(data):
    """Count each browser's outcomes, and the sites where it shows what Chrome shows or gets stuck.

    Chrome is the reference. A site it can't load from this machine says nothing about the others.
    A recording of a site that kept Chrome out can redirect to itself, so a hang on it isn't the site's.
    """
    reference = [site["visits"] for site in data["sites"] if reached(site)]
    rows = {}
    for name in data["browsers"]:
        statuses = Counter(site["visits"][name]["status"] for site in data["sites"])
        rows[name] = {**{status: statuses[status] for status in STATUSES},
                      "shown": sum(shows(visits[name], visits["chrome"]) for visits in reference),
                      "stuck": sum(visits[name]["status"] in ("crash", "timeout") for visits in reference)}
    return {"sites": len(data["sites"]), "reference": len(reference), "browsers": rows}


def encode(data):
    """Write one site per line, so a new run reads as a list of changed sites."""
    head = json.dumps({key: value for key, value in data.items() if key != "sites"}, indent=1)
    rows = ",\n".join("  " + json.dumps(site, separators=(",", ":")) for site in data["sites"])
    return f'{head[:-2]},\n "sites": [\n{rows}\n ]\n}}\n'


def save(path, stage, report):
    if stage not in [patch["name"] for patch in PINS["patches"]]:
        raise ValueError(f"No stage named {stage}")
    data = {"stage": stage, **json.loads(report.read_text())}
    check(data)
    path.write_text(encode(data))


def load(path=SAVED):
    """Return the saved run with its counts, or None before the first run is saved.

    Each site says whether Chrome reached it, and each visit whether it shows what Chrome shows.
    """
    if not path.exists():
        return None
    data = json.loads(path.read_text())
    check(data)
    for site in data["sites"]:
        site["reached"] = reached(site)
        for found in site["visits"].values():
            found["shown"] = site["reached"] and shows(found, site["visits"]["chrome"])
    return {**data, "counts": counts(data)}


def summary(data):
    """Describe a run in Markdown: the counts, then the sites Servo didn't show."""
    found = counts(data)
    lines = [f"### Sites on {data['date']}", "",
             f"{found['sites']} sites, one visit each on {data['platform']}, with {data['limit']} seconds to load. "
             + ("Each browser loaded the answers Chrome recorded. " if "recorded" in data["sites"][0] else "")
             + f"Chrome shows text on {found['reference']} that let it in.", "",
             "| Browser | Version | Loaded | Timed out | Crashed | Failed | Shows half of Chrome's text |",
             "|---|---|---:|---:|---:|---:|---:|"]
    for name, row in found["browsers"].items():
        lines.append(f"| {name} | {data['browsers'][name]} | " + " | ".join(str(row[key]) for key in STATUSES)
                     + f" | {row['shown']} of {found['reference']} |")
    names = [name for name in ("servo", "nightly") if name in data["browsers"]]
    for name in names:
        lines += ["", f"Sites Chrome loaded that {name} didn't show, with the characters of text in each:", "",
                  f"| Site | {name} | Chrome |", "|---|---|---:|"]
        for site in data["sites"]:
            mine, chrome = site["visits"][name], site["visits"]["chrome"]
            if reached(site) and not shows(mine, chrome):
                detail = mine.get("text", mine.get("signature", mine.get("error", "")))
                lines.append(f"| {site['url']} | {mine['status']} {detail} | {chrome.get('text', '')} |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--browser", action="append", default=[], metavar="NAME=PATH")
    parser.add_argument("--sites", type=Path, default=SITES, help="a list of URLs to visit instead of the sample")
    parser.add_argument("--limit", type=int, default=30, help="seconds a page has to load")
    parser.add_argument("--record", type=Path, metavar="DIR", help="record each site with the browser chrome")
    parser.add_argument("--replay", type=Path, metavar="DIR", help="load each site from its recording")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--summary", type=Path, metavar="REPORT")
    parser.add_argument("--save", nargs=2, metavar=("STAGE", "REPORT"))
    args = parser.parse_args()
    browsers = {name: Path(path).resolve() for name, path in (item.split("=", 1) for item in args.browser)}
    if args.save:
        save(SAVED, args.save[0], Path(args.save[1]))
    elif args.summary:
        print(summary(json.loads(args.summary.read_text())))
    elif args.record:
        record(browsers["chrome"], sites(args.sites), args.record, args.limit)
    elif browsers and args.report:
        data = {"date": datetime.now(timezone.utc).date().isoformat(),
                "platform": f"{platform.system()} {platform.machine()}", "limit": args.limit,
                "browsers": {name: version(path) for name, path in browsers.items()},
                "sites": run(browsers, sites(args.sites), args.limit, args.replay)}
        args.report.write_text(encode(data))
    else:
        parser.error("give --record, --browser and --report, --summary or --save")


if __name__ == "__main__":
    main()
