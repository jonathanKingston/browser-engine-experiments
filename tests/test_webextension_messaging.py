"""Check the permission-free warm-message fixture without installing it."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest


PACKAGE = Path(__file__).resolve().parents[1] / "servo/bench/webextensions/messaging"


class MessagingFixture(unittest.TestCase):
    def test_manifest(self):
        self.assertEqual(json.loads((PACKAGE / "manifest.json").read_bytes()), {
            "manifest_version": 3,
            "name": "Warm message fixture",
            "version": "1.0",
            "background": {"service_worker": "worker.js"},
            "action": {"default_popup": "popup.html"},
        })
        html = (PACKAGE / "popup.html").read_text()
        self.assertIn('<script defer src="popup.js"></script>', html)
        self.assertIn("<output>", html)

    @unittest.skipUnless(shutil.which("node"), "requires Node.js 18 or newer")
    def test_replies_and_listener_removal(self):
        scripts = [(PACKAGE / name).read_text() for name in ("worker.js", "popup.js")]
        subprocess.run(["node", "-e", CHECK], input=json.dumps(scripts),
                       text=True, timeout=15, check=True)


CHECK = r"""
// Exercise the two fixture scripts offline. This models the synchronous
// listener contract only. It cannot establish browser API support.
const assert = require("node:assert/strict");
const vm = require("node:vm");
const [worker, popup] = JSON.parse(require("node:fs").readFileSync(0, "utf8"));

async function exercise(namespace, reverse, fault) {
  const listeners = new Set();
  const sender = {id: "test", url: "fixture://test/popup.html"};
  const runtime = {
    id: sender.id,
    getURL: path => "fixture://test/" + path,
    onMessage: {
      addListener: fn => listeners.add(fn),
      hasListener: fn => listeners.has(fn),
      removeListener(fn) {
        if (fault !== "retained") listeners.delete(fn);
      }
    }
  };
  const start = () => vm.runInNewContext(worker, {[namespace]: {runtime}});
  start();
  assert.equal(listeners.size, 2);

  const calls = [];
  let busy = false;
  async function sendMessage(tag) {
    assert.equal(busy, false, "wait for the reply before sending again");
    busy = true;
    await Promise.resolve();
    if (fault === "restart" && tag === "second") {
      listeners.clear();
      start();
    }
    const handlers = [...listeners];
    const responses = [];
    for (const fn of reverse ? handlers.reverse() : handlers) {
      const before = responses.length;
      const result = fn(tag, sender, value => responses.push(structuredClone(value)));
      if (before === responses.length) assert.equal(result, false);
    }
    calls.push([tag, handlers.length, responses.length]);
    assert.equal(responses.length, 1);
    busy = false;
    if (fault === "unpaired") responses[0].tag = "first";
    return responses[0];
  }

  const output = {};
  const document = {querySelector: selector => selector === "output" ? output : null};
  await vm.runInNewContext(popup, {
    [namespace]: {runtime: {sendMessage}}, document, setTimeout, clearTimeout
  });
  if (!fault) {
    assert.deepEqual(calls, [["first", 2, 1], ["second", 1, 1]]);
    assert.equal(listeners.size, 1);
  }
  return output.textContent;
}

(async () => {
  for (const namespace of ["browser", "chrome"]) {
    for (const reverse of [false, true]) {
      const run = fault => exercise(namespace, reverse, fault);
      assert.equal(await run(), "PASS first/1 second/2 observed first");
      assert.match(await run("retained"), /^FAIL observer/);
      assert.match(await run("restart"), /^FAIL expected first/);
      assert.match(await run("unpaired"), /^FAIL expected first/);
    }
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
