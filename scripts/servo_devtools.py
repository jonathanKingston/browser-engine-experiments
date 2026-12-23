"""Try the features of a browser's developer tools over Firefox's remote debugging protocol.

Servo's devtools server speaks this protocol. Each feature runs in a fresh browser on a small
local page, sends the messages that Firefox's own tools send, and checks the effect. A feature
works only if the answer is right. Firefox itself is the control: it should pass every feature.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import time

from servo_score import DATA, PINS

SAVED = DATA / "results/devtools.json"
WAIT = 4  # Seconds for one answer. Local answers take a few milliseconds.
START = 30

# An answer can have a type of its own, so a packet is an event only if its type is one of these.
EVENTS = {"evaluationResult", "inspectObject", "newMutations", "newSource", "paused", "resumed", "resources-available-array",
          "resources-destroyed-array", "resources-updated-array", "root-available", "root-destroyed",
          "styleSheetUpdated", "tabListChanged", "tabNavigated", "target-available-form", "target-destroyed-form",
          "frameUpdate", "propertyChange", "display-change", "scrollable-change", "overflow-change"}

HTML = """<!DOCTYPE html>
<html><head><title>Devtools page</title><link rel="stylesheet" href="style.css"></head>
<body><h1 id="heading" data-kind="demo">Heading</h1>
<p id="first" class="item">One</p><p id="second" class="item">Two</p>
<button id="button">Go</button>
<script src="script.js"></script></body></html>
"""
CSS = ".item { color: rgb(1, 2, 3); padding: 4px; }\n"
SCRIPT = """console.log("logged early");
document.getElementById("button").addEventListener("click", function pressed() {});
var finished = 0;
function inner(value) {
  const doubled = value * 2;
  return doubled;
}
function outer(start) {
  const result = inner(start);
  finished += 1;
  return result;
}
function waits() {
  setTimeout(outer, 500, 1);
}
function stops() {
  debugger;
}
function fails() {
  throw new TypeError("thrown by the page");
}
onmessage = event => window[event.data[0]](...event.data.slice(1));
document.cookie = "flavour=oat";
localStorage.setItem("fruit", "pear");
sessionStorage.setItem("drink", "tea");
indexedDB.open("shop", 1).onupgradeneeded = event => {
  event.target.result.createObjectStore("shelf").put("bread", "first");
};
if (window.caches)
  caches.open("pantry").then(cache => cache.put("jam", new Response("strawberry")));
"""
FILES = {"/": ("text/html", HTML), "/style.css": ("text/css", CSS), "/script.js": ("text/javascript", SCRIPT),
         "/data.json": ("application/json", '{"answer": 42}'), "/slow": ("text/plain", "slow")}


def line(text):
    """The line of SCRIPT that holds a piece of text, counting from one."""
    return next(i for i, row in enumerate(SCRIPT.splitlines(), 1) if text in row)


class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        self.rfile.read(int(self.headers.get("content-length", 0)))
        kind, body = FILES.get(self.path, ("text/plain", None))
        if self.path == "/slow":
            time.sleep(0.4)
        self.send_response(404 if body is None else 200)
        body = (body or "missing").encode()
        for name, value in (("Content-Type", kind), ("Content-Length", len(body)), ("X-Kitchen", "open")):
            self.send_header(name, str(value))
        self.end_headers()
        self.wfile.write(body)

    do_POST = do_GET

    def log_message(self, *args):
        pass


class Failed(Exception):
    """The feature does not work. The text says what came back."""


class Connection:
    """Packets are JSON with their length in bytes and a colon in front."""

    def __init__(self, port):
        self.stream = socket.create_connection(("127.0.0.1", port), timeout=WAIT)
        self.stream.settimeout(None)
        self.packets, self.closed, self.arrived = [], False, threading.Condition()
        threading.Thread(target=self.read, daemon=True).start()

    def read(self):
        try:
            with self.stream.makefile("rb") as file:
                while True:
                    size = b""
                    while (byte := file.read(1)) != b":":
                        if not byte:
                            return
                        size += byte
                    packet = json.loads(file.read(int(size)))
                    with self.arrived:
                        self.packets.append(packet)
                        self.arrived.notify_all()
        except (OSError, ValueError):
            pass
        finally:
            with self.arrived:
                self.closed = True
                self.arrived.notify_all()

    def wait(self, test, what, since=0, timeout=WAIT):
        """Return the first truthy test(packet) from position `since` on."""
        end = time.monotonic() + timeout
        with self.arrived:
            while True:
                while since < len(self.packets):
                    found = test(self.packets[since])
                    since += 1
                    if found:
                        return found
                left = end - time.monotonic()
                if self.closed:
                    raise Failed(f"connection closed while waiting for {what}")
                if left <= 0:
                    raise Failed(f"no {what}")
                self.arrived.wait(left)

    def ask(self, actor, kind, **fields):
        """Send a request and return its answer, passing over events from the same actor."""
        since = len(self.packets)
        raw = json.dumps({"to": actor, "type": kind, **fields}).encode()
        try:
            self.stream.sendall(b"%d:%b" % (len(raw), raw))
        except OSError as error:
            raise Failed(f"connection closed before {kind}") from error
        answer = self.wait(lambda p: p.get("from") == actor and ("error" in p or p.get("type") not in EVENTS) and p,
                           f"answer to {kind}", since)
        if "error" in answer:
            raise Failed(f"{kind}: {answer['error']}")
        return answer

    def close(self):
        try:
            self.stream.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.stream.close()


def check(right, message):
    if not right:
        raise Failed(message)


def short(value):
    return json.dumps(value)[:160]


class Session:
    """One tab of a running browser."""

    def __init__(self, connection, url):
        self.connection, self.url = connection, url
        self.ask = connection.ask
        connection.wait(lambda p: p.get("from") == "root", "greeting")
        # The page may still be loading when the server starts.
        for _ in range(100):
            tabs = [t for t in self.ask("root", "listTabs")["tabs"] if t.get("url") == url]
            if tabs:
                break
            time.sleep(0.1)
        check(tabs, "no tab with the page")
        self.tab = tabs[0]["actor"]
        self.watcher = self.ask(self.tab, "getWatcher", isServerTargetSwitchingEnabled=True)["actor"]
        self.ask(self.watcher, "watchTargets", targetType="frame")
        self.target = connection.wait(
            lambda p: p.get("type") == "target-available-form" and p["target"].get("url") == url and p["target"],
            "target")
        self.console, self.thread = self.target["consoleActor"], self.target["threadActor"]
        for _ in range(100):
            if self.value("document.readyState") == "complete":
                return
            time.sleep(0.1)
        raise Failed("the page did not load")

    @property
    def now(self):
        return len(self.connection.packets)

    # Console

    def evaluate(self, text, **options):
        since = self.now
        started = self.ask(self.console, "evaluateJSAsync", text=text, eager=False, **options)
        return self.connection.wait(
            lambda p: p.get("type") == "evaluationResult" and p.get("resultID") == started["resultID"] and p,
            f"result of {text}", since)

    def value(self, text, **options):
        return self.evaluate(text, **options).get("result")

    def later(self, text):
        """Run something in the page after the console has finished."""
        self.evaluate(f"void setTimeout(() => {{ {text} }}, 50)")

    def call(self, *call):
        """Have the page call one of its functions, so that no console code is on the stack."""
        self.evaluate(f"void setTimeout(() => postMessage({json.dumps(call)}), 50)")

    def string(self, value):
        """A string, or the whole of a long one that arrived in part."""
        if isinstance(value, dict) and value.get("type") == "longString":
            if len(value["initial"]) == value["length"]:
                return value["initial"]
            return self.ask(value["actor"], "substring", start=0, end=value["length"])["substring"]
        return value

    # Resources, such as messages, requests and sources

    def watch(self, kind):
        since = self.now
        self.ask(self.watcher, "watchResources", resourceTypes=[kind])
        return since

    def resource(self, kind, test, what, since, event="resources-available-array"):
        def find(packet):
            if packet.get("type") == event:
                for name, items in packet["array"]:
                    for item in items:
                        if name == kind and test(item):
                            return item
        return self.connection.wait(find, what, since)

    def message(self, text, since):
        def find(item):
            return text in short((item.get("message") or item).get("arguments"))
        item = self.resource("console-message", find, f"console message {text!r}", since)
        return item.get("message") or item

    def request(self, path, run, since=None):
        """Watch the network, start a request from the page and return its entry with later updates."""
        since = self.watch("network-event") if since is None else since
        if run:
            self.later(run)
        event = self.resource("network-event", lambda r: r.get("url", "").endswith(path), f"request for {path}", since)

        def done(update):
            if update.get("resourceId") == event["resourceId"]:
                event.update(update.get("resourceUpdates", {}))
            return "status" in event and event.get("responseEndAvailable", "totalTime" in event)
        try:
            self.resource("network-event", done, "end", since, "resources-updated-array")
        except Failed:
            pass  # The caller looks for the parts it needs.
        return event

    # Inspector

    def node(self, selector):
        if not hasattr(self, "walker"):
            self.inspector = self.target["inspectorActor"]
            walker = self.ask(self.inspector, "getWalker", options={})["walker"]
            self.walker, self.root = walker["actor"], walker["root"]["actor"]
        found = self.ask(self.walker, "querySelector", node=self.root, selector=selector).get("node")
        check(found, f"no node for {selector}")
        return found

    def styles(self, selector, kind, **options):
        node = self.node(selector)["actor"]
        style = self.ask(self.inspector, "getPageStyle")["pageStyle"]["actor"]
        return self.ask(style, kind, node=node, **options)

    def rules(self, selector, wanted):
        """The rules that apply to a node, by their selector text. The style attribute has none."""
        entries = self.styles(selector, "getApplied", inherited=False, matchedSelectors=True, filter="user")["entries"]
        rules = [entry["rule"] for entry in entries if not entry.get("inherited")]
        return [r for r in rules if (r.get("selectors") or []) == wanted]

    # Debugger

    def source(self):
        since = self.watch("source")
        return self.resource("source", lambda s: (s.get("url") or "").endswith("/script.js"), "source script.js", since)

    def attach(self):
        try:
            self.ask(self.thread, "attach", options={})
        except Failed:
            pass  # Firefox attaches by itself. A thread that is not attached cannot pause.
        return self.source()

    def breakpoint(self, text, kind="setBreakpoint", source=None, **options):
        source, row = source or self.attach(), line(text)
        columns = self.ask(source["actor"], "getBreakpointPositionsCompressed",
                           query={"start": {"line": row, "column": 0}, "end": {"line": row + 1, "column": 0}})
        columns = columns["positions"].get(str(row))
        check(columns, f"no breakpoint positions on line {row}")
        actor = self.ask(self.watcher, "getBreakpointListActor")["breakpointList"]["actor"]
        self.ask(actor, kind, location={"sourceUrl": source["url"], "line": row, "column": columns[0]},
                 options=options)
        return source

    def paused(self, since, text=None):
        pause = self.connection.wait(
            lambda p: p.get("from") == self.thread and p.get("type") == "paused" and p.get("frame") and p, "pause", since)
        if text:
            check(pause["frame"]["where"]["line"] == line(text),
                  f"paused on line {pause['frame']['where']['line']} and not {line(text)}")
        return pause

    def run_to(self, text):
        self.breakpoint(text)
        since = self.now
        self.call("outer", 21)
        return self.paused(since, text)

    def resume(self, step=None):
        since = self.now
        self.ask(self.thread, "resume", resumeLimit={"type": step} if step else None)
        return since

    def finishes(self, times):
        for _ in range(20):
            if self.value("finished") == times:
                return
            time.sleep(0.1)
        raise Failed("the page did not carry on")

    # Storage

    def store(self, kind, inside=None):
        since = self.watch(kind)
        store = self.resource(kind, lambda s: s.get("hosts"), f"{kind} resource", since)
        host = next(iter(store["hosts"]))
        # IndexedDB and Cache fill their lists after the first answer.
        for _ in range(20):
            names = [json.dumps(inside)] if inside else None
            data = self.ask(store["actor"], "getStoreObjects", host=host, names=names, options={}).get("data")
            if data:
                break
            time.sleep(0.1)
        return store, host, data

    def stored(self, kind, name, value, inside=None):
        store, host, data = self.store(kind, inside)
        check(any(name in str(item.get("name") or item.get("url")) and
                  value in short(item.get("value", item.get("status"))) for item in data or ()),
              f"{kind} holds {short(data)}")
        return store, host


FEATURES = []


def feature(panel, name):
    def add(function):
        FEATURES.append((panel, name, function))
        return function
    return add


@feature("Console", "Evaluate an expression")
def _(s):
    check(s.value("6 * 7") == 42, "wrong value")


@feature("Console", "Open an object and read its properties")
def _(s):
    grip = s.value("({fruit: 'pear', nested: {deep: 1}})")
    check(isinstance(grip, dict) and grip.get("actor"), f"no object: {short(grip)}")
    found = s.ask(grip["actor"], "enumProperties", options={})["iterator"]
    slice_ = s.ask(found["actor"], "slice", start=0, count=found["count"])["ownProperties"]
    check(slice_.get("fruit", {}).get("value") == "pear" and "nested" in slice_, short(slice_))


@feature("Console", "Report an error thrown by an expression")
def _(s):
    result = s.evaluate("null.missing")
    check(result.get("exceptionMessage") and "null" in str(s.string(result["exceptionMessage"])), short(result))


@feature("Console", "Complete a name")
def _(s):
    answer = s.ask(s.console, "autocomplete", text="document.quer", cursor=13)
    check({"querySelector", "querySelectorAll"} <= set(answer["matches"]), short(answer["matches"]))


@feature("Console", "Show messages as they are logged")
def _(s):
    since = s.watch("console-message")
    s.later("console.warn('logged late', 7)")
    message = s.message("logged late", since)
    check(message["level"] == "warn" and 7 in message["arguments"], short(message))


@feature("Console", "Show messages logged before the tools opened")
def _(s):
    message = s.message("logged early", s.watch("console-message"))
    check(message["level"] == "log", short(message))


@feature("Console", "Show an uncaught error with its place")
def _(s):
    since = s.watch("error-message")
    s.call("fails")
    error = s.resource("error-message", lambda e: "thrown by the page" in short(e), "error", since)
    error = error.get("pageError") or error
    check(error["lineNumber"] == line("throw new") and error["sourceName"].endswith("script.js"),
          f"placed at {error.get('sourceName')}:{error.get('lineNumber')}")


@feature("Inspector", "Read the DOM tree")
def _(s):
    s.node("body")
    html = s.ask(s.walker, "documentElement", node=s.root)["node"]
    body = s.ask(s.walker, "children", node=html["actor"])["nodes"][-1]
    nodes = [n for n in s.ask(s.walker, "children", node=body["actor"])["nodes"] if n["nodeType"] == 1]
    check([n["nodeName"].lower() for n in nodes] == ["h1", "p", "p", "button", "script"], short(nodes))
    attributes = {a["name"]: a["value"] for a in nodes[0]["attrs"]}
    check(attributes == {"id": "heading", "data-kind": "demo"}, short(attributes))


@feature("Inspector", "Read computed styles")
def _(s):
    computed = s.styles("#first", "getComputed", markMatched=True, onlyMatched=False, filter="user")["computed"]
    values = [computed.get(name, {}).get("value") for name in ("color", "padding-top")]
    check(values == ["rgb(1, 2, 3)", "4px"], short(values))


@feature("Inspector", "Read the box model")
def _(s):
    layout = s.styles("#first", "getLayout", autoMargins=True)
    check(layout.get("padding-top") == "4px" and layout.get("width"), short(layout))


@feature("Inspector", "Read the rules that match an element")
def _(s):
    rules = s.rules("#first", [".item"])
    check(rules, "no .item rule")
    found = {d["name"]: d["value"] for d in rules[0]["declarations"]}
    check(found.get("color") == "rgb(1, 2, 3)" and found.get("padding") == "4px", short(found))


def set_color(s, wanted):
    rules = s.rules("#first", wanted)
    check(rules, f"no rule for {wanted}")
    s.ask(rules[0]["actor"], "setRuleText", newText="color: rgb(9, 9, 9); padding: 4px;",
          modifications=[{"type": "set", "index": 0, "name": "color", "value": "rgb(9, 9, 9)", "priority": ""}])
    return [s.value(f"getComputedStyle(document.getElementById('{i}')).color") for i in ("first", "second")]


@feature("Inspector", "Change an element's own style")
def _(s):
    colors = set_color(s, [])
    check(colors == ["rgb(9, 9, 9)", "rgb(1, 2, 3)"], short(colors))


@feature("Inspector", "Change a rule in a style sheet")
def _(s):
    colors = set_color(s, [".item"])
    check(colors[0] == "rgb(9, 9, 9)", "the element did not change")
    check(colors[1] == "rgb(9, 9, 9)", "only the selected element changed, and not the rule")


@feature("Inspector", "Add a rule")
def _(s):
    s.watch("stylesheet")
    s.styles("#first", "addNewRule", pseudoClasses=[])
    check(s.value("[...document.styleSheets].some(s => [...s.cssRules].some(r => r.selectorText === '#first'))"),
          "no new rule")


@feature("Inspector", "Hold an element in :hover")
def _(s):
    node = s.node("#first")["actor"]
    s.ask(s.walker, "addPseudoClassLock", node=node, pseudoClass=":hover", enabled=True)
    check(s.value("document.getElementById('first').matches(':hover')") is True, "not hovered")


@feature("Inspector", "Edit an attribute")
def _(s):
    s.ask(s.node("#first")["actor"], "modifyAttributes", modifications=[{"attributeName": "class", "newValue": "new"}])
    check(s.value("document.getElementById('first').className") == "new", "not changed")


@feature("Inspector", "Edit an element's HTML")
def _(s):
    node = s.node("#first")["actor"]
    s.ask(s.walker, "setOuterHTML", node=node, value="<em id=first>Three</em>")
    check(s.value("document.getElementById('first').localName") == "em", "not changed")


@feature("Inspector", "Delete an element")
def _(s):
    node = s.node("#first")["actor"]
    s.ask(s.walker, "removeNode", node=node)
    check(s.value("document.getElementById('first') === null") is True, "still there")


def mutation(s, script, test):
    s.node("body")
    html = s.ask(s.walker, "documentElement", node=s.root)["node"]
    s.ask(s.walker, "children", node=s.ask(s.walker, "children", node=html["actor"])["nodes"][-1]["actor"])
    since = s.now
    s.later(script)
    s.connection.wait(lambda p: p.get("from") == s.walker and p.get("type") == "newMutations", "newMutations", since)
    changes = s.ask(s.walker, "getMutations", cleanup=True)["mutations"]
    check(any(test(change) for change in changes), short(changes))


@feature("Inspector", "Follow an attribute that a script changes")
def _(s):
    mutation(s, "document.getElementById('first').title = 'new'",
             lambda m: m["type"] == "attributes" and m["attributeName"] == "title" and m["newValue"] == "new")


@feature("Inspector", "Follow an element that a script adds")
def _(s):
    mutation(s, "document.body.append(document.createElement('hr'))", lambda m: m["type"] == "childList")


@feature("Inspector", "List event listeners")
def _(s):
    events = s.ask(s.node("#button")["actor"], "getEventListenerInfo")["events"]
    check([e["type"] for e in events] == ["click"], short(events))


@feature("Network", "List a request with its method")
def _(s):
    event = s.request("/data.json", "fetch('data.json')")
    check(event["method"] == "GET", short(event))


@feature("Network", "List the requests of a page load")
def _(s):
    since = s.watch("network-event")
    s.ask(s.tab, "reloadDescriptor", options={})
    for path in ("/", "/style.css", "/script.js"):
        s.resource("network-event", lambda r: r.get("url", "").endswith(path), f"request for {path}", since)


@feature("Network", "Show the status")
def _(s):
    for path, status in (("/data.json", "200"), ("/missing", "404")):
        event = s.request(path, f"fetch('{path}')", since=None if path == "/data.json" else s.now)
        check(str(event.get("status", "")).startswith(status), f"{path} has status {event.get('status')}")


@feature("Network", "Show the timing")
def _(s):
    event = s.request("/slow", "fetch('slow')")
    answer = s.ask(event["actor"], "getEventTimings")
    # The server waits 400 ms before it answers.
    check(300 <= answer["timings"]["wait"] <= 2000, short(answer["timings"]))


def headers(s, kind):
    event = s.request("/data.json", "fetch('data.json', {headers: {'X-Cook': 'yes'}})")
    return {h["name"].lower(): s.string(h["value"]) for h in s.ask(event["actor"], kind)["headers"]}


@feature("Network", "Show request headers")
def _(s):
    found = headers(s, "getRequestHeaders")
    check(found.get("x-cook") == "yes" and "user-agent" in found, short(found))


@feature("Network", "Show response headers")
def _(s):
    found = headers(s, "getResponseHeaders")
    check(found.get("x-kitchen") == "open", short(found))


@feature("Network", "Show the sent body")
def _(s):
    event = s.request("/data.json", "fetch('data.json', {method: 'POST', body: 'eggs=2'})")
    data = s.ask(event["actor"], "getRequestPostData")["postData"]
    check(event["method"] == "POST" and "eggs=2" in str(s.string(data.get("text"))), short(data))


@feature("Network", "Show the response body")
def _(s):
    event = s.request("/data.json", "fetch('data.json').then(r => r.text())")
    content = s.ask(event["actor"], "getResponseContent")["content"]
    check(s.string(content["text"]) == FILES["/data.json"][1], short(content))


@feature("Network", "Block a URL")
def _(s):
    actor = s.ask(s.watcher, "getNetworkParentActor")["network"]["actor"]
    s.watch("network-event")
    s.ask(actor, "setBlockedUrls", urls=["data.json"])
    s.evaluate("window.outcome = null; void fetch('data.json').then(() => outcome = 'loaded', () => outcome = 'blocked')")
    for _ in range(20):
        outcome = s.value("outcome")
        if isinstance(outcome, str):
            break
        time.sleep(0.1)
    check(outcome == "blocked", f"the request {outcome}")


@feature("Debugger", "List the sources")
def _(s):
    s.source()


@feature("Debugger", "Show a source")
def _(s):
    check(s.string(s.ask(s.source()["actor"], "source")["source"]) == SCRIPT, "different text")


@feature("Debugger", "Pause at a breakpoint")
def _(s):
    s.run_to("doubled = value")


@feature("Debugger", "Remove a breakpoint")
def _(s):
    source = s.breakpoint("doubled = value")
    since = s.now
    s.call("outer", 1)
    s.paused(since)
    s.breakpoint("doubled = value", "removeBreakpoint", source)
    s.resume()
    s.finishes(1)
    s.call("outer", 2)
    s.finishes(2)


@feature("Debugger", "Pause at a breakpoint with a condition")
def _(s):
    s.breakpoint("doubled = value", condition="value === 30")
    since = s.now
    s.call("outer", 1)
    s.call("outer", 30)
    pause = s.paused(since, "doubled = value")
    check(s.value("value", frameActor=pause["frame"]["actor"]) == 30, "paused although the condition was false")


@feature("Debugger", "Pause at a debugger statement")
def _(s):
    s.attach()
    since = s.now
    s.call("stops")
    s.paused(since, "debugger;")


@feature("Debugger", "Pause on an exception")
def _(s):
    s.attach()
    actor = s.ask(s.watcher, "getThreadConfigurationActor")["configuration"]["actor"]
    s.ask(actor, "updateConfiguration", configuration={"pauseOnExceptions": True, "ignoreCaughtExceptions": False})
    since = s.now
    s.call("fails")
    s.paused(since, "throw new")


@feature("Debugger", "Pause on request")
def _(s):
    s.attach()
    # The pause comes when a script next runs.
    s.call("waits")
    time.sleep(0.2)
    since = s.now
    s.ask(s.thread, "interrupt", when="onNext")
    s.paused(since)


@feature("Debugger", "Resume")
def _(s):
    s.run_to("doubled = value")
    s.resume()
    s.finishes(1)


@feature("Debugger", "Step over")
def _(s):
    s.run_to("result = inner")
    s.paused(s.resume("next"), "finished += 1")


@feature("Debugger", "Step in")
def _(s):
    s.run_to("result = inner")
    s.paused(s.resume("step"), "doubled = value")


@feature("Debugger", "Step out")
def _(s):
    s.run_to("doubled = value")
    since = s.resume("finish")
    where = s.paused(since)["frame"]["where"]["line"]
    if where == line("return doubled"):  # Firefox first stops as the function returns.
        s.paused(s.resume("finish"), "result = inner")
    else:
        check(where in (line("result = inner"), line("finished += 1")), f"paused on line {where}")


@feature("Debugger", "Show the call stack")
def _(s):
    s.run_to("doubled = value")
    frames = s.ask(s.thread, "frames", start=0, count=10)["frames"]
    seen = [(f.get("displayName"), f["where"]["line"]) for f in frames[:2]]
    check(seen == [("inner", line("doubled = value")), ("outer", line("result = inner"))], short(seen))


@feature("Debugger", "Show local variables")
def _(s):
    pause = s.run_to("return doubled")
    scope = s.ask(pause["frame"]["actor"], "getEnvironment")
    seen = {}
    while scope and not {"value", "doubled"} <= set(seen):
        bindings = scope.get("bindings", {})
        seen.update(bindings.get("variables", {}))
        for argument in bindings.get("arguments", []):
            seen.update(argument)
        scope = scope.get("parent")
    values = [seen.get(name, {}).get("value") for name in ("value", "doubled")]
    check(values == [21, 42], short(values))


@feature("Debugger", "Evaluate in the paused function")
def _(s):
    pause = s.run_to("return doubled")
    check(s.value("doubled + 1", frameActor=pause["frame"]["actor"]) == 43, "wrong value")


@feature("Storage", "Show cookies")
def _(s):
    s.stored("cookies", "flavour", "oat")


@feature("Storage", "Show local storage")
def _(s):
    s.stored("local-storage", "fruit", "pear")


@feature("Storage", "Change local storage")
def _(s):
    store, host = s.stored("local-storage", "fruit", "pear")
    s.ask(store["actor"], "editItem", data={"host": host, "field": "value", "oldValue": "pear", "newValue": "plum",
                                            "items": {"name": "fruit", "value": "plum"}})
    check(s.value("localStorage.getItem('fruit')") == "plum", "not changed")


@feature("Storage", "Show session storage")
def _(s):
    s.stored("session-storage", "drink", "tea")


@feature("Storage", "Show IndexedDB")
def _(s):
    s.stored("indexed-db", "first", "bread", ["shop (default)", "shelf"])


@feature("Storage", "Show cached responses")
def _(s):
    s.stored("Cache", "jam", "", ["pantry"])


FIREFOX_PREFS = {
    "devtools.debugger.remote-enabled": True, "devtools.debugger.prompt-connection": False,
    "devtools.chrome.enabled": True, "browser.shell.checkDefaultBrowser": False,
    "browser.startup.homepage_override.mstone": "ignore", "datareporting.policy.dataSubmissionEnabled": False,
    "toolkit.telemetry.reportingpolicy.firstRun": False, "app.normandy.enabled": False,
    "services.settings.server": "data:,", "network.captive-portal-service.enabled": False,
    "network.connectivity-service.enabled": False, "network.proxy.type": 0, "browser.aboutwelcome.enabled": False,
}


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def command(product, binary, port, profile, url, experimental):
    if product == "firefox":
        rows = (f"user_pref({json.dumps(k)}, {json.dumps(v)});\n" for k, v in FIREFOX_PREFS.items())
        (Path(profile) / "user.js").write_text("".join(rows))
        return [binary, "--headless", "--no-remote", "--profile", profile, f"--start-debugger-server={port}", url]
    extra = ["--enable-experimental-web-platform-features"] if experimental else []
    return [binary, "--headless", f"--devtools=127.0.0.1:{port}", f"--config-dir={profile}", *extra, url]


def attempt(product, binary, url, function, experimental=True):
    """Run one feature in a fresh browser. Return an empty string if it works, or else the reason."""
    port = free_port()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        process = subprocess.Popen(command(product, str(binary), port, profile, url, experimental),
                                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        connection = None
        try:
            end = time.monotonic() + START
            while connection is None:
                try:
                    connection = Connection(port)
                except OSError:
                    if process.poll() is not None or time.monotonic() > end:
                        raise RuntimeError(f"{binary} did not start its devtools server") from None
                    time.sleep(0.1)
            try:
                function(Session(connection, url))
                reason = ""
            except Failed as error:
                reason = str(error)
            except (KeyError, TypeError, IndexError, AttributeError) as error:
                reason = f"unexpected answer: {type(error).__name__} {error}"
            time.sleep(0.1)
            if process.poll() is not None:
                reason = f"the browser stopped with status {process.returncode}, {reason or 'after answering'}"
            return reason
        finally:
            if connection:
                connection.close()
            process.terminate()
            try:
                process.wait(10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def run(product, binary, workers=4, repeat=1, only="", experimental=True):
    """Return {panel: {feature: [reason of each run]}}."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), Page)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    chosen = [f for f in FEATURES if only.lower() in f"{f[0]}: {f[1]}".lower()]
    try:
        with ThreadPoolExecutor(workers) as pool:
            jobs = [(panel, name, pool.submit(attempt, product, binary, url, function, experimental))
                    for _ in range(repeat) for panel, name, function in chosen]
            result = {}
            for panel, name, job in jobs:
                # The port changes between runs, so leave it out of the reasons.
                reason = job.result().replace(url, "/")
                result.setdefault(panel, {}).setdefault(name, []).append(reason)
            return result
    finally:
        server.shutdown()
        server.server_close()


def works(reasons):
    """A feature counts if it worked in most runs. The table still names one that sometimes fails."""
    return 2 * sum(not reason for reason in reasons) > len(reasons)


def counts(result):
    """Return {panel: [working, tried]} with a total at the end."""
    rows = {panel: [sum(map(works, features.values())), len(features)] for panel, features in result.items()}
    rows["All"] = [sum(row[i] for row in rows.values()) for i in (0, 1)]
    return rows


def table(browsers):
    """A Markdown table of the panels, then one of the features that failed in any run."""
    names = list(browsers)
    rule = "|---|" + "---:|" * len(names)
    lines = ["| Panel | " + " | ".join(names) + " |", rule]
    totals = {name: counts(result) for name, result in browsers.items()}
    for panel in totals[names[0]]:
        lines.append(f"| {panel} | " + " | ".join("{} of {}".format(*totals[n][panel]) for n in names) + " |")
    lines += ["", "| Feature | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    for panel, features in browsers[names[0]].items():
        for feature_ in features:
            cells = [browsers[n][panel][feature_] for n in names]
            if any(map(any, cells)):
                text = ["yes" if not any(c) else next(filter(None, c)).replace("|", "\\|") for c in cells]
                text = [t + (f" ({sum(not r for r in c)} of {len(c)} runs)" if any(c) and not all(c) else "")
                        for t, c in zip(text, cells)]
                lines.append(f"| {panel}: {feature_} | " + " | ".join(text) + " |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--servo", action="append", default=[], metavar="NAME=PATH",
                        help="a servoshell binary, named after its stage")
    parser.add_argument("--firefox", action="append", default=[], metavar="NAME=PATH",
                        help="a Firefox binary, as the control")
    parser.add_argument("--only", default="", help="run the features whose panel or name holds this text")
    parser.add_argument("--repeat", type=int, default=1, help="runs of each feature, best an odd number")
    parser.add_argument("--workers", type=int, default=4, help="browsers at once")
    parser.add_argument("--no-experimental", action="store_true",
                        help="leave Servo's experimental web platform features off")
    parser.add_argument("--save", action="store_true", help=f"write {SAVED.relative_to(DATA.parent)}")
    parser.add_argument("--saved", action="store_true", help="print the saved result and run nothing")
    args = parser.parse_args()
    if args.saved:
        print(table(json.loads(SAVED.read_text())["browsers"]))
        return
    if args.save and args.only:
        parser.error("Save a run of every feature")
    browsers = {}
    for product, entries in (("servo", args.servo), ("firefox", args.firefox)):
        for entry in entries:
            name, separator, path = entry.partition("=")
            if not separator:
                parser.error(f"Expected NAME=PATH and not {entry}")
            browsers[name] = run(product, Path(path).resolve(), args.workers, args.repeat, args.only,
                                 not args.no_experimental)
    if not browsers:
        parser.error("Name at least one browser")
    print(table(browsers))
    if args.save:
        SAVED.write_text(json.dumps({"servo": PINS["servo"], "repeat": args.repeat, "browsers": browsers}, indent=1) + "\n")


if __name__ == "__main__":
    main()
