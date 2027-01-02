"""Exercise pending browsing context commands on a disposable loopback session.

The control ends at wdbiditree. The candidate also has wdbidicontexts.
Use the pinned WPT checkout for the WebSocket client.
"""
import argparse
import asyncio
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from threading import Event, Thread
from urllib.parse import urlsplit
from uuid import UUID

if not __debug__:
    raise SystemExit("Enable assertions by removing -O or -OO and unsetting PYTHONOPTIMIZE.")

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from servo_browser import Browser  # noqa: E402

CONTEXT = "browsingContext."
CREATED = CONTEXT + "contextCreated"
DESTROYED = CONTEXT + "contextDestroyed"
STARTED = CONTEXT + "navigationStarted"
COMMITTED = CONTEXT + "navigationCommitted"
PARSED = CONTEXT + "domContentLoaded"
LOADED = CONTEXT + "load"
FRAGMENT = CONTEXT + "fragmentNavigated"
HISTORY = CONTEXT + "historyUpdated"


def passed(check):
    print(json.dumps({"check": check, "status": "PASS"}), flush=True)


@contextmanager
def fixture():
    arrived, release = Event(), Event()
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            pages = {
                "/first": "<title>First</title>",
                "/second": "<title>Second</title>",
                "/framed": '<iframe src="/child"></iframe>',
                "/child": "<title>Child</title>",
                "/pending": '<title>Pending</title><img src="/image.svg">',
            }
            if self.path == "/image.svg":
                arrived.set()
                if not release.wait(20):
                    self.send_error(504)
                    return
                mime, data = "image/svg+xml", b'<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>'
            elif self.path in pages:
                mime, data = "text/html", ("<!doctype html>" + pages[self.path]).encode()
            else:
                self.send_error(404)
                return
            requests.append(self.path)
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", requests, arrived, release
        finally:
            release.set()
            server.shutdown()
            thread.join()


class Client:
    def __init__(self, socket):
        self.socket = socket
        self.current = 0
        self.events = []
        self.replies = {}
        self.waiting = set()

    async def send(self, method, **params):
        self.current += 1
        self.waiting.add(self.current)
        await self.socket.send(json.dumps({"id": self.current, "method": method, "params": params}))
        return self.current

    async def receive(self):
        message = json.loads(await asyncio.wait_for(self.socket.recv(), 10))
        if message["type"] == "event":
            self.events.append((message["method"], message["params"]))
        else:
            ident = message["id"]
            assert type(ident) is int and ident in self.waiting, ident
            self.waiting.remove(ident)
            self.replies[ident] = message

    async def result(self, ident, error=None):
        assert ident in self.replies or ident in self.waiting
        while ident not in self.replies:
            await self.receive()
        reply = self.replies.pop(ident)
        if error:
            assert reply["type"] == "error" and reply["error"] == error, (ident, reply.get("error"))
            return
        assert reply["type"] == "success", (ident, reply.get("error"))
        return reply["result"]

    async def call(self, method, error=None, **params):
        return await self.result(await self.send(method, **params), error)

    async def until(self, method, context, url=None):
        while True:
            for name, params in self.events:
                if name == method and params["context"] == context and (url is None or params["url"] == url):
                    return params
            await self.receive()

    async def status(self):
        assert (await self.call("session.status"))["ready"] is False

    async def tree(self, **params):
        return (await self.call(CONTEXT + "getTree", **params))["contexts"]

    async def subscribe(self, *events, **scope):
        sub = (await self.call("session.subscribe", events=list(events), **scope))["subscription"]
        assert str(UUID(sub)) == sub
        return sub

    def assert_sequence(self, tab, names, result):
        rows = [(name, params) for name, params in self.events if params["context"] == tab]
        assert [name for name, _ in rows] == names, [name for name, _ in rows]
        assert result["navigation"] and isinstance(result["navigation"], str)
        for _, event in rows:
            assert event["url"] == result["url"] and event["navigation"] == result["navigation"]
            assert type(event["timestamp"]) is int and event["timestamp"] > 0


async def check(browser, connect, site, control):
    origin, requests, arrived, release = site
    browser.call("DELETE", "")
    browser.session = None
    session = browser.call("POST", "/session", {"capabilities": {"alwaysMatch": {"webSocketUrl": True}}})
    browser.session = session["sessionId"]
    url = session["capabilities"]["webSocketUrl"]
    assert url == f"ws://127.0.0.1:{urlsplit(url).port}/session/{browser.session}"
    main = browser.call("GET", "/window")
    browser.run("document.title = 'Original'")
    async with connect(url) as first, connect(url) as second:
        client, other = Client(first), Client(second)
        call = client.call
        await client.status()
        await other.status()
        top, = await client.tree()
        assert top["context"] == main and top["parent"] is None
        passed("two_connections_one_classic_session")
        if control:
            for method, params in (
                (CONTEXT + "create", {"type": "tab"}),
                (CONTEXT + "navigate", {"context": main, "url": origin + "/first"}),
                (CONTEXT + "reload", {"context": main}),
                (CONTEXT + "activate", {"context": main}),
                (CONTEXT + "close", {"context": "missing"}),
                ("session.subscribe", {"events": [LOADED]}),
                ("session.unsubscribe", {"events": [LOADED]}),
            ):
                await call(method, "unknown command", **params)
            assert requests == [] and await client.tree() == [top]
            passed("control_has_only_snapshot_and_status")
        else:
            await call(CONTEXT + "create", "invalid argument", type="invalid")
            await call(CONTEXT + "activate", "no such frame", context="missing")
            await call(CONTEXT + "navigate", "invalid argument", context=main, url=origin, wait="invalid")
            await call("session.subscribe", "invalid argument", events=[LOADED, "browsingContext.invalid"])
            await call("session.subscribe", "no such frame", events=[LOADED], contexts=["missing"])
            assert requests == [] and not client.events
            passed("invalid_commands_have_no_side_effects")

            scope = await client.subscribe("browsingContext", CREATED, contexts=[main])
            assert [(n, c["context"]) for n, c in client.events] == [(CREATED, main)]
            watch = await other.subscribe(CREATED, DESTROYED, LOADED)
            assert [(n, c["context"]) for n, c in other.events] == [(CREATED, main)]
            client.events.clear()
            other.events.clear()
            tab = (await call(CONTEXT + "create", type="tab", background=True))["context"]
            created = await other.until(CREATED, tab)
            assert created["url"] == "about:blank" and created["parent"] is None
            assert created["userContext"] == "default"
            assert tab != main and set(browser.call("GET", "/window/handles")) == {main, tab}
            assert browser.call("GET", "/window") == main
            await client.status()
            assert not client.events
            passed("snapshot_and_scoped_creation")

            await call(CONTEXT + "activate", context=tab)
            assert browser.call("GET", "/window") == main
            await call(CONTEXT + "activate", context=main)
            assert browser.call("GET", "/title") == "Original"
            passed("activation_preserves_classic_handle")

            all_tabs = await client.subscribe("browsingContext")
            assert [(n, c["context"]) for n, c in client.events] == [(CREATED, tab)]
            client.events.clear()
            extra = await client.subscribe(LOADED, LOADED, contexts=[tab])
            assert len({scope, all_tabs, extra, watch}) == 4 and not client.events
            await call("session.unsubscribe", "invalid argument", subscriptions=[all_tabs, "missing"])
            await other.call("session.unsubscribe", "invalid argument", subscriptions=[all_tabs])
            passed("overlap_and_atomic_unsubscribe")

            first = await call(CONTEXT + "navigate", context=tab, url=origin + "/first", wait="complete")
            await client.until(LOADED, tab, first["url"])
            await other.until(LOADED, tab, first["url"])
            assert first["url"] == origin + "/first"
            client.assert_sequence(tab, [STARTED, COMMITTED, PARSED, LOADED], first)
            assert (await client.tree(root=tab))[0]["url"] == first["url"]
            assert requests.count("/first") == 1
            passed("navigation_lifecycle_and_single_delivery")

            client.events.clear()
            fragment = await call(CONTEXT + "navigate", context=tab, url="#part", wait="complete")
            await client.until(FRAGMENT, tab, fragment["url"])
            assert fragment["url"] == first["url"] + "#part"
            assert fragment["navigation"] != first["navigation"]
            client.assert_sequence(tab, [FRAGMENT], fragment)
            assert requests.count("/first") == 1
            passed("same_document_fragment_without_reload")

            client.events.clear()
            navigation = await client.send(CONTEXT + "navigate", context=tab,
                                           url=origin + "/pending", wait="complete")
            try:
                assert await asyncio.to_thread(arrived.wait, 8)
                await client.until(PARSED, tab, origin + "/pending")
                await client.status()
                assert navigation not in client.replies
                assert all(name != LOADED for name, _ in client.events)
            finally:
                release.set()
            completed = await client.result(navigation)
            await client.until(LOADED, tab, completed["url"])
            assert completed["url"] == origin + "/pending" and requests.count("/image.svg") == 1
            client.assert_sequence(tab, [STARTED, COMMITTED, PARSED, LOADED], completed)
            passed("status_while_navigation_waits_for_resource")

            client.events.clear()
            await call("session.unsubscribe", subscriptions=[all_tabs])
            await call("session.unsubscribe", events=[LOADED], contexts=[tab])
            await call("session.unsubscribe", subscriptions=[extra])
            second = await call(CONTEXT + "navigate", context=tab, url="/second", wait="interactive")
            await other.until(LOADED, tab, origin + "/second")
            await client.status()
            assert second["url"] == origin + "/second" and not client.events
            passed("selective_removal_with_live_witness")

            history = await client.subscribe(HISTORY, contexts=[tab])
            browser.call("POST", "/window", {"handle": tab})
            try:
                for action, suffix in (("pushState", "#push"), ("replaceState", "#replace")):
                    expected = second["url"] + suffix
                    actual = browser.run("history[arguments[0]]({}, '', arguments[1]); return location.href",
                                         action, suffix)
                    assert actual == expected
                    update = await client.until(HISTORY, tab, expected)
                    assert "navigation" not in update
                    assert type(update["timestamp"]) is int and update["timestamp"] > 0
                    assert (await client.tree(root=tab))[0]["url"] == expected
            finally:
                browser.call("POST", "/window", {"handle": main})
            await call("session.unsubscribe", subscriptions=[history])
            assert [event for event, _ in client.events] == [HISTORY, HISTORY]
            assert requests.count("/second") == 1 and browser.call("GET", "/window") == main
            client.events.clear()
            passed("history_updates_without_document_load")

            local = await client.subscribe(LOADED, CREATED, DESTROYED, contexts=[tab])
            assert [(n, c["context"]) for n, c in client.events] == [(CREATED, tab)]
            client.events.clear()
            await call(CONTEXT + "navigate", context=tab, url=origin + "/framed", wait="complete")
            root, = await client.tree(root=tab)
            child, = root["children"]
            frame = child["context"]
            assert child["url"] == origin + "/child"
            assert (await client.until(CREATED, frame))["parent"] == tab
            await client.until(LOADED, frame, child["url"])
            await call(CONTEXT + "activate", "invalid argument", context=frame)
            await call(CONTEXT + "close", "invalid argument", context=frame)
            passed("descendant_scope_and_top_level_restrictions")

            client.events.clear()
            result = await call(CONTEXT + "reload", context=tab, wait="complete")
            await client.until(DESTROYED, frame)
            await client.until(LOADED, tab, result["url"])
            assert result["url"] == origin + "/framed"
            await call(CONTEXT + "getTree", "no such frame", root=frame)
            assert requests.count("/framed") == 2
            passed("reload_retires_old_frame")

            await call("session.unsubscribe", subscriptions=[scope, local])
            await call(CONTEXT + "close", context=tab)
            await other.until(DESTROYED, tab)
            await other.call("session.unsubscribe", subscriptions=[watch])
            await call(CONTEXT + "getTree", "no such frame", root=tab)
            assert [c["context"] for c in await client.tree()] == [main]
            passed("close_and_restore_original_tab")
        await client.status()
        assert browser.call("GET", "/window") == main
        assert browser.call("GET", "/title") == "Original"
        for connection in (client, other):
            assert not connection.waiting and not connection.replies
        assert browser.alive
        passed("classic_session_survives")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--wpt", type=Path, required=True)
    parser.add_argument("--log", type=Path)
    parser.add_argument("--control", action="store_true")
    args = parser.parse_args()
    sys.path.insert(0, str(args.wpt / "tools/third_party/websockets/src"))
    from websockets import connect
    with Browser(args.binary, args=["--multiprocess"], log=args.log) as browser, fixture() as site:
        asyncio.run(asyncio.wait_for(check(browser, connect, site, args.control), 90))
