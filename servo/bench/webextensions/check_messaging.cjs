// Offline model for the fixed popup and worker. No browser or installer.
"use strict";

const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const vm = require("node:vm");
const {isMainThread, parentPort, Worker, workerData} = require("node:worker_threads");

const fixture = join(__dirname, "messaging");

function background({namespace, reverse, fault}) {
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

  parentPort.on("message", tag => {
    if (tag === "stop") return parentPort.close();
    if (tag === "start") {
      const worker = readFileSync(join(fixture, "worker.js"), "utf8");
      vm.runInNewContext(worker, {[namespace]: {runtime}});
      assert.equal(listeners.size, 2);
      return parentPort.postMessage({type: "ready"});
    }

    const handlers = [...listeners];
    const responses = [];
    for (const fn of reverse ? handlers.reverse() : handlers) {
      const before = responses.length;
      const result = fn(tag, sender, value => responses.push(structuredClone(value)));
      if (before === responses.length) assert.equal(result, false);
    }
    assert.equal(responses.length, 1);
    if (!fault && tag === "second") assert.equal(listeners.size, 1);
    parentPort.postMessage({type: "handled", tag, count: handlers.length});
    if (fault === "unpaired") responses[0].tag = "first";
    parentPort.postMessage({type: "reply", tag, value: responses[0]});
  });
}

// One port and at most one unsettled request per execution. The first
// send can precede top-level registration. Stop closes admission first.
function launch(options, trace) {
  const thread = new Worker(__filename, {workerData: options, env: {}});
  const exited = new Promise(resolve => thread.once("exit", resolve));
  let state = "starting";
  let pending;

  function stop() {
    if (state !== "closed") {
      state = "closed";
      pending?.reject(Error("stopped"));
      pending = undefined;
      thread.postMessage("stop");
    }
    return exited;
  }

  function send(tag) {
    if (state === "closed") return Promise.reject(Error("closed"));
    if (pending) return Promise.reject(Error("busy"));
    assert.ok(tag === "first" || tag === "second");
    return new Promise((resolve, reject) => {
      pending = {tag, resolve, reject};
      if (state === "ready") thread.postMessage(tag);
    });
  }

  thread.once("online", () => {
    if (state === "starting") thread.postMessage("start");
  });
  thread.on("message", message => {
    if (state === "closed") {
      trace.push("late " + message.type);
      return;
    }
    if (message.type === "ready") {
      assert.equal(state, "starting");
      state = "ready";
      trace.push("ready");
      if (pending) thread.postMessage(pending.tag);
      return;
    }
    assert.ok(pending, "receipt without a request");
    assert.equal(message.tag, pending.tag);
    if (message.type === "handled") {
      trace.push([message.tag, message.count]);
      // This receipt precedes the reply on the same FIFO channel.
      if (options.fault === "stop-before-reply") stop();
      return;
    }
    assert.equal(message.type, "reply");
    pending.resolve(message.value);
    pending = undefined;
  });
  return {send, stop};
}

async function exercise(namespace, reverse, fault) {
  const options = {namespace, reverse, fault};
  const trace = [];
  let execution = launch(options, trace);
  async function sendMessage(tag) {
    if (fault === "restart" && tag === "second") {
      assert.equal(await execution.stop(), 0);
      execution = launch(options, trace);
    }
    return execution.send(tag);
  }

  const output = {};
  const document = {querySelector: selector => selector === "output" ? output : null};
  try {
    const popup = readFileSync(join(fixture, "popup.js"), "utf8");
    await vm.runInNewContext(popup, {
      [namespace]: {runtime: {sendMessage}}, document, setTimeout, clearTimeout
    });
  } finally {
    assert.equal(await execution.stop(), 0);
  }
  if (!fault) assert.deepEqual(trace, ["ready", ["first", 2], ["second", 1]]);
  if (fault === "restart") {
    assert.deepEqual(trace, ["ready", ["first", 2], "ready", ["second", 2]]);
  }
  if (fault === "stop-before-reply") {
    assert.deepEqual(trace, ["ready", ["first", 2], "late reply"]);
  }
  return output.textContent;
}

async function check() {
  const trace = [];
  const queued = launch({namespace: "chrome"}, trace);
  const pending = queued.send("first");
  const busy = queued.send("second");
  const exit = queued.stop();
  await assert.rejects(busy, /^Error: busy$/);
  await assert.rejects(pending, /^Error: stopped$/);
  await assert.rejects(queued.send("first"), /^Error: closed$/);
  assert.equal(queued.stop(), exit);
  assert.equal(await exit, 0);
  assert.deepEqual(trace, []);

  for (const namespace of ["browser", "chrome"]) {
    for (const reverse of [false, true]) {
      const run = fault => exercise(namespace, reverse, fault);
      assert.equal(await run(), "PASS first/1 second/2 observed first");
      assert.match(await run("retained"), /^FAIL observer/);
      assert.match(await run("restart"), /^FAIL expected first/);
      assert.match(await run("unpaired"), /^FAIL expected first/);
      assert.equal(await run("stop-before-reply"), "FAIL stopped");
    }
  }
}

if (isMainThread) {
  // An unresolved Promise alone does not keep Node running.
  process.exitCode = 1;
  check().then(() => { process.exitCode = 0; }, error => console.error(error));
} else {
  background(workerData);
}
