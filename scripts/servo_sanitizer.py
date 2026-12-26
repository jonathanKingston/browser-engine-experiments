"""Count the distinct reports of a sanitizer build in the logs of fuzz and WPT runs.

Build with `replay_servo.py --sanitizer asan`, then run `servo_fuzz.py` on the STAGE-asan binary
and `servo_wpt.py --sanitizer asan`. The other sanitizer is `tsan`, for data races. This reads what
they left behind:

    python3 scripts/servo_sanitizer.py --sanitizer asan --stage STAGE --fuzz .runs/fuzz-STAGE \
        --wpt .runs/wpt-STAGE.raw

Two reports are the same if they are of one kind and their first frames in browser code agree.
`--save` keeps earlier source/WPT snapshots in `history` when either pin changes. The top-level
`servo`, `wpt` and `builds` fields describe the current snapshot.

`--list` prints pages for `servo_wpt.py --urls` from the latest full run: `crash` is WPT's own crash
tests, and `timeout` is one page that crashed or timed out from each directory that has any.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import shutil

from servo_score import DATA, PINS, RESULTS, local_runs

SAVED = RESULTS / "sanitizer.json"
# These keep the build close to an ordinary one. A huge allocation returns null, which Servo handles
# itself, and SpiderMonkey keeps its own signal handlers. Leaks are only found at a clean exit, and
# both runners stop the browser instead.
OPTIONS = ("allocator_may_return_null=1", "detect_leaks=0", "allow_user_segv_handler=1",
           "detect_stack_use_after_return=0", "strip_path_prefix=/")
SUPPRESSIONS = DATA / "bench" / "tsan-suppressions.txt"
KINDS = {
    "use after free": ("heap-use-after-free", "stack-use-after-return", "stack-use-after-scope", "use-after-poison"),
    "overflow": ("heap-buffer-overflow", "stack-buffer-overflow", "stack-buffer-underflow", "global-buffer-overflow",
                 "dynamic-stack-buffer-overflow", "container-overflow", "negative-size-param", "intra-object-overflow"),
    "bad free": ("attempting double-free", "attempting free on address", "alloc-dealloc-mismatch", "bad-free",
                 "new-delete-type-mismatch"),
    "overlapping copy": ("memcpy-param-overlap", "strcpy-param-overlap", "memmove-param-overlap"),
    "stack overflow": ("stack-overflow",),
    "crash": ("SEGV", "BUS", "ILL", "FPE", "ABRT"),
    "data race": ("data race",),
    "lock order": ("lock-order-inversion",),
    "leak": ("Direct leak", "Indirect leak"),
}
START = re.compile(r"(?:ERROR: AddressSanitizer: |WARNING: ThreadSanitizer: |^(?=(?:Direct|Indirect) leak of ))(.*)", re.M)
FRAME = re.compile(r"^\s*#(\d+) (?:0x[0-9a-f]+ in )?(.+)$")
PLACE = re.compile(r"^(.*?) (\S+\.\w+)(?::\d+)*(?: \(\S+\))?$")
# These say how memory was touched, not by whom: Rust's library, the sanitizer and the C library.
SKIP = re.compile(r"/rustlib/src/|^/?rustc/|(?:^|/)(?:asan|sanitizer|tsan|lsan)_\w+\.|(?:^|/)(?:nptl|sysdeps)/")
# Where the sources of a build start, whichever directory holds them.
ROOT = re.compile(r"^.*/(?=(?:components|ports)/|(?:style|selectors|servo_arc)/)|^.*/registry/src/[^/]+/|^/")


def environment(environ):
    """Return the sanitizer's settings, with the caller's own options last so that they win."""
    symbolizer = environ.get("ASAN_SYMBOLIZER_PATH") or shutil.which("llvm-symbolizer")
    options = {"ASAN_OPTIONS": OPTIONS, "TSAN_OPTIONS": (f"suppressions={SUPPRESSIONS}",)}
    return {variable: ":".join([*ours, *([f"external_symbolizer_path={symbolizer}"] if symbolizer else []),
                                *filter(None, [environ.get(variable)])])
            for variable, ours in options.items()}


def place(frame):
    """Return a frame's function and source file, or nothing if it isn't in the browser's own code."""
    found = PLACE.match(frame)
    if not found or SKIP.search(found[2]):
        return None
    function = re.sub(r"(?:::h[0-9a-f]{16})?(?: \(\.llvm\.\d+\))?$", "", found[1])
    function = re.sub(r"\{closure#\d+\}|\{\{closure\}\}|\{closure_env#\d+\}", "{closure}", function)
    if len(function) > 80:
        function = re.sub(r"^([\w:]+)<.*", r"\1<…>", function)[:80]
    return f"{function} ({ROOT.sub('', found[2])})"


def reports(text):
    """Return the kind, title and frames of each report in a log."""
    found = []
    starts = list(START.finditer(text))
    for at, start in enumerate(starts):
        body = text[start.start():starts[at + 1].start() if at + 1 < len(starts) else len(text)]
        title = start[1]
        kind = next((kind for kind, names in KINDS.items() if title.startswith(names)), "other")
        frames = []
        for line in body.splitlines()[1:]:
            frame = FRAME.match(line)
            if frames and (not line.strip() or frame and frame[1] == "0"):
                break  # The next stack says who allocated or freed the memory.
            if frame:
                frames.append(frame[2])  # Another thread can print between two frames.
        found.append({"kind": kind, "title": re.split(r" (?:on|of|\(pid)\b", title)[0], "frames": frames})
    return found


def name(report):
    """Name a report by its kind and its first two frames in browser code."""
    own = [found for found in map(place, report["frames"]) if found] or ["unknown"]
    return " < ".join([f"{report['title']}: {own[0]}", *own[1:2]])


def fuzz_logs(directory):
    """Yield each page of a servo_fuzz.py run with its log. Pages without a failure have none."""
    for line in (directory / "runs.jsonl").read_text().splitlines():
        page = json.loads(line)
        page = f"{page['kind']}-{page['seed']}"
        log = directory / f"{page}.log"
        yield page, log.read_text(errors="replace") if log.exists() else ""


def wpt_logs(raw):
    """Yield each WPT page with the reports that began while it ran.

    The log names a browser only by its process, so pages that ran at the same time share its
    reports. Repeat a page alone to see whether a report is its own. One that comes between pages
    goes to the page before, and one before the first page is listed as `startup`.
    """
    running, output, owners, last = set(), {}, {}, "startup"
    with raw.open() as lines:
        for line in lines:
            entry = json.loads(line)
            if entry["action"] == "test_start":
                last = entry["test"]
                running.add(last)
                output.setdefault(last, [])
            elif entry["action"] == "test_end":
                running.discard(entry["test"])
            elif entry["action"] == "process_output":
                process = entry["process"]
                if START.search(entry["data"]):
                    owners[process] = sorted(running) or [last]
                # A page can end before the sanitizer has printed its whole report.
                for page in owners.get(process, []):
                    output.setdefault(page, []).append((process, entry["data"]))
    for page, printed in output.items():
        # Keep the lines of one browser together, or two reports could mix.
        yield page, "\n".join(data for _, data in sorted(printed, key=lambda item: str(item[0])))


def choose(rows):
    """Return the pages of each `--list` from the rows of a full run."""
    crash = {page for page in rows if re.search(r"crashtests/|-crash\.", page)}
    directories = {}
    for page, (status, *_) in rows.items():
        if status in ("CRASH", "TIMEOUT"):
            directories.setdefault(page.rsplit("/", 1)[0], []).append(page)
    # The lowest hash picks a page without favoring a name, and picks it again next time.
    one = {min(pages, key=lambda page: hashlib.sha256(page.encode()).hexdigest()) for pages in directories.values()}
    return {"crash": sorted(crash), "timeout": sorted(one - crash)}


def count(runs):
    """Count the pages of each run, and list every distinct report with the pages that show it."""
    pages, found = Counter(), {}
    for run, logs in runs:
        for page, text in logs:
            pages[run] += 1
            for report in reports(text):
                entry = found.setdefault(name(report), {"kind": report["kind"], "pages": []})
                if page not in entry["pages"]:
                    entry["pages"].append(page)
    return dict(pages), found


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--list", choices=["crash", "timeout"], help="print pages to run, and stop")
    parser.add_argument("--stage", choices=["base", *(p["name"] for p in PINS["patches"])])
    parser.add_argument("--sanitizer", choices=["asan", "tsan"])
    parser.add_argument("--fuzz", type=Path, nargs="*", default=[], help="output directories of servo_fuzz.py")
    parser.add_argument("--wpt", type=Path, nargs="*", default=[], help="raw logs of servo_wpt.py --sanitizer")
    parser.add_argument("--save", action="store_true", help=f"write this build's counts to {SAVED.name}")
    args = parser.parse_args()
    if args.list:
        *_, (_, _, rows) = local_runs()
        print("".join(f"/{page}\n" for page in choose(rows)[args.list]), end="")
        return
    if not (args.stage and args.sanitizer and (args.fuzz or args.wpt)):
        parser.error("Name the stage, the sanitizer and the logs to read")
    pages, found = count([*(("fuzz", fuzz_logs(path)) for path in args.fuzz),
                          *(("wpt", wpt_logs(path)) for path in args.wpt)])
    kinds = dict(Counter(report["kind"] for report in found.values()))
    print(f"{args.stage}-{args.sanitizer}: {len(found)} distinct reports on {pages}", kinds or "")
    for title, report in sorted(found.items(), key=lambda item: -len(item[1]["pages"])):
        print(len(report["pages"]), report["kind"], title, *report["pages"][:3], sep="\t")
    if args.save:
        saved = json.loads(SAVED.read_text()) if SAVED.exists() else {}
        if any(saved.get(source) != PINS[source] for source in ("servo", "wpt")):
            history = saved.pop("history", [])
            if saved:
                history.append(saved)
            saved = {"servo": PINS["servo"], "wpt": PINS["wpt"], "builds": {}, "history": history}
        saved["builds"][f"{args.stage}-{args.sanitizer}"] = {"pages": pages, "kinds": kinds, "reports": {
            title: {"kind": report["kind"], "pages": len(report["pages"]), "examples": report["pages"][:3]}
            for title, report in sorted(found.items())}}
        SAVED.write_text(json.dumps(saved, indent=1) + "\n")


if __name__ == "__main__":
    main()
