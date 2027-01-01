"""Offline checks for the window realm and console fixture."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import unittest
from unittest.mock import AsyncMock

SCRIPT = Path(__file__).resolve().parents[1] / "servo/bench/webdriver-bidi-realms.py"
controller = runpy.run_path(str(SCRIPT))
Client = controller["Client"]
success = controller["success"]


class RealmFixtureTests(unittest.IsolatedAsyncioTestCase):
    def test_assertions_required(self):
        for flags, optimize in [(["-O"], ""), (["-OO"], ""), ([], "1")]:
            with self.subTest(flags=flags, optimize=optimize):
                result = subprocess.run(
                    [sys.executable, *flags, SCRIPT, "--help"],
                    env={**os.environ, "PYTHONOPTIMIZE": optimize}, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Enable assertions", result.stderr)

    def test_wrong_realm_or_wrong_type_is_rejected(self):
        value = {"type": "number", "value": 2}
        reply = {"type": "success", "realm": "new", "result": value}
        success(reply, "new", value)
        for change in ({"realm": "old"}, {"type": "exception"},
                       {"result": {"type": "string", "value": "2"}}):
            with self.subTest(change=change), self.assertRaises(AssertionError):
                success({**reply, **change}, "new", value)

    async def test_events_are_not_matched_by_method_alone(self):
        socket = AsyncMock()
        method = controller["CREATED"]
        socket.recv.side_effect = [
            json.dumps({"type": "event", "method": method, "params": {"realm": name}})
            for name in ("old", "new")]
        client = Client(socket)
        new = await controller["until"](client, method, realm="new")
        self.assertEqual(new, {"realm": "new"})
        self.assertEqual([p["realm"] for _, p in client.events], ["old", "new"])

    async def test_window_must_belong_to_requested_context(self):
        socket = AsyncMock()
        socket.recv.return_value = json.dumps({
            "type": "success", "id": 1,
            "result": {"realms": [{"realm": "old", "context": "tab", "type": "window"}]}})
        with self.assertRaises(AssertionError):
            await controller["window_realm"](Client(socket), "frame")
