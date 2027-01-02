"""Check the pending getTree command with local pages and a temporary WebDriver browser.

Use --control for the same build with only the loopback prerequisite. Both builds
must support Classic New Session, session.status and the Classic window commands.
"""
import argparse
import asyncio
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from threading import Thread

if not __debug__:
    raise SystemExit("Enable assertions by removing -O or -OO and unsetting PYTHONOPTIMIZE.")

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from servo_browser import Browser  # noqa: E402

TREE = "browsingContext.getTree"


@contextmanager
def pages():
    class Page(BaseHTTPRequestHandler):
        def do_GET(self):
            body = {
                "/root": '<iframe src="/child"></iframe><iframe src="/sibling"></iframe>',
                "/child": '<iframe src="/leaf"></iframe>',
                "/leaf": '<title>Leaf</title>',
                "/sibling": '<title>Sibling</title>',
                "/next": '<title>Next document</title>',
            }.get(self.path)
            if body is None:
                self.send_error(404)
                return
            data = ("<!doctype html>" + body).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Page) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


def passed(name):
    print(json.dumps({"check": name, "status": "PASS"}), flush=True)


async def check(browser, connect, origin, control):
    browser.call("DELETE", "")
    browser.session = None
    response = browser.call("POST", "/session", {"capabilities": {"alwaysMatch": {"webSocketUrl": True}}})
    browser.session = response["sessionId"]
    async with connect(response["capabilities"]["webSocketUrl"]) as socket:
        counter = 0

        async def call(method, error=None, **params):
            nonlocal counter
            counter += 1
            await socket.send(json.dumps({"id": counter, "method": method, "params": params}))
            reply = json.loads(await asyncio.wait_for(socket.recv(), 8))
            assert reply["id"] == counter
            if error:
                assert reply["type"] == "error" and reply["error"] == error, (method, reply.get("error"))
                return None
            assert reply["type"] == "success", (method, reply.get("error"))
            return reply["result"]

        async def tree(**params):
            return (await call(TREE, **params))["contexts"]

        assert (await call("session.status"))["ready"] is False
        root = browser.call("GET", "/window")
        browser.call("POST", "/url", {"url": origin + "/root"})
        assert browser.run("return document.readyState") == "complete"
        passed("session_ready")
        if control:
            await call(TREE, "unknown command")
            passed("absent_on_control")
        else:
            top, = await tree()
            assert top["context"] == root and top["url"] == origin + "/root"
            assert top["parent"] is None and top["userContext"] == "default"
            assert isinstance(top["clientWindow"], str) and top["clientWindow"]
            assert top["originalOpener"] is None and top["hasPlannedNavigation"] is False
            passed("classic_root")
            child, sibling = top["children"]
            leaf, = child["children"]
            for entry, path in ((child, "/child"), (sibling, "/sibling"), (leaf, "/leaf")):
                assert entry["url"] == origin + path and "parent" not in entry
            assert sibling["children"] == leaf["children"] == []
            assert len({node["context"] for node in (top, child, leaf, sibling)}) == 4
            passed("siblings_and_descendants")
            assert await tree(maxDepth=0) == [dict(top, children=None)]
            assert await tree(root=root, maxDepth=1) == [
                dict(top, children=[dict(child, children=None), dict(sibling, children=None)])]
            assert await tree(root=root, maxDepth=2**53 - 1) == [top]
            passed("depth_and_stable_ids")
            assert await tree(root=child["context"]) == [dict(child, parent=root)]
            assert await tree(root=leaf["context"]) == [dict(leaf, parent=child["context"])]
            passed("subtree_parents")
            await call(TREE, "invalid argument", maxDepth=-1)
            await call(TREE, "invalid argument", root=False)
            await call(TREE, "no such frame", root="missing")
            assert await tree() == [top]
            passed("invalid_requests_preserve_tree")

        browser.call("POST", "/url", {"url": origin + "/next"})
        assert browser.run("return document.title") == "Next document"
        if not control:
            current, = await tree()
            assert current["context"] == root and current["url"] == origin + "/next" and current["children"] == []
            for frame in (child, sibling, leaf):
                await call(TREE, "no such frame", root=frame["context"])
            passed("classic_navigation_retires_frames")
        assert browser.call("GET", "/window") == root
        passed("classic_handle_stable")

        # This entry adds no event or navigation support.
        await call("session.subscribe", "unknown command", events=["network.fetchError"])
        await call("browsingContext.navigate", "unknown command", context=root, url=origin + "/root", wait="complete")
        assert browser.call("GET", "/url") == origin + "/next"
        assert (await call("session.status"))["ready"] is False
        passed("commands_outside_scope_stay_unsupported")

        # Create a second tab using Classic. A tree query must not switch the selected tab.
        other = browser.call("POST", "/window/new", {"type": "tab"})["handle"]
        browser.call("POST", "/window", {"handle": other})
        browser.call("POST", "/url", {"url": origin + "/leaf"})
        handles = browser.call("GET", "/window/handles")
        assert len(handles) == 2 and set(handles) == {root, other}
        if not control:
            roots = await tree()
            assert [r["context"] for r in roots] == [root, other]
            assert [r["url"] for r in roots] == [origin + "/next", origin + "/leaf"]
            assert await tree(root=root) == [roots[0]]
            assert await tree(root=other) == [roots[1]]
            assert all(r["parent"] is None and r["children"] == [] for r in roots)
            passed("two_roots_and_selection")
        assert browser.call("GET", "/window") == other
        passed("classic_tab_selection")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--wpt", required=True, type=Path)
    parser.add_argument("--log", type=Path)
    parser.add_argument("--control", action="store_true")
    args = parser.parse_args()
    sys.path.insert(0, str(args.wpt / "tools/third_party/websockets/src"))
    from websockets import connect

    with Browser(args.binary, args=["--multiprocess"], log=args.log) as browser, pages() as origin:
        asyncio.run(asyncio.wait_for(check(browser, connect, origin, args.control), 60))
