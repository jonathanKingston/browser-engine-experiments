"""Check the pending WebDriver fixture without a browser or a socket."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import unittest
from unittest.mock import AsyncMock

SCRIPT = Path(__file__).resolve().parents[1] / "servo/bench/webdriver-bidi-contexts.py"
fixture = runpy.run_path(str(SCRIPT))
Client = fixture["Client"]
LOADED, PARSED = fixture["LOADED"], fixture["PARSED"]


class FixtureTests(unittest.IsolatedAsyncioTestCase):
    def test_optimized_python_stops_before_launch(self):
        for flags, optimize in [(["-O"], ""), (["-OO"], ""), ([], "1")]:
            with self.subTest(flags=flags, optimize=optimize):
                result = subprocess.run(
                    [sys.executable, *flags, SCRIPT, "--help"],
                    env={**os.environ, "PYTHONOPTIMIZE": optimize},
                    capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Enable assertions", result.stderr)
                self.assertNotIn("usage:", result.stdout)

    def client(self, *responses):
        socket = AsyncMock()
        socket.recv.side_effect = [json.dumps(reply) for reply in responses]
        return Client(socket)

    async def test_pending_navigation_does_not_consume_status(self):
        client = self.client(
            {"type": "event", "method": PARSED, "params": {"context": "tab"}},
            {"type": "success", "id": 2, "result": {"ready": False}},
            {"type": "success", "id": 1, "result": {"navigation": "n"}})
        first = await client.send("browsingContext.navigate", context="tab")
        await client.status()
        self.assertEqual(client.waiting, {first})
        self.assertEqual(await client.until(PARSED, "tab"), {"context": "tab"})
        self.assertEqual(await client.result(first), {"navigation": "n"})
        self.assertFalse(client.waiting or client.replies)

    async def test_reply_queued_before_other_command_finishes(self):
        client = self.client(
            {"type": "success", "id": 1, "result": {"context": "tab"}},
            {"type": "success", "id": 2, "result": {"ready": False}})
        first = await client.send("browsingContext.create", type="tab")
        await client.status()
        self.assertIn(first, client.replies)
        self.assertEqual(await client.result(first), {"context": "tab"})

    async def test_reject_unexpected_or_reused_reply_ids(self):
        reply = {"type": "success", "id": 1, "result": {"ready": False}}
        for ident in (None, True, 1, 1.0, 3):
            with self.subTest(ident=ident):
                client = self.client(reply, dict(reply, id=ident))
                await client.status()
                with self.assertRaises(AssertionError):
                    await client.status()

    async def test_subscription_rejects_error_or_malformed_id(self):
        for reply in ({"type": "error", "error": "invalid argument"},
                      {"type": "success", "result": {"subscription": "tab"}}):
            with self.subTest(reply=reply):
                client = self.client(dict(reply, id=1))
                with self.assertRaises((ValueError, AssertionError)):
                    await client.subscribe(LOADED)

    async def test_negative_control_requires_matching_error(self):
        client = self.client({"type": "error", "id": 1, "error": "unknown command"})
        with self.assertRaises(AssertionError):
            await client.call("session.subscribe", "invalid argument")

    def test_sequence_checks_order_count_and_payload(self):
        client = self.client()
        result = {"navigation": "n", "url": "about:blank"}
        params = dict(result, context="tab", timestamp=1)
        parsed, loaded = (PARSED, params), (LOADED, params)
        client.events = [parsed, (LOADED, dict(params, context="other")), loaded]
        client.assert_sequence("tab", [PARSED, LOADED], result)
        for events in ([parsed], [parsed, loaded, loaded], [loaded, parsed],
                       [parsed, (LOADED, dict(params, navigation="previous"))],
                       [parsed, (LOADED, dict(params, url="about:blank#other"))],
                       [parsed, (LOADED, dict(params, timestamp=True))]):
            with self.subTest(events=events), self.assertRaises(AssertionError):
                client.events = events
                client.assert_sequence("tab", [PARSED, LOADED], result)
