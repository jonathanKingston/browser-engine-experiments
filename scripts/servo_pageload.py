"""Time page loads of recorded sites in Servo, Chrome and Firefox.

Live sites change between visits, so the pages come from recordings: the desktop
page-load set of Firefox's raptor tests. mitmproxy answers every request from a
recording, with the playback script and options raptor uses. Each sample loads
the page in a new browser with a new profile, driven over WebDriver.

servo/pageload.json pins each recording and tool by size and SHA-512. They are
fetched when a run needs them and never kept in this repository.
"""
import argparse
import base64
from datetime import date
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import statistics
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile

from servo_score import DATA, PINS, REBASES, RESULTS
# The sample of popular sites already talks to a WebDriver server.
from servo_sites import command as send, free_port
from setup import ROOT, git

# The timing harness already knows how to start each browser for a measurement.
sys.path.insert(0, str(DATA / "bench" / "compare"))
from perfrun import BROWSERS, FIREFOX_PREFS, H, W, browser_env, browser_path, browser_prefs, pref_args  # noqa: E402

LIST = DATA / "pageload.json"
SAVED = RESULTS / "pageload" / "run.json"
CACHE = ROOT / ".runs" / "pageload"
REPLAYED = DATA / "bench" / "compare" / "replayed.py"
# Mozilla's file server answers a public file by its digest.
TOOLTOOL = "https://tooltool.mozilla-releng.net/sha512/"
SOURCE = "https://raw.githubusercontent.com/mozilla-firefox/firefox/"
TESTS = "testing/raptor/raptor/tests/tp6/desktop/browsertime-tp6.toml"
RECORDINGS = "testing/raptor/raptor/tooltool-manifests/playback"
MITM = "testing/mozbase/mozproxy/mozproxy/backends/mitm"
PLAYBACK = MITM + "/scripts/alt-serverplayback.py"
# The options raptor gives these mitmproxy versions with that script, from start_mitmproxy
# in mitm.py beside it. Unrecorded requests get a 404 and nothing reaches the network.
VERSIONS = ("8.1.1", "11.0.0", "12.2.1")
OPTIONS = ("websocket=false", "connection_strategy=lazy", "alt_server_replay_nopop=true",
           "alt_server_replay_kill_extra=true", "alt_server_replay_order_reversed=true",
           "tls_version_client_min=TLS1_2")
# Tooltool's names for the machines mitmproxy is pinned for.
SYSTEMS = ("linux64", "osx", "osx-arm64")
NAMES = ("servo", "chrome", "firefox")
DRIVERS = {"chrome": "chromedriver", "firefox": "geckodriver"}
METRICS = {"load": "Load", "fcp": "First contentful paint", "lcp": "Largest contentful paint"}
# Runs in the page after it has loaded and settled. Times are milliseconds from the start
# of the navigation.
REPORT = """
const done = arguments[arguments.length - 1];
const entry = performance.getEntriesByType("navigation")[0];
const old = performance.timing;
const at = (name) => entry && entry[name] ? entry[name] : old[name] ? old[name] - old.navigationStart : null;
const result = {
  url: location.href, title: document.title, response: at("responseStart"), load: at("loadEventEnd"),
  elements: document.getElementsByTagName("*").length,
  height: document.documentElement ? document.documentElement.scrollHeight : 0,
};
for (const paint of performance.getEntriesByType("paint")) result[paint.name] = paint.startTime;
let sent = false;
const send = () => { if (!sent) { sent = true; done(result); } };
const types = window.PerformanceObserver && PerformanceObserver.supportedEntryTypes || [];
if (types.includes("largest-contentful-paint")) {
  new PerformanceObserver((list) => {
    const entries = list.getEntries();
    result.lcp = entries[entries.length - 1].startTime;
    send();
  }).observe({type: "largest-contentful-paint", buffered: true});
  // A page with nothing to paint never gets an entry.
  setTimeout(send, 1000);
} else {
  send();
}
"""


def entry(manifest):
    """The one public file a tooltool manifest names."""
    [file] = json.loads(manifest.read_text())
    if file["algorithm"] != "sha512" or file.get("visibility") != "public":
        raise ValueError(f"{manifest.name} does not name a public file by SHA-512")
    if Path(file["filename"]).name != file["filename"]:
        raise ValueError(f"{manifest.name} names a path, not a file")
    return {key: file[key] for key in ("filename", "size", "digest")}


def pin(checkout, revision):
    """Read the sites, their recordings and the replay tools from a Firefox checkout."""
    import tomllib  # Python 3.11. Only this step needs it.

    tests = tomllib.loads((checkout / TESTS).read_text())
    defaults = tests.pop("DEFAULT")
    sites = []
    for name, test in sorted(tests.items()):
        test = {**defaults, **test}
        if (test["type"], test["playback"]) != ("pageload", "mitmproxy") or test["use_live_sites"]:
            raise ValueError(f"{name} is not a page load from a recording")
        if test["playback_version"] not in VERSIONS:
            raise ValueError(f"{name} replays with mitmproxy {test['playback_version']}, which takes other options")
        manifest = test["playback_pageset_manifest"].replace("{subtest}", name)
        sites.append({"name": name, "url": test["test_url"], "mitmproxy": test["playback_version"],
                      **entry(checkout / RECORDINGS / manifest)})
    tools = {}
    for version in sorted({site["mitmproxy"] for site in sites}):
        manifests = {system: checkout / MITM / "manifests" / f"mitmproxy-rel-bin-{version}-{system}.manifest"
                     for system in SYSTEMS}
        tools[version] = {system: entry(path) for system, path in manifests.items() if path.exists()}
    script = (checkout / PLAYBACK).read_bytes()
    return {"firefox": revision,
            "playback": {"filename": Path(PLAYBACK).name, "size": len(script),
                         "digest": hashlib.sha512(script).hexdigest()},
            "mitmproxy": tools, "sites": sites}


def verified(path, file):
    """Whether path holds exactly the bytes a pin names."""
    if not path.is_file() or path.stat().st_size != file["size"]:
        return False
    digest = hashlib.sha512()
    with path.open("rb") as stream:
        while block := stream.read(1 << 20):
            digest.update(block)
    return digest.hexdigest() == file["digest"]


def fetch(url, file, directory):
    """Download a pinned file unless a verified copy is there. Keep nothing that differs."""
    path = directory / file["filename"]
    if verified(path, file):
        return path
    directory.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    try:
        with urllib.request.urlopen(url, timeout=120) as response, part.open("wb") as out:
            # One byte past the pinned size is enough to see that the file is wrong.
            left = file["size"] + 1
            while left and (block := response.read(min(left, 1 << 20))):
                out.write(block)
                left -= len(block)
        if not verified(part, file):
            raise ValueError(f"{url} is not the pinned {file['filename']}")
        part.replace(path)
    finally:
        part.unlink(missing_ok=True)
    return path


def recording(archive, directory):
    """Extract the mitmproxy flow file of a recording and nothing else in the archive."""
    with zipfile.ZipFile(archive) as bundle:
        names = [name for name in bundle.namelist() if name.endswith(".mp")]
        if len(names) != 1:
            raise ValueError(f"{archive.name} has {len(names)} flow files")
        flows = directory / "recording.mp"
        with bundle.open(names[0]) as source, flows.open("wb") as out:
            shutil.copyfileobj(source, out)
    return flows


def system():
    machine = platform.machine().lower()
    if sys.platform.startswith("linux") and machine in ("x86_64", "amd64"):
        return "linux64"
    if sys.platform == "darwin":
        return "osx-arm64" if machine == "arm64" else "osx"
    return None


def mitmdump(version, pins, cache):
    """Fetch and unpack the mitmproxy release that raptor replays with."""
    file = pins["mitmproxy"][version].get(system())
    if file is None:
        raise ValueError(f"No mitmproxy {version} is pinned for this machine. Pass --mitmdump {version}=PATH.")
    directory = cache / f"mitmproxy-{version}"
    app = "mitmproxy.app/Contents/MacOS/" if sys.platform == "darwin" else ""
    if not directory.exists():
        archive = fetch(TOOLTOOL + file["digest"], file, cache)
        unpacked = Path(tempfile.mkdtemp(dir=cache))
        try:
            with tarfile.open(archive) as bundle:
                bundle.extractall(unpacked, filter="data")
            unpacked.rename(directory)
        finally:
            shutil.rmtree(unpacked, ignore_errors=True)
    return directory / app / "mitmdump"


def stop(process):
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait()


def playback_command(binary, script, flows, port, directory):
    options = [*OPTIONS, f"alt_server_replay={flows}",
               # Each run gets its own certificate authority, outside the home directory.
               f"confdir={directory / 'conf'}", f"replayed_log={directory / 'replayed.jsonl'}"]
    # mitmproxy calls its scripts in this order. Ours respells a request before raptor's matches it.
    return [str(binary), "--listen-host", "127.0.0.1", "--listen-port", str(port),
            *(part for option in options for part in ("--set", option)),
            "--scripts", str(REPLAYED), "--scripts", str(script)]


class Playback:
    """A mitmdump that answers every request from one recording."""

    def __init__(self, binary, script, flows, directory):
        self.port = free_port()
        self.proxy = f"127.0.0.1:{self.port}"
        self.certificate = directory / "conf" / "mitmproxy-ca-cert.pem"
        self.log = directory / "replayed.jsonl"
        self.output = directory / "mitmdump.log"
        self.command = playback_command(binary, script, flows, self.port, directory)

    def __enter__(self):
        self.log.touch()
        with self.output.open("wb") as output:
            self.process = subprocess.Popen(self.command, stdout=output, stderr=subprocess.STDOUT,
                                            env=browser_env(), start_new_session=True)
        end = time.monotonic() + 180
        while not self.ready():
            if self.process.poll() is not None or time.monotonic() > end:
                stop(self.process)
                tail = self.output.read_bytes()[-2000:].decode("utf-8", "replace")
                raise RuntimeError(f"mitmdump did not start replaying:\n{tail}")
            time.sleep(0.25)
        return self

    def __exit__(self, *error):
        stop(self.process)

    def ready(self):
        """Once the recording is loaded, a request it lacks gets a 404 and no lookup."""
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            connection.request("GET", "http://pageload.invalid/")
            return connection.getresponse().status == 404 and self.certificate.exists()
        except OSError:
            return False
        finally:
            connection.close()

    def position(self):
        return self.log.stat().st_size

    def since(self, position):
        """The requests answered after a position in the log."""
        with self.log.open("rb") as log:
            log.seek(position)
            return [json.loads(line) for line in log.read().splitlines()]


class WebDriverError(Exception):
    def __init__(self, code, message):
        super().__init__(f"{code}: {message}")
        self.code = code


class Driver:
    """The few WebDriver commands a page load needs."""

    def __init__(self, port):
        self.port = port
        self.session = ""

    def command(self, method, path, body=None, timeout=60):
        status, value = send(self.port, method, self.session + path, body, timeout)
        if status != 200:
            raise WebDriverError(value.get("error") or "unknown error", value.get("message"))
        return value

    def start(self, process, capabilities):
        """Wait for the server, then open a session."""
        end = time.monotonic() + 60
        while True:
            try:
                if self.command("GET", "/status", timeout=5).get("ready", True):
                    break
            except (OSError, ValueError, WebDriverError):
                pass
            if process.poll() is not None or time.monotonic() > end:
                raise OSError("The WebDriver server did not start")
            time.sleep(0.1)
        created = self.command("POST", "/session", {"capabilities": {"alwaysMatch": capabilities}}, timeout=120)
        self.session = "/session/" + created["sessionId"]


def firefox_prefs():
    """The preferences the timing harness gives Firefox: no telemetry or updates, exact timers."""
    found = re.findall(r'^user_pref\("([^"]+)", (.+)\);$', FIREFOX_PREFS.read_text(), re.M)
    return {name: json.loads(value) for name, value in found}


def servo_command(binary, port, profile, proxy, certificate, extra=()):
    """Servo trusts the replay's certificate authority, for this process only, and checks as usual."""
    return [str(binary), "--headless", f"--window-size={W}x{H}", "--temporary-storage", f"--config-dir={profile}",
            "--enable-experimental-web-platform-features", f"--webdriver={port}",
            f"--certificate-path={certificate}", *extra,
            "--pref", f"network_http_proxy_uri=http://{proxy}", "--pref", f"network_https_proxy_uri=http://{proxy}",
            # Servo only reports largest contentful paint with this preference.
            "--pref", "largest_contentful_paint_enabled", "about:blank"]


def capabilities(name, binary, proxy):
    """Chrome and Firefox get the proxy and its certificates through WebDriver, for one session."""
    if name == "servo":
        return {}
    shared = {"acceptInsecureCerts": True,
              "proxy": {"proxyType": "manual", "httpProxy": proxy, "sslProxy": proxy}}
    if name == "chrome":
        # Chrome refuses to run its sandbox as root.
        root = ["--no-sandbox"] if hasattr(os, "geteuid") and os.geteuid() == 0 else []
        return {**shared, "goog:chromeOptions": {
            "binary": str(binary), "args": ["--headless=new", f"--window-size={W},{H}",
                                             "--use-mock-keychain", "--password-store=basic", *root]}}
    return {**shared, "moz:firefoxOptions": {
        "binary": str(binary), "args": ["-headless", "--window-size", f"{W},{H}"], "prefs": firefox_prefs()}}


def fit(client):
    """Give the page a W by H viewport. A window's own size includes the browser's frame."""
    script = {"script": "return [innerWidth, innerHeight]", "args": []}
    width, height = client.command("POST", "/execute/sync", script)
    if (width, height) != (W, H):
        rect = client.command("GET", "/window/rect")
        client.command("POST", "/window/rect", {"width": rect["width"] + W - width,
                                                "height": rect["height"] + H - height})
    return client.command("POST", "/execute/sync", script)


def same_page(first, second):
    one, two = urllib.parse.urlsplit(first), urllib.parse.urlsplit(second)
    return (one.scheme, one.netloc, one.path or "/", one.query) == (two.scheme, two.netloc, two.path or "/", two.query)


def sample(name, binary, driver, url, playback, timeout, settle, screenshot=None, extra=()):
    """Load one page in a new browser with a new profile, and return what it reports."""
    profile = Path(tempfile.mkdtemp(prefix="pageload-"))
    port = free_port()
    if name == "servo":
        command = servo_command(binary, port, profile, playback.proxy, playback.certificate, extra)
    else:
        command = [str(driver), f"--port={port}"]
    result = {"status": "ok"}
    position = playback.position()
    with (profile / "output.txt").open("wb") as output:
        process = subprocess.Popen(command, stdout=output, stderr=subprocess.STDOUT, cwd=profile,
                                   env=dict(browser_env(), TMPDIR=str(profile)), start_new_session=True)
    client = Driver(port)
    try:
        client.start(process, capabilities(name, binary, playback.proxy))
        client.command("POST", "/timeouts", {"pageLoad": timeout * 1000, "script": 30000})
        if (viewport := fit(client)) != [W, H]:
            raise ValueError(f"The viewport is {viewport}")
        start = time.monotonic()
        try:
            client.command("POST", "/url", {"url": url}, timeout=timeout + 30)
        except WebDriverError as error:
            # WebDriver's own name for it, such as timeout or unexpected alert open.
            result["status"] = error.code
        result["wall"] = round((time.monotonic() - start) * 1000, 1)
        time.sleep(settle)
        report = client.command("POST", "/execute/async", {"script": REPORT, "args": []})
        for key, source in (("load", "load"), ("fcp", "first-contentful-paint"), ("lcp", "lcp"),
                            ("response", "response")):
            if report.get(source):
                result[key] = round(report[source], 1)
        result.update({key: report[key] for key in ("elements", "height", "title")})
        if screenshot:
            try:
                screenshot.write_bytes(base64.b64decode(client.command("GET", "/screenshot")))
            except WebDriverError as error:
                # Servo gives up on a page that never stops changing. The sample is already measured.
                print(f"No screenshot of {url} in {name}: {error}", file=sys.stderr, flush=True)
    except (OSError, ValueError, WebDriverError) as error:
        if result["status"] == "ok":
            # A browser that crashed answers nothing, and is gone a moment later.
            try:
                process.wait(timeout=2)
                result["status"] = "crash"
            except subprocess.TimeoutExpired:
                result["status"] = error.code if isinstance(error, WebDriverError) else f"error: {error}"[:200]
    finally:
        try:
            # Ending the session lets a driver close its browser. The rest is killed.
            if client.session:
                client.command("DELETE", "", timeout=10)
        except (OSError, ValueError, WebDriverError):
            pass
        stop(process)
        shutil.rmtree(profile, ignore_errors=True)
    answers = playback.since(position)
    result["replayed"] = sum(answer["replayed"] for answer in answers)
    result["missed"] = len(answers) - result["replayed"]
    if result["status"] == "ok":
        if not any(answer["replayed"] and same_page(answer["url"], url) for answer in answers):
            result["status"] = "not replayed"
        elif "load" not in result:
            result["status"] = "no load event"
    return result


def version(binary):
    try:
        return subprocess.check_output([str(binary), "--version"], text=True, stderr=subprocess.DEVNULL,
                                       env=browser_env(), timeout=60).strip().splitlines()[0]
    except (OSError, subprocess.SubprocessError, IndexError):
        return "unknown"


def machine():
    """The computer a run was timed on."""
    if sys.platform.startswith("linux"):
        name = platform.freedesktop_os_release().get("PRETTY_NAME", "Linux")
        models = re.findall(r"^model name\s*:\s*(.+)$", Path("/proc/cpuinfo").read_text(), re.M)
        cpu = models[0] if models else platform.machine()
    else:
        name = f"{platform.system()} {platform.mac_ver()[0] or platform.release()}"
        cpu = platform.processor() or platform.machine()
        if sys.platform == "darwin":
            cpu = subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
    memory = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    return {"os": name, "arch": platform.machine(), "cpu": cpu, "cores": os.cpu_count(),
            "memory_gb": round(memory / 2 ** 30)}


def run(pins, sites, browsers, drivers, tools, rounds, timeout, settle, cache, screenshots=None, trial_args=()):
    """Replay each site in turn and load it in every browser, several times."""
    script = fetch(SOURCE + pins["firefox"] + "/" + PLAYBACK, pins["playback"], cache)
    for number in sorted({site["mitmproxy"] for site in sites} - tools.keys()):
        tools[number] = mitmdump(number, pins, cache)
    names = list(browsers)
    samples = []
    for site in sites:
        archive = fetch(TOOLTOOL + site["digest"], site, cache / "recordings")
        with tempfile.TemporaryDirectory(prefix="pageload-") as directory:
            directory = Path(directory)
            with Playback(tools[site["mitmproxy"]], script, recording(archive, directory), directory) as playback:
                for index in range(rounds):
                    # The first load after the proxy starts waits for its certificates. Rotating
                    # the order shares that between the browsers.
                    for name in names[index % len(names):] + names[:index % len(names)]:
                        shot = screenshots / f"{site['name']}-{name}.png" if screenshots and not index else None
                        product = "servo" if name == "trial" else name
                        result = sample(product, browsers[name], drivers.get(name), site["url"], playback,
                                        timeout, settle, shot, trial_args if name == "trial" else ())
                        samples.append({"site": site["name"], "browser": name, "round": index, **result})
                        times = " ".join(f"{key}={result[key]:.0f}" for key in METRICS if key in result)
                        print(f"{site['name']:14} {name:8} #{index} {result['status']:14} {times} "
                              f"replayed={result['replayed']} missed={result['missed']}", flush=True)
    return samples


def loads(cell):
    """A site loads in a browser when most of its samples do."""
    return cell["loaded"] * 2 > cell["samples"]


def medians(result):
    """For each site and browser, the samples that loaded and the median of each metric over them."""
    rows = {}
    for item in result["samples"]:
        cell = rows.setdefault(item["site"], {}).setdefault(item["browser"], {"samples": 0, "ok": []})
        cell["samples"] += 1
        if item["status"] == "ok":
            cell["ok"].append(item)
        else:
            cell.setdefault("problem", item["status"])
    for cells in rows.values():
        for cell in cells.values():
            ok = cell.pop("ok")
            cell["loaded"] = len(ok)
            for key in METRICS:
                values = [item[key] for item in ok if key in item]
                # A paint that only some samples report is not comparable.
                cell[key] = statistics.median(values) if ok and len(values) == len(ok) else None
    return rows


def means(rows, names, key="load"):
    """The sites where every browser loads and reports a metric, and each browser's geometric mean over them."""
    shared = [site for site, cells in rows.items()
              if all(loads(cells[name]) and cells[name][key] is not None for name in names)]
    return shared, {name: math.exp(statistics.fmean(math.log(rows[site][name][key]) for site in shared))
                    for name in names} if shared else {}


def summary(result):
    """Each browser's load time, in seconds, over the sites that load in all of them."""
    rows = medians(result)
    names = result["browsers"]
    shared, mean = means(rows, names)
    return {"sites": len(rows), "shared": len(shared), "seconds": {name: mean[name] / 1000 for name in mean},
            "loaded": {name: sum(loads(cells[name]) for cells in rows.values()) for name in names}}


def table(result):
    """One Markdown table per metric: a row for each site and the median in milliseconds per browser."""
    rows = medians(result)
    names = result["browsers"]
    lines = []
    for key, title in METRICS.items():
        lines += [f"### {title}", "", "| Site | " + " | ".join(name.capitalize() for name in names) + " |",
                  "|---|" + "---:|" * len(names)]
        for site, cells in rows.items():
            shown = []
            for name in names:
                cell = cells[name]
                if not loads(cell):
                    shown.append(cell["problem"])
                elif cell[key] is None:
                    shown.append("—")
                else:
                    part = "" if cell["loaded"] == cell["samples"] else f" ({cell['loaded']} of {cell['samples']})"
                    shown.append(f"{cell[key]:,.0f}{part}")
            lines.append(f"| {site} | " + " | ".join(shown) + " |")
        shared, mean = means(rows, names, key)
        if shared:
            lines.append(f"| **Geometric mean of {len(shared)}** | "
                         + " | ".join(f"**{mean[name]:,.0f}**" for name in names) + " |")
        lines.append("")
    return "\n".join(lines)


def check(result, pins):
    """A saved run covers the pinned sites, the same number of times in each browser, on a landed stage."""
    if result["firefox"] != pins["firefox"]:
        raise ValueError("The run used another list of recordings")
    if result["servo"]["stage"] not in [stage["name"] for stage in PINS["patches"]]:
        raise ValueError(f"{result['servo']['stage']} is not a landed stage")
    if not result["servo"]["optimized"]:
        raise ValueError("A saved run times a build from replay_servo.py --build --optimized")
    # A run keeps the pin that it measured when the series moves to another one.
    if (result["servo"]["revision"] not in (PINS["servo"], *(rebase["from"] for rebase in REBASES)) or
            result["browsers"] != list(NAMES)):
        raise ValueError("A saved run times Servo at a pin of the series beside Chrome and Firefox")
    expected = [(site["name"], name, index) for site in pins["sites"] for name in NAMES
                for index in range(result["rounds"])]
    if result["rounds"] < 3 or sorted(expected) != sorted(
            (item["site"], item["browser"], item["round"]) for item in result["samples"]):
        raise ValueError("A saved run has at least three samples of every pinned site in each browser")


def encode(result):
    """One sample per line, so that a new run reads as a diff."""
    head = {key: value for key, value in result.items() if key != "samples"}
    body = ",\n".join("  " + json.dumps(item, ensure_ascii=False) for item in result["samples"])
    return json.dumps(head, indent=1, ensure_ascii=False)[:-2] + ',\n "samples": [\n' + body + "\n ]\n}\n"


def load():
    """Return the readiness check for the dashboard."""
    result = json.loads(SAVED.read_text())
    check(result, json.loads(LIST.read_text()))
    figures = summary(result)
    day = date.fromisoformat(result["date"])
    note = (f"Geometric mean of the median load time on the {figures['shared']} recorded sites that load in "
            f"all three browsers. Servo loads {figures['loaded']['servo']} of {figures['sites']}. "
            f"{result['machine']['os']}, {day.day} {day:%B %Y}.")
    if not figures["shared"]:
        return {"value": f"{figures['loaded']['servo']} of {figures['sites']} load", "note": note}
    return {"seconds": figures["seconds"]["servo"], "note": note,
            "times": {name: figures["seconds"][name] for name in NAMES[1:]}}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--pin", type=Path, metavar="CHECKOUT",
                        help="rewrite the pinned list from a Firefox checkout")
    action.add_argument("--fetch", action="store_true", help="download and verify everything a run needs")
    action.add_argument("--run", type=Path, metavar="FILE", help="time the page loads and write them to FILE")
    action.add_argument("--save", type=Path, metavar="FILE", help="replace the saved run with FILE")
    action.add_argument("--table", type=Path, metavar="FILE", nargs="?", const=SAVED,
                        help="print the medians of a run, by default the saved one")
    parser.add_argument("--servo", help="a Servo build as replay_servo.py --build leaves it, named after its stage")
    parser.add_argument("--trial", help="time another Servo build in the same rounds, outside the default results")
    parser.add_argument("--trial-pref", action="append", default=[], metavar="KEY=VALUE",
                        help="override a preference only in --trial")
    parser.add_argument("--chrome", type=Path, default=BROWSERS["chrome"])
    parser.add_argument("--firefox", type=Path, default=BROWSERS["firefox"])
    parser.add_argument("--chromedriver", default="chromedriver")
    parser.add_argument("--geckodriver", default="geckodriver")
    parser.add_argument("--mitmdump", action="append", default=[], metavar="VERSION=PATH",
                        help="use this mitmdump for the recordings that replay with VERSION")
    parser.add_argument("--browsers", default=",".join(NAMES), help="comma-separated browsers to time")
    parser.add_argument("--sites", help="comma-separated site names, by default all of them")
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=60, help="seconds a page may take to load")
    parser.add_argument("--settle", type=float, default=2, help="seconds after load before reading paint times")
    parser.add_argument("--cache", type=Path, default=CACHE, help="where the downloads are kept")
    parser.add_argument("--screenshots", type=Path, help="save each browser's first load of each site here")
    args = parser.parse_args()

    if args.pin:
        checkout = args.pin.resolve()
        LIST.write_text(json.dumps(pin(checkout, git(checkout, "rev-parse", "HEAD")), indent=1) + "\n")
        return
    pins = json.loads(LIST.read_text())
    sites = pins["sites"]
    if args.sites:
        wanted = args.sites.split(",")
        if unknown := set(wanted) - {site["name"] for site in sites}:
            parser.error(f"No recorded site named {', '.join(sorted(unknown))}")
        sites = [site for site in sites if site["name"] in wanted]
    tools = {}
    for spec in args.mitmdump:
        number, _, path = spec.partition("=")
        if number not in pins["mitmproxy"] or not path:
            parser.error(f"--mitmdump expects VERSION=PATH with one of {', '.join(pins['mitmproxy'])}")
        tools[number] = Path(path).resolve()
    cache = args.cache.resolve()

    if args.fetch:
        fetch(SOURCE + pins["firefox"] + "/" + PLAYBACK, pins["playback"], cache)
        for number in sorted({site["mitmproxy"] for site in sites} - tools.keys()):
            mitmdump(number, pins, cache)
        for site in sites:
            print(fetch(TOOLTOOL + site["digest"], site, cache / "recordings"))
    elif args.run:
        names = args.browsers.split(",")
        if set(names) - set(NAMES) or len(set(names)) != len(names):
            parser.error(f"--browsers takes some of {', '.join(NAMES)}")
        if "servo" in names and not args.servo:
            parser.error("--servo PATH names the Servo build to time")
        paths = {"servo": args.servo and browser_path("servo", args.servo), "chrome": args.chrome.resolve(),
                 "firefox": args.firefox.resolve()}
        if args.trial_pref and not args.trial:
            parser.error("--trial-pref needs --trial")
        if args.trial:
            if "servo" not in names:
                parser.error("--trial needs a Servo control")
            names.insert(names.index("servo") + 1, "trial")
            paths["trial"] = browser_path("trial", args.trial)
        try:
            prefs = browser_prefs(["trial=" + setting for setting in args.trial_pref], names)
        except ValueError as error:
            parser.error(str(error))
        drivers = {name: shutil.which(getattr(args, DRIVERS[name])) for name in names if name in DRIVERS}
        for name in names:
            if not os.access(paths[name], os.X_OK):
                parser.error(f"{name}: {paths[name]} is not an executable")
            if name in DRIVERS and not drivers[name]:
                parser.error(f"{name}: no {DRIVERS[name]} on PATH. Pass --{DRIVERS[name]} PATH.")
        if args.screenshots:
            args.screenshots.mkdir(parents=True, exist_ok=True)
        result = {"date": date.today().isoformat(), "firefox": pins["firefox"], "machine": machine(),
                  "browsers": names, "rounds": args.rounds, "timeout": args.timeout, "settle": args.settle}
        if "servo" in names:
            # replay_servo.py names a build after its stage, and says when it has release settings.
            stage, _, kind = paths["servo"].name.partition("-")
            result["servo"] = {"revision": PINS["servo"], "stage": stage, "optimized": kind == "optimized",
                               "version": version(paths["servo"])}
        if args.trial:
            result["trial"] = {"build": paths["trial"].name, "prefs": prefs.get("trial", {})}
        result["versions"] = {name: version(paths[name]) for name in names if name != "servo"}
        result["versions"].update({DRIVERS[name]: version(drivers[name]) for name in drivers})
        result["versions"]["mitmproxy"] = sorted({site["mitmproxy"] for site in sites})
        result["samples"] = run(pins, sites, {name: paths[name] for name in names}, drivers, tools,
                                args.rounds, args.timeout, args.settle, cache, args.screenshots, pref_args(prefs, "trial"))
        args.run.parent.mkdir(parents=True, exist_ok=True)
        args.run.write_text(encode(result))
        print(table(result))
    elif args.save:
        result = json.loads(args.save.read_text())
        check(result, pins)
        SAVED.parent.mkdir(parents=True, exist_ok=True)
        SAVED.write_text(encode(result))
    else:
        print(table(json.loads((args.table or SAVED).read_text())))


if __name__ == "__main__":
    main()
