"""Exercise Classic session creation and a real BiDi WebSocket on loopback.

Run with python3 servo/bench/webdriver-bidi.py PATH_TO_SERVO --wpt PATH_TO_WPT.
The pinned WPT checkout supplies the Python websockets client. No test server is needed.
"""
import argparse
import asyncio
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from servo_browser import Browser  # noqa: E402


async def check(browser, connect):
    def create(candidates):
        response = browser.call("POST", "/session", {"capabilities": {"firstMatch": candidates}})
        browser.session = response["sessionId"]
        return response["capabilities"]

    def delete():
        browser.call("DELETE", "")
        browser.session = None
        assert browser.call("GET", "/status")["ready"] is True

    async def status(socket, command_id):
        await socket.send(json.dumps({"id": command_id, "method": "session.status", "params": {}}))
        response = json.loads(await asyncio.wait_for(socket.recv(), 5))
        assert response["type"] == "success" and response["id"] == command_id
        assert response["result"]["ready"] is False
        assert isinstance(response["result"]["message"], str)

    # Browser starts with a Classic session. Only the selected capabilities may opt in.
    delete()
    classic = create([{"browserName": "other", "webSocketUrl": True}, {}])
    assert "webSocketUrl" not in classic
    delete()
    print("Classic firstMatch and deletion passed", flush=True)

    capabilities = create([{"webSocketUrl": True}])
    assert capabilities["acceptInsecureCerts"] is False
    url = capabilities["webSocketUrl"]
    port = urlsplit(url).port
    assert port and url == f"ws://127.0.0.1:{port}/session/{browser.session}"
    browser.run("document.title = 'Before BiDi'")
    async with connect(url) as socket:
        await status(socket, 0)
    assert browser.call("GET", "/title") == "Before BiDi"
    print("BiDi status and HTTP session after disconnect passed", flush=True)

    async with connect(url) as first, connect(url) as second:
        await asyncio.gather(status(first, 5), status(second, 9))
        assert browser.run("return 6 * 7") == 42
        delete()
        for socket in (first, second):
            await asyncio.wait_for(socket.wait_closed(), 5)
            assert socket.close_code in (1000, 1005)
    assert "webSocketUrl" not in create([{"webSocketUrl": False}])
    delete()
    print("Reconnect, concurrent sockets, HTTP teardown and fresh Classic session passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--wpt", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.wpt / "tools/third_party/websockets/src"))
    from websockets import connect

    with Browser(args.binary, args=["--multiprocess"]) as browser:
        asyncio.run(asyncio.wait_for(check(browser, connect), 30))
