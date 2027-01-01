"""Check window realms, by-value evaluation and console events on a disposable session."""
import argparse
import asyncio
from pathlib import Path
import runpy
import sys
from urllib.parse import urlsplit

if not __debug__:
    raise SystemExit("Enable assertions by removing -O or -OO and unsetting PYTHONOPTIMIZE.")

shared = runpy.run_path(str(Path(__file__).with_name("webdriver-bidi-contexts.py")))
Client, Browser = shared["Client"], shared["Browser"]
passed, fixture = shared["passed"], shared["fixture"]
CREATED = "script.realmCreated"
DESTROYED = "script.realmDestroyed"
LOG = "log.entryAdded"
EVALUATE = "script.evaluate"
FUNCTION = "script.callFunction"
REALMS = "script.getRealms"


async def until(client, method, **fields):
    while True:
        for event, params in client.events:
            if event == method and all(params.get(k) == v for k, v in fields.items()):
                return params
        await client.receive()


async def window_realm(client, context):
    result = await client.call(REALMS, context=context, type="window")
    info, = result["realms"]
    assert info["type"] == "window" and info["context"] == context
    assert isinstance(info["realm"], str) and info["realm"]
    return info


def success(reply, realm, value):
    assert reply["type"] == "success" and reply["realm"] == realm
    assert reply["result"] == value, reply["result"]


def number(n):
    return {"type": "number", "value": n}


def string(text):
    return {"type": "string", "value": text}


async def check(browser, connect, site, control):
    origin, requests, _, _ = site
    browser.call("DELETE", "")
    browser.session = None
    session = browser.call("POST", "/session", {"capabilities": {"alwaysMatch": {"webSocketUrl": True}}})
    browser.session = session["sessionId"]
    url = session["capabilities"]["webSocketUrl"]
    assert url == f"ws://127.0.0.1:{urlsplit(url).port}/session/{browser.session}"
    top = browser.call("GET", "/window")
    target = {"context": top}
    async with connect(url) as first, connect(url) as second:
        client, witness = Client(first), Client(second)
        call = client.call
        await client.status()
        await witness.status()
        assert (await client.tree())[0]["context"] == top
        passed("shared_session")

        if control:
            await call(REALMS, "unknown command", context=top)
            await call(EVALUATE, "unknown command", expression="42", target=target, awaitPromise=False)
            await call(FUNCTION, "unknown command", functionDeclaration="() => 1", target=target, awaitPromise=False)
            for name in ("script", LOG):
                await call("session.subscribe", "invalid argument", events=[name])
            assert not requests and not client.events
            passed("context_only_build_rejects_script_and_log")
        else:
            before = await window_realm(client, top)
            scope = await client.subscribe("script", CREATED, contexts=[top])
            assert client.events == [(CREATED, before)]
            client.events.clear()
            await call("browsingContext.navigate", context=top, url=origin + "/first", wait="complete")
            current = await window_realm(client, top)
            realm = current["realm"]
            assert realm != before["realm"] and current["origin"] == origin
            await until(client, CREATED, realm=realm)
            assert [name for name, _ in client.events] == [DESTROYED, CREATED]
            assert client.events[0][1]["realm"] == before["realm"]
            await call(EVALUATE, "no such frame", target={"realm": before["realm"]}, expression="1", awaitPromise=False)
            passed("realm_snapshot_and_replacement")

            by_realm = {"realm": realm}
            await call(EVALUATE, "invalid argument", expression="1", target=target, awaitPromise="no")
            await call(EVALUATE, "invalid argument", target=target, expression="1", awaitPromise=False,
                       serializationOptions={"maxObjectDepth": -1})
            await call(EVALUATE, "unsupported operation", expression="1", target=target, awaitPromise=False,
                       resultOwnership="root")
            await call(EVALUATE, "unsupported operation", expression="1", target={**target, "sandbox": "example"},
                       awaitPromise=False)
            assert browser.call("GET", "/title") == "First"
            passed("invalid_commands_and_unsupported_targets")

            reply = await call(EVALUATE, target=by_realm, expression="document.title", awaitPromise=False)
            success(reply, realm, string("First"))
            reply = await call(EVALUATE, target=target, expression="[-0, true, null, 'ok']", awaitPromise=False)
            success(reply, realm, {"type": "array", "value": [
                number("-0"), {"type": "boolean", "value": True}, {"type": "null"}, string("ok")]})
            reply = await call(FUNCTION, target=by_realm,
                               functionDeclaration="function(s, n) { return this.prefix + s + n }",
                               this={"type": "object", "value": [["prefix", string("value ")]]},
                               arguments=[string("one's\n"), number(2)], awaitPromise=False)
            success(reply, realm, string("value one's\n2"))
            assert browser.call("GET", "/title") == "First"
            passed("by_value_data_and_classic_interop")

            repeat = await client.subscribe(LOG)
            extra = await client.subscribe("log", contexts=[top])
            reply = await call(EVALUATE, target=target, expression="console.info('queued', 7); 9", awaitPromise=False)
            success(reply, realm, number(9))
            message = await until(client, LOG)
            assert message["source"]["context"] == top and message["source"]["realm"] == realm
            assert message["args"] == [string("queued"), number(7)]
            assert message["method"] == "info" and message["level"] == "info"
            assert message["type"] == "console" and message["timestamp"] > 0
            await witness.status()
            assert not witness.events
            listener = await witness.subscribe(LOG, contexts=[top])
            assert witness.events == [(LOG, message)]
            await client.status()
            assert [event for event, _ in client.events].count(LOG) == 1
            await call("session.unsubscribe", subscriptions=[repeat])
            passed("typed_console_with_independent_replay")

            pending = await client.send(EVALUATE, target=by_realm, awaitPromise=True,
                expression="new Promise(resolve => { window.finish = resolve; console.info('ready') })")
            await until(client, LOG, text="ready")
            await client.status()
            assert pending in client.waiting
            await call(EVALUATE, target=target, expression="window.finish(42); true", awaitPromise=False)
            success(await client.result(pending), realm, number(42))
            result = await call(FUNCTION, target=target, awaitPromise=True,
                                functionDeclaration="async (n) => n + 1", arguments=[number(40)])
            success(result, realm, number(41))
            rejected = await call(EVALUATE, target=target, expression="Promise.reject(8)", awaitPromise=True)
            assert rejected["type"] == "exception" and rejected["realm"] == realm
            assert rejected["exceptionDetails"]["exception"] == number(8)
            passed("settled_and_pending_promises")

            client.events.clear()
            await call("browsingContext.navigate", context=top, url="#fragment", wait="complete")
            assert (await window_realm(client, top))["realm"] == realm
            assert not client.events and requests.count("/first") == 1
            await call("browsingContext.navigate", context=top, url=origin + "/framed", wait="complete")
            root, = await client.tree(root=top)
            child, = root["children"]
            child_id = child["context"]
            info = await window_realm(client, child_id)
            child_realm = info["realm"]
            assert child_realm not in (realm, (await window_realm(client, top))["realm"])
            await until(client, CREATED, realm=child_realm)
            reply = await call(EVALUATE, target={"realm": child_realm}, awaitPromise=False,
                               expression="console.log('child'); document.title")
            success(reply, child_realm, string("Child"))
            frame_log = await until(client, LOG, text="child")
            assert frame_log["source"]["context"] == child_id and frame_log["source"]["realm"] == child_realm
            assert await until(witness, LOG, text="child") == frame_log
            passed("fragment_and_frame_realm_identity")

            await call("session.unsubscribe", subscriptions=[scope, extra])
            await witness.call("session.unsubscribe", subscriptions=[listener])
        await client.status()
        assert browser.alive and browser.call("GET", "/window") == top
        assert all(not c.waiting and not c.replies for c in (client, witness))
        passed("session_remains_available")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--wpt", type=Path, required=True)
    parser.add_argument("--log", type=Path)
    parser.add_argument("--control", action="store_true")
    options = parser.parse_args()
    sys.path.insert(0, str(options.wpt / "tools/third_party/websockets/src"))
    from websockets import connect
    with Browser(options.binary, args=["--multiprocess"], log=options.log) as browser, fixture() as site:
        asyncio.run(asyncio.wait_for(check(browser, connect, site, options.control), 90))
