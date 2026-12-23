"""Measure peak memory, start-up time and size of Servo builds beside Chrome.

Memory: load a blank, a text-heavy, an image-heavy and a script-heavy page, each in a
new headless browser with a new profile, and add up the proportional set size of all
the browser's processes several times a second. The peak covers the time from launch
until SETTLE seconds after the load event.

Start-up: load a blank page with a background colour in a new browser and read the
first-paint time the page reports, against the clock at launch. Memory is not read in
these runs, because reading it slows the browser down.

Size: the files of a package, the main binary with and without symbols, and a gzip
tarball of it all.

  servo_footprint.py --run FILE --browser servo=PATH/svgcsstransform-optimized \\
      --browser base=PATH/base-optimized --package servo=svgcsstransform.tar.gz \\
      --package base=base.tar.gz --package chrome=/opt/google/chrome
  servo_footprint.py --save FILE
  servo_footprint.py --table

A Servo package is the tarball `./mach package -r` writes. Any other is a directory.
Needs Linux: memory comes from /proc.
"""
import argparse
from datetime import date
import gzip
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import signal
import statistics
import struct
import subprocess
import sys
import tarfile
import tempfile
import time
import zlib

from servo_pageload import machine, version
from servo_score import DATA, PINS, RESULTS

# The timing harness already knows how to start each browser, serve pages and collect reports.
sys.path.insert(0, str(DATA / "bench" / "compare"))
import perfrun  # noqa: E402

SAVED = RESULTS / "footprint" / "run.json"
PAGES = ("blank", "text", "images", "script")
MEMORY = ("peak_mb", "peak_private_mb", "settled_mb")
SETTLE = 5
INTERVAL = 0.05
# A figure is steady when this share of repeated medians lands this close to the full one.
CLOSE, SHARE = 0.05, 0.95
SHELLS = {"sh", "dash", "bash", "perl", "env"}

PAGE = '<!doctype html><html lang="en"><meta charset="utf-8"><title>{}</title>{}</html>\n'
# Date.now() and the clock at launch are both the system clock. Servo's performance.timeOrigin is not.
REPORT = """<script>
let frame = null;
requestAnimationFrame(() => requestAnimationFrame(() => { frame = performance.now(); }));
const wait = setInterval(() => {
  const paint = performance.getEntriesByName("first-paint")[0];
  // Firefox never reports a first paint.
  if (frame === null || !paint && performance.now() < frame + 1000) return;
  clearInterval(wait);
  __post("start", {origin: Date.now() - performance.now(), frame, paint: paint ? paint.startTime : null});
}, 20);
</script>"""
SCRIPT = """<body><script>
let seed = 1;
const next = (limit) => (seed = (seed * 48271) % 2147483647) % limit;
const records = JSON.parse(JSON.stringify(Array.from({length: 60000}, (_, id) => ({
  id, name: "record " + next(100000), tags: [next(50), next(50), next(50)], value: next(1000) / 7,
}))));
const groups = new Map();
for (const record of records) {
  for (const tag of record.tags) {
    if (!groups.has(tag)) groups.set(tag, []);
    groups.get(tag).push(record);
  }
}
for (const group of groups.values()) group.sort((a, b) => a.value - b.value || a.id - b.id);
const grid = new Float64Array(1 << 20);
for (let pass = 0; pass < 20; pass++) {
  for (let i = 1; i < grid.length - 1; i++) grid[i] = (grid[i - 1] + grid[i + 1] + i % 7) / 3;
}
let words = "";
for (const record of records) words += record.name.replace(/\\d+/, (n) => n * 2) + " ";
const table = document.createElement("table");
for (const record of records.slice(0, 2000)) {
  const row = table.insertRow();
  for (const text of [record.id, record.name, record.value.toFixed(2)]) row.insertCell().textContent = text;
  row.addEventListener("click", () => alert(record.name));
}
document.body.append(table);
window.kept = {records, groups, grid, words};
</script>"""


def numbers(seed):
    """A generator that gives the same numbers with every Python version."""
    while True:
        seed = seed * 48271 % 2147483647
        yield seed


def text_page():
    pick = numbers(7)
    syllables = [a + b for a in "bdfgklmnprstvw" for b in ("a", "e", "i", "o", "u", "an", "er", "is")]
    words = ["".join(syllables[next(pick) % len(syllables)] for _ in range(1 + next(pick) % 4)) for _ in range(4000)]
    parts = []
    for index in range(1000):
        if index % 10 == 0:
            parts.append(f"<h2>{' '.join(words[next(pick) % 4000] for _ in range(4))}</h2>")
        body = [words[next(pick) % 4000] for _ in range(80)]
        body[20] = f'<a href="#{index}">{body[20]}</a>'
        body[40] = f"<b>{body[40]}</b>"
        parts.append(f"<p>{' '.join(body)}.</p>")
    return PAGE.format("text", "<body>" + "\n".join(parts))


def picture(index, width=960, height=640):
    """The rows of an RGB picture with diagonal waves, cheap to make and not one flat colour."""
    pick = numbers(index + 1)
    steps = [5 + next(pick) % 40 for _ in range(3)]
    line = bytearray()
    for x in range(width + height):
        for step in steps:
            wave = x * step // 16 % 510
            line.append(min(wave, 510 - wave) ^ next(pick) % 4)
    return b"".join(b"\0" + line[y * 3:(y + width) * 3] for y in range(height))


def png(rows, width=960, height=640):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows, 6)) + chunk(b"IEND", b""))


def write_pages(directory, pictures=48):
    """Write the pages. Return a digest of what they show, so that only runs of the same pages compare."""
    digest = hashlib.sha256()
    images = "".join(f'<img src="{index}.png" width="240" height="160" alt="">' for index in range(pictures))
    pages = {"blank": PAGE.format("blank", "<body>"), "text": text_page(), "script": PAGE.format("script", SCRIPT),
             "images": PAGE.format("images", "<body>" + images),
             "start": PAGE.format("start", '<body style="background: #246">' + REPORT)}
    for name, page in pages.items():
        (directory / f"{name}.html").write_text(page)
        digest.update(page.encode())
    for index in range(pictures):
        rows = picture(index)
        digest.update(rows)
        (directory / f"{index}.png").write_bytes(png(rows))
    return digest.hexdigest()


def processes(leader, mark=None, proc=Path("/proc")):
    """Every process the browser started: its descendants, and whatever shares its group or session.

    Chrome's crash handlers leave all three, but keep the environment they were given."""
    table = {}
    for stat in proc.glob("[0-9]*/stat"):
        try:
            parent, group, session = map(int, stat.read_text().rsplit(")", 1)[1].split()[1:4])
        except (OSError, ValueError, IndexError):
            continue  # It ended meanwhile.
        table[int(stat.parent.name)] = parent, group, session
    found = {pid for pid, (_, group, session) in table.items() if leader in (pid, group, session)}
    if mark:
        for pid in table.keys() - found:
            try:
                if mark in (proc / str(pid) / "environ").read_bytes():
                    found.add(pid)
            except OSError:
                continue
    while more := {pid for pid, row in table.items() if row[0] in found} - found:
        found |= more
    return found


def memory(pids, proc=Path("/proc")):
    """Megabytes of proportional set size, and the part that is not mapped files.

    A page shared by several processes counts once in all, split between them."""
    total = files = 0
    for pid in pids:
        try:
            rollup = dict(line.split(":", 1) for line in
                          (proc / str(pid) / "smaps_rollup").read_text().splitlines()[1:])
            total += int(rollup["Pss"].split()[0])
            files += int(rollup["Pss_File"].split()[0])
        except (OSError, KeyError, ValueError):
            continue
    return total * 1024 / 1e6, (total - files) * 1024 / 1e6


def started(process, launch, limit=5):
    """The clock when the browser itself began, after any shell or perl launcher in front of it."""
    while time.time() - launch < limit and process.poll() is None:
        try:
            if Path(os.readlink(f"/proc/{process.pid}/exe")).name not in SHELLS:
                break
        except OSError:
            pass
        time.sleep(0.001)
    return time.time()


def stop(process, mark=None):
    for pid in processes(process.pid, mark):
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    process.wait()


def reported(run, kind):
    with perfrun.STORE.lock:
        return next((event for event in perfrun.STORE.runs.get(run, {"events": []})["events"]
                     if event["kind"] == kind), None)


def sample(name, page, port, timeout, extra=()):
    """Load one page in a new browser. The start page gives times and the others give memory."""
    run = f"{name}-{page}-{time.monotonic_ns()}"
    url = f"http://127.0.0.1:{port}/footprint/{page}.html?__run={run}"
    profile = tempfile.mkdtemp(prefix="footprint-")
    command = perfrun.command(name, url, profile, list(extra))
    # This variable stops one cloud image's Chrome launcher from adding its own switches.
    env = dict(perfrun.browser_env(), CHROMIUM_FULL_AS_SHIPPED="1", FOOTPRINT_RUN=run)
    mark = f"FOOTPRINT_RUN={run}".encode()
    result = {"status": "ok"}
    timing = page == "start"
    launch = time.time()
    process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               start_new_session=True, env=env)
    peak = [0, 0]
    most = 0
    try:
        begun = started(process, launch) if timing else launch
        end = None
        while end is None or time.monotonic() < end:
            if process.poll() is not None:
                result["status"] = f"exit {process.returncode}"
                break
            if time.time() - launch > timeout:
                result["status"] = "timeout"
                break
            if timing:
                if event := reported(run, "start"):
                    result["launcher_ms"] = round((begun - launch) * 1000, 1)
                    for key, value in (("navigation_ms", 0), ("paint_ms", event["paint"]),
                                       ("frame_ms", event["frame"])):
                        if value is not None:
                            result[key] = round(event["origin"] + value - begun * 1000, 1)
                    break
            else:
                pids = processes(process.pid, mark)
                now = memory(pids)
                peak = [max(pair) for pair in zip(peak, now)]
                most = max(most, len(pids))
                if end is None and reported(run, "load"):
                    end = time.monotonic() + SETTLE
            time.sleep(INTERVAL)
        if not timing:
            result.update(peak_mb=round(peak[0], 1), peak_private_mb=round(peak[1], 1),
                          settled_mb=round(now[0], 1), processes=most)
    finally:
        stop(process, mark)
        with perfrun.STORE.lock:
            perfrun.STORE.runs.pop(run, None)
        shutil.rmtree(profile, ignore_errors=True)
    return result


def run(names, rounds, starts, timeout, extra=()):
    samples = []
    with tempfile.TemporaryDirectory(prefix="footprint-pages-") as directory:
        digest = write_pages(Path(directory))
        perfrun.MOUNTS["/footprint/"] = Path(directory)
        server = perfrun.serve(0)
        port = server.server_address[1]
        try:
            for page, count in [("start", starts), *((page, rounds) for page in PAGES)]:
                # The first launch reads the browser from disk, so it is not kept.
                for index in range(-1, count):
                    # Rotating the order gives every browser each place.
                    turn = index % len(names)
                    for name in names[turn:] + names[:turn]:
                        result = sample(name, page, port, timeout, () if name in ("chrome", "firefox") else extra)
                        if index < 0:
                            continue
                        samples.append({"page": page, "browser": name, "round": index, **result})
                        print(" ".join(f"{key}={value}" for key, value in samples[-1].items()), flush=True)
        finally:
            server.shutdown()
            server.server_close()
    return digest, samples


def stripped(binary):
    """The size of a binary without its symbols."""
    with tempfile.TemporaryDirectory() as directory:
        copy = Path(directory) / "binary"
        subprocess.run(["strip", "-o", str(copy), str(binary)], check=True)
        return copy.stat().st_size


class Counter:
    """A file that only counts what is written to it."""

    size = 0

    def write(self, data):
        self.size += len(data)
        return len(data)

    def flush(self):
        pass


def sizes(package):
    """Bytes of a package. Its largest file is the main binary."""
    with tempfile.TemporaryDirectory() as directory:
        if package.is_dir():
            root = package.resolve()
        else:
            root = Path(directory)
            with tarfile.open(package) as bundle:
                bundle.extractall(root, filter="data")
        files = sorted(path for path in root.rglob("*") if path.is_file() and not path.is_symlink())
        binary = max(files, key=lambda path: path.stat().st_size)
        counter = Counter()
        with gzip.GzipFile(fileobj=counter, mode="wb", compresslevel=9, mtime=0) as out, \
                tarfile.open(fileobj=out, mode="w") as bundle:
            for path in files:
                bundle.add(path, path.relative_to(root))
        total = sum(path.stat().st_size for path in files)
        size = binary.stat().st_size
        return {"name": binary.name, "binary": size, "stripped": stripped(binary), "beside": total - size,
                "gzip": counter.size, "files": len(files)}


def runs_needed(values, repeats=2000):
    """The fewest runs whose median lands within CLOSE of the median of all, SHARE of the time."""
    middle = statistics.median(values)
    draw = random.Random(1)
    for count in range(1, len(values) + 1):
        near = sum(abs(statistics.median(draw.choices(values, k=count)) - middle) <= CLOSE * middle
                   for _ in range(repeats))
        if near >= SHARE * repeats:
            return count
    return None


def figures(result):
    """For each page, metric and browser: the median, the spread of the middle 90% and the runs needed."""
    rows = {}
    for item in result["samples"]:
        keys = ("paint_ms", "frame_ms", "navigation_ms") if item["page"] == "start" else MEMORY
        for key in keys:
            if item["status"] == "ok" and key in item:
                rows.setdefault((item["page"], key), {}).setdefault(item["browser"], []).append(item[key])
    out = {}
    for row, cells in rows.items():
        for name, values in cells.items():
            ordered = sorted(values)
            cut = len(values) // 20
            middle = statistics.median(values)
            out.setdefault(row, {})[name] = {
                "median": middle, "low": ordered[cut], "high": ordered[-1 - cut],
                "spread": (ordered[-1 - cut] - ordered[cut]) / middle,
                "runs": runs_needed(values), "samples": len(values)}
    return out


def table(result):
    names = result["browsers"]
    head = ["| | " + " | ".join(names) + " |", "|---|" + "---:|" * len(names)]
    lines = ["Median, range of the middle 90% and runs needed", "", *head]
    for (page, key), cells in figures(result).items():
        shown = [f"{cell['median']:,.0f} ({cell['low']:,.0f}–{cell['high']:,.0f}, {cell['runs'] or 'more'})"
                 if (cell := cells.get(name)) else "—" for name in names]
        lines.append(f"| {page} {key} | " + " | ".join(shown) + " |")
    lines += ["", "Size in MB", "", *head]
    for key in ("binary", "stripped", "beside", "gzip"):
        shown = [f"{result['sizes'][name][key] / 1e6:,.1f}" if name in result["sizes"] else "—" for name in names]
        lines.append(f"| {key} | " + " | ".join(shown) + " |")
    failed = [item for item in result["samples"] if item["status"] != "ok"]
    return "\n".join([*lines, "", f"{len(failed)} of {len(result['samples'])} samples failed"])


def check(result):
    """A saved run compares optimized builds of the series and the pin with Chrome, with nothing missing."""
    servo = result["servo"]
    if servo["revision"] != PINS["servo"] or servo["stage"] not in [stage["name"] for stage in PINS["patches"]]:
        raise ValueError("A saved run measures a landed stage at the current pin")
    if not servo["optimized"]:
        raise ValueError("A saved run measures builds from replay_servo.py --build --optimized")
    names = result["browsers"]
    if not {"servo", "base", "chrome"} <= set(names) or not {"servo", "base", "chrome"} <= set(result["sizes"]):
        raise ValueError("A saved run has the series, the unpatched pin and Chrome")
    expected = [(page, name, index) for page in ("start", *PAGES) for name in names
                for index in range(result["starts"] if page == "start" else result["rounds"])]
    if sorted(expected) != sorted((item["page"], item["browser"], item["round"]) for item in result["samples"]):
        raise ValueError("A saved run has every sample")
    if any(item["status"] != "ok" for item in result["samples"]):
        raise ValueError("A saved run has no failed samples")


def encode(result):
    """One sample per line, so that a new run reads as a diff."""
    head = {key: value for key, value in result.items() if key != "samples"}
    body = ",\n".join("  " + json.dumps(item) for item in result["samples"])
    return json.dumps(head, indent=1)[:-2] + ',\n "samples": [\n' + body + "\n ]\n}\n"


def named(specs, parser, option):
    found = {}
    for spec in specs:
        name, _, path = spec.partition("=")
        if not name or not Path(path).exists() or not path:
            parser.error(f"{option} expects NAME=PATH and an existing path, got {spec!r}")
        found[name] = Path(path).absolute()
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--run", type=Path, metavar="FILE", help="measure and write the samples to FILE")
    action.add_argument("--save", type=Path, metavar="FILE", help="replace the saved run with FILE")
    action.add_argument("--table", type=Path, metavar="FILE", nargs="?", const=SAVED,
                        help="print the figures of a run, by default the saved one")
    parser.add_argument("--browser", action="append", default=[], metavar="NAME=PATH",
                        help="servo for the series, base for the unpatched pin, or chrome or firefox")
    parser.add_argument("--browsers", default="servo,base,chrome", help="comma-separated names to measure")
    parser.add_argument("--package", action="append", default=[], metavar="NAME=PATH",
                        help="a tarball or directory holding what the browser ships")
    parser.add_argument("--rounds", type=int, default=10, help="samples of each page for memory")
    parser.add_argument("--starts", type=int, default=30, help="samples of the start-up time")
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--servo-arg", action="append", default=[])
    args = parser.parse_args()
    if args.save:
        result = json.loads(args.save.read_text())
        check(result)
        SAVED.parent.mkdir(parents=True, exist_ok=True)
        SAVED.write_text(encode(result))
    elif args.run:
        perfrun.BROWSERS.update(named(args.browser, parser, "--browser"))
        names = args.browsers.split(",")
        for name in names:
            if not os.access(perfrun.BROWSERS.get(name, ""), os.X_OK):
                parser.error(f"Name an executable with --browser {name}=PATH")
        packages = named(args.package, parser, "--package")
        result = {"date": date.today().isoformat(), "machine": machine(), "browsers": names,
                  "rounds": args.rounds, "starts": args.starts, "settle": SETTLE, "servo_args": args.servo_arg}
        if "servo" in names:
            # replay_servo.py names a build after its stage, and says when it has release settings.
            stage, _, kind = perfrun.BROWSERS["servo"].name.partition("-")
            others = [perfrun.BROWSERS["base"].name] if "base" in names else []
            result["servo"] = {"revision": PINS["servo"], "stage": stage,
                               "optimized": kind == "optimized" and others in ([], ["base-optimized"])}
        result["versions"] = {name: version(perfrun.BROWSERS[name]) for name in names}
        result["pages"], result["samples"] = run(names, args.rounds, args.starts, args.timeout, args.servo_arg)
        result["sizes"] = {name: sizes(path) for name, path in packages.items()}
        args.run.parent.mkdir(parents=True, exist_ok=True)
        args.run.write_text(encode(result))
        print(table(result))
    else:
        print(table(json.loads((args.table or SAVED).read_text())))


if __name__ == "__main__":
    main()
