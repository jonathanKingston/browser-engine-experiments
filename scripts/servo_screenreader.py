"""Count what a screen reader receives from small pages over AT-SPI, on Linux.

Each page in servo/bench/screenreader states what it expects in data attributes,
taken from the AT-SPI columns of the W3C Core-AAM and HTML-AAM mappings. Every
page opens in a new browser with its own X display, session bus and AT-SPI
registry. The tree is read through libatspi, the library that Orca uses.

Needs Xvfb, openbox, dbus-run-session, at-spi2-core and the Atspi bindings
(python3-pyatspi and gir1.2-atspi-2.0). Run it with the system's Python.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
PAGES = ROOT / "servo/bench/screenreader"
SAVED = ROOT / "servo/results/screenreader.json"
KINDS = ("role", "name", "state", "property", "value", "text", "table", "event")
# at-spi2-core renamed some roles. Compare the older names.
ALIASES = {"push-button": "button"}
READY = 20  # Seconds to wait for a page to load and settle.
SETTLE = 2  # Seconds without a change before the tree is read.
WATCH = 6  # Seconds of events, for the pages that change themselves.
ATTEMPTS = 3
EXITED = 3  # Our exit status when the browser went away before the page was read.
ANNOUNCED = ("object:announcement", "object:text-changed:insert", "object:children-changed:add")


class Expected(HTMLParser):
    """Collect (element id, kind, value) from a page. The document's id is empty."""

    def __init__(self):
        super().__init__()
        self.checks = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        found = [(kind, attrs["data-" + kind]) for kind in KINDS if "data-" + kind in attrs]
        if found and tag != "html" and not attrs.get("id"):
            raise ValueError(f"<{tag}> has checks and no id")
        for kind, value in found:
            values = value.split() if kind == "state" else [value]
            self.checks += [(attrs.get("id", ""), kind, value) for value in values]


def expected(path):
    parser = Expected()
    parser.feed(path.read_text())
    return parser.checks


def label(ident, kind, value):
    return f"{ident or 'document'} {kind} {value}"


def pages():
    return {path.stem: expected(path) for path in sorted(PAGES.glob("*.html"))}


def observed(node, kind, value):
    """Return what the node has where the check looks, to report a miss."""
    if kind == "state":
        return value.lstrip("!") in node["states"]
    if kind == "property":
        name = value.partition(":")[0]
        return f"{name}:{node['attributes'][name]}" if name in node["attributes"] else None
    if kind == "event":
        return value in node["events"]
    return node.get(kind)


def score(checks, nodes):
    """Return the checks that failed, each with what arrived instead.

    A missing element fails all of its checks, including those for the absence of a state.
    """
    failed = {}
    for ident, kind, value in checks:
        node = nodes.get(ident)
        got = observed(node, kind, value) if node else "not exposed"
        want = not value.startswith("!") if kind == "state" else True if kind == "event" else value
        if got != want:
            failed[label(ident, kind, value)] = got
    return failed


def summary(run, checks):
    total = {kind: [0, 0] for kind in KINDS}
    for page, rows in checks.items():
        for ident, kind, value in rows:
            total[kind][1] += 1
            total[kind][0] += label(ident, kind, value) not in run["failed"][page]
    return {"passed": sum(row[0] for row in total.values()),
            "total": sum(row[1] for row in total.values()), "kinds": total}


# The part that runs inside the private session.

def clean(text):
    return re.sub(r"\s+", " ", text or "").strip()


def text_of(node, atspi):
    """Read a node's text as a screen reader does, following embedded objects."""
    interfaces = node.get_interfaces()
    if "Text" in interfaces:
        parts = list(atspi.Text.get_text(node, 0, -1))
        for i, char in enumerate(parts):
            if char == "\ufffc" and "Hypertext" in interfaces:
                link = atspi.Hypertext.get_link(node, atspi.Hypertext.get_link_index(node, i))
                parts[i] = text_of(link.get_object(0), atspi) if link else ""
        return "".join(parts)
    if children := [node.get_child_at_index(i) for i in range(node.get_child_count())]:
        return "".join(text_of(child, atspi) for child in children if child)
    return node.get_name() or ""


def describe(node, atspi):
    role = node.get_role().value_nick
    interfaces = node.get_interfaces()
    out = {"role": ALIASES.get(role, role), "name": clean(node.get_name()),
           "states": sorted(state.value_nick for state in node.get_state_set().get_states()),
           "attributes": dict(node.get_attributes() or {}), "text": clean(text_of(node, atspi)),
           "events": []}
    if "Table" in interfaces:
        out["table"] = f"{atspi.Table.get_n_rows(node)}x{atspi.Table.get_n_columns(node)}"
    if "Value" in interfaces:
        out["value"] = f"{atspi.Value.get_current_value(node):g}"
    return out


def inside(command, stem, out):
    """Start the browser, wait for the page and write the nodes that have an id."""
    import gi
    gi.require_version("Atspi", "2.0")
    from gi.repository import Atspi, Gio, GLib

    # Browsers build a tree only once assistive technology asks for one.
    bus = Gio.bus_get_sync(Gio.BusType.SESSION)
    for name in ("IsEnabled", "ScreenReaderEnabled"):
        bus.call_sync("org.a11y.Bus", "/org/a11y/bus", "org.freedesktop.DBus.Properties", "Set",
                      GLib.Variant("(ssv)", ("org.a11y.Status", name, GLib.Variant("b", True))),
                      None, 0, -1, None)
    Atspi.init()
    Atspi.set_timeout(5000, 15000)
    loop = GLib.MainContext.default()
    events = set()

    def heard(event):
        try:
            if event.type == "object:state-changed:focused":
                if event.detail1:
                    ident = (event.source.get_attributes() or {}).get("id")
                    events.add((ident, "focused"))
                    if event.source.get_state_set().contains(Atspi.StateType.FOCUSED):
                        events.add((ident, "state"))
                return
            # A change that carries no text gives a screen reader nothing to say.
            data = event.any_data
            said = text_of(data, Atspi) if isinstance(data, Atspi.Accessible) else data
            if not clean(str(said or "")):
                return
            node = event.source
            while node and node.get_role() != Atspi.Role.DOCUMENT_WEB:
                if ident := (node.get_attributes() or {}).get("id"):
                    events.add((ident, "announced"))
                    return
                node = node.get_parent()
        except GLib.Error:
            pass  # The page replaced the node first.

    listener = Atspi.EventListener.new(heard)
    for name in ("object:state-changed:focused", *ANNOUNCED):
        listener.register(name)

    def spend(seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            while loop.pending():
                loop.iteration(False)
            time.sleep(0.02)

    def snapshot():
        nodes, document = {}, None
        stack = [Atspi.get_desktop(0)]
        while stack:
            node = stack.pop()
            if node is None:
                continue
            node.clear_cache_single()
            if document is None and node.get_role() == Atspi.Role.DOCUMENT_WEB:
                # The browser's own interface can hold web documents too.
                heading = [node.get_child_at_index(i) for i in range(node.get_child_count())]
                if any(child and child.get_role() == Atspi.Role.HEADING for child in heading):
                    document, stack = node, []
            if document is not None:
                ident = "" if node is document else (node.get_attributes() or {}).get("id")
                if ident is not None:
                    nodes.setdefault(ident, describe(node, Atspi))
            stack += [node.get_child_at_index(i) for i in reversed(range(node.get_child_count()))]
        return nodes

    with open(out + ".log", "wb") as log:
        browser = subprocess.Popen(command, stdout=log, stderr=log)
    try:
        nodes, previous, end = {}, None, time.monotonic() + READY
        while time.monotonic() < end:
            spend(SETTLE)
            if browser.poll() is not None:
                print(f"The browser exited with {browser.returncode}")
                raise SystemExit(EXITED)
            try:
                nodes = snapshot()
            except GLib.Error:
                continue  # A node went away while it was being read.
            # The pages that change themselves never settle.
            if nodes and (stem in ("live", "focus") or nodes == previous):
                break
            previous = nodes
        if stem in ("live", "focus"):
            spend(WATCH)
            for ident, event in events:
                if ident in nodes:
                    if event == "state":
                        nodes[ident]["states"].append("focused")
                    else:
                        nodes[ident]["events"].append(event)
        Path(out).write_text(json.dumps(nodes, indent=1))
    finally:
        browser.terminate()
        browser.wait(10)


def launch(kind, binary, page, profile, prefs):
    url = page.as_uri()
    if kind == "servo":
        return [binary, *(f"--pref={pref}" for pref in prefs), "--window-size=1024x740", url]
    # Chrome refuses to sandbox a process run by root, as in most containers.
    root = ["--no-sandbox"] if os.geteuid() == 0 else []
    return [binary, *root, f"--user-data-dir={profile}", "--no-first-run",
            "--no-default-browser-check", "--disable-component-update", "--password-store=basic",
            "--window-size=1024,740",
            # Chrome otherwise waits for signs of a screen reader that a script does not give.
            "--force-renderer-accessibility", url]


def read_page(kind, binary, stem, prefs, keep):
    """Return the nodes and how often the browser had to be started again.

    servoshell sometimes panics while it opens its window, before it loads any page.
    """
    for restarts in range(ATTEMPTS):
        done, nodes = open_page(kind, binary, stem, prefs, keep)
        if done.returncode != EXITED:
            break
    if done.returncode:
        raise SystemExit(f"{stem}: {done.stdout.strip()[-600:]}")
    return nodes, restarts


def open_page(kind, binary, stem, prefs, keep):
    with tempfile.TemporaryDirectory() as home:
        out = keep / f"{stem}.json"
        command = launch(kind, binary, PAGES / f"{stem}.html", home + "/profile", prefs)
        env = dict(os.environ, HOME=home, XDG_CONFIG_HOME=home, XDG_RUNTIME_DIR=home,
                   GDK_BACKEND="x11", NO_AT_BRIDGE="0")
        env.pop("WAYLAND_DISPLAY", None)
        env.pop("DBUS_SESSION_BUS_ADDRESS", None)
        inner = ["sh", "-c", 'openbox >/dev/null 2>&1 & sleep 1; exec "$@"', "sh", sys.executable,
                 __file__, "--inside", stem, str(out), "--", *command]
        done = subprocess.run(["xvfb-run", "-a", "-s", "-screen 0 1100x800x24", "dbus-run-session",
                               "--", *inner], env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, timeout=READY * 4)
        return done, None if done.returncode else json.loads(out.read_text())


def version(binary):
    text = subprocess.run([binary, "--version"], capture_output=True, text=True).stdout
    return text.strip().removeprefix("Version: ")


def measure(kind, binary, prefs, keep, jobs):
    keep.mkdir(parents=True, exist_ok=True)
    checks = pages()
    with ThreadPoolExecutor(jobs) as pool:
        read = dict(zip(checks, pool.map(
            lambda stem: read_page(kind, binary, stem, prefs, keep), checks)))
    nodes = {stem: found for stem, (found, _) in read.items()}
    unread = [stem for stem in nodes if not nodes[stem]]
    # A browser that exposes no web page at all scores nothing. One that skips a page went wrong.
    if unread and len(unread) < len(nodes):
        raise SystemExit(f"No web document arrived for {', '.join(unread)}. Run it again")
    run = {"browser": version(binary), "prefs": prefs, "date": date.today().isoformat(),
           "restarts": sum(restarts for _, restarts in read.values()),
           "failed": {stem: score(checks[stem], nodes[stem]) for stem in checks}}
    return {**run, **summary(run, checks)}


def check(saved=SAVED):
    """Check that the saved runs answer the current pages and add up."""
    checks = pages()
    names = {stem: {label(*row) for row in rows} for stem, rows in checks.items()}
    for name, run in json.loads(saved.read_text()).items():
        if set(run["failed"]) != set(names) or any(
                not set(failed) <= names[stem] for stem, failed in run["failed"].items()):
            raise SystemExit(f"{name}: the pages changed since this run")
        if any(run[key] != value for key, value in summary(run, checks).items()):
            raise SystemExit(f"{name}: the saved counts are wrong")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--servo", help="a servoshell binary")
    parser.add_argument("--chrome", help="a Chrome binary")
    parser.add_argument("--pref", action="append", default=None,
                        help="Servo preferences, by default accessibility_enabled=true. "
                             "An empty value measures Servo as it ships")
    parser.add_argument("--stage", help="patch name for a saved series or series-default run")
    parser.add_argument("--label", help="name of the run in the saved file")
    parser.add_argument("--out", type=Path, default=ROOT / ".runs/screenreader")
    parser.add_argument("--jobs", type=int, default=3, help="browsers open at once")
    parser.add_argument("--save", action="store_true", help=f"add the run to {SAVED.name}")
    parser.add_argument("--check", action="store_true", help="check the saved file only")
    args = parser.parse_args()
    if args.check:
        return check()
    if bool(args.servo) == bool(args.chrome):
        parser.error("give either --servo or --chrome")
    kind, binary = ("servo", args.servo) if args.servo else ("chrome", args.chrome)
    binary = shutil.which(binary) or parser.error(f"cannot run {binary}")
    prefs = [] if kind == "chrome" else ["accessibility_enabled=true"] if args.pref is None \
        else [pref for pref in args.pref if pref]
    name = args.label or kind
    series = args.save and name in ("series", "series-default")
    if series:
        pins = json.loads((ROOT / "servo/pins.json").read_text())
        if kind != "servo" or args.stage not in {patch["name"] for patch in pins["patches"]}:
            parser.error("saving a series result needs --servo and its --stage")
        with open(binary, "rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
    run = measure(kind, str(Path(binary).absolute()), prefs, args.out / name, args.jobs)
    if series:
        run.update(stage=args.stage, platform=f"{os.uname().sysname} {os.uname().machine}", sha256=digest)
    for stem, failed in run["failed"].items():
        for row, got in failed.items():
            print(f"{stem}: {row}: {got!r}")
    print(f"{name}: {run['passed']} of {run['total']} checks "
          + " ".join(f"{key}={passed}/{total}" for key, (passed, total) in run["kinds"].items())
          + f" restarts={run['restarts']}")
    if args.save:
        saved = json.loads(SAVED.read_text()) if SAVED.exists() else {}
        saved[name] = run
        SAVED.write_text(json.dumps(saved, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--inside"]:
        inside(sys.argv[5:], *sys.argv[2:4])
    else:
        main()
