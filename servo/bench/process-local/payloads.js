"use strict";

const delay = ms => new Promise(resolve => setTimeout(resolve, ms));

function check(condition, message) {
  if (!condition) throw new Error(message);
}

function rejected(send) {
  try {
    send();
  } catch (e) {
    check(e.name === "DataCloneError", "unexpected " + e.name);
    return;
  }
  throw new Error("expected DataCloneError");
}

function payload(kind) {
  if (kind === "wasm") {
    // (module (func (export "f") (result i32) i32.const 42))
    return new WebAssembly.Module(new Uint8Array([
      0, 97, 115, 109, 1, 0, 0, 0, 1, 5, 1, 96, 0, 1, 127, 3, 2, 1, 0,
      7, 5, 1, 1, 102, 0, 0, 10, 6, 1, 4, 0, 65, 42, 11,
    ]));
  }
  return new SharedArrayBuffer(4);
}

function use(kind, value) {
  if (kind === "wasm") {
    check(value instanceof WebAssembly.Module, "not a module");
    check(new WebAssembly.Instance(value).exports.f() === 42, "wrong return value");
  } else {
    check(value instanceof SharedArrayBuffer && value.byteLength === 4, "wrong buffer");
    Atomics.add(new Int32Array(value), 0, 1);
  }
}

function count(kind, original, expected) {
  if (kind === "sab") {
    check(Atomics.load(new Int32Array(original), 0) === expected, "shared write count");
  }
}

// The same script is loaded in a dedicated worker and in its owner.
if (typeof document === "undefined") {
  self.onmessageerror = () => self.postMessage({error: "worker messageerror"});
  self.onmessage = async ({data, ports}) => {
    const {kind, route} = data;
    try {
      if (route === "mixed") {
        use("wasm", data.module);
        use("sab", data.buffer);
        self.postMessage(data);
      } else if (route === "broadcast") {
        const channel = new BroadcastChannel(data.name);
        channel.onmessageerror = () => self.postMessage({error: "broadcast messageerror"});
        channel.onmessage = e => {
          channel.close();
          try {
            use(kind, e.data);
            self.postMessage({received: true});
          } catch (error) {
            self.postMessage({error: String(error)});
          }
        };
        self.postMessage({ready: true});
      } else if (route === "port") {
        const port = ports[0];
        await delay(40);
        port.onmessageerror = () => self.postMessage({error: "port messageerror"});
        port.onmessage = e => {
          try {
            use(kind, e.data);
            port.postMessage(e.data);
          } catch (error) {
            self.postMessage({error: String(error)});
          }
        };
      } else {
        await delay(40);
        use(kind, data.value);
        self.postMessage({value: data.value});
      }
    } catch (error) {
      self.postMessage({error: String(error)});
    }
  };
} else if (location.search === "?child") {
  const owner = "http://127.0.0.1:" + location.port;
  window.onmessage = () => parent.postMessage("message", owner);
  window.onmessageerror = () => parent.postMessage("messageerror", owner);
  parent.postMessage("ready", owner);
} else {
  run().catch(error => finish({error: String(error)}));
}

async function rejectAcrossClusters(kind) {
  const target = "http://localhost:" + location.port;
  const child = document.createElement("iframe");
  child.src = target + "/?child";
  child.allow = "cross-origin-isolated";
  try {
    await new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error("frame reply timeout")), 3000);
      window.onmessage = event => {
        if (event.origin !== target || event.source !== child.contentWindow) return;
        if (event.data === "ready") {
          try {
            child.contentWindow.postMessage(payload(kind), target);
          } catch (error) {
            clearTimeout(timer);
            reject(error);
          }
        } else {
          clearTimeout(timer);
          if (event.data === "messageerror") resolve();
          else reject(new Error("unexpected frame reply " + event.data));
        }
      };
      document.body.append(child);
    });
  } finally {
    window.onmessage = null;
    child.remove();
  }
}

function finish(report) {
  return fetch("/done", {method: "POST", body: JSON.stringify(report)});
}

function receive(target) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error("delivery timeout")), 2000);
    const done = callback => value => {
      clearTimeout(timer);
      callback(value);
    };
    target.onmessageerror = done(() => reject(new Error("receiver messageerror")));
    target.onmessage = done(({data}) => data?.error ? reject(new Error(data.error)) : resolve(data));
  });
}

async function run() {
  const isolated = new URLSearchParams(location.search).get("isolated") === "1";
  const tests = [];
  async function test(name, fn) {
    const row = {name};
    try {
      await fn();
    } catch (e) {
      row.error = String(e);
    }
    tests.push(row);
  }
  const sab = typeof SharedArrayBuffer === "function";
  await test("admission", () => {
    check(crossOriginIsolated === isolated, "wrong crossOriginIsolated");
    check(sab === isolated, "wrong SharedArrayBuffer exposure");
  });
  if (isolated && sab) {
    await test("empty-shared-buffer", () => {
      check(structuredClone(new SharedArrayBuffer(0)).byteLength === 0, "empty buffer");
    });
    await test("mixed-worker", async () => {
      const worker = new Worker("/payloads.js");
      try {
        const buffer = payload("sab");
        const reply = receive(worker);
        worker.postMessage({route: "mixed", module: payload("wasm"), buffer});
        const data = await reply;
        use("wasm", data.module);
        use("sab", data.buffer);
        count("sab", buffer, 2);
      } finally {
        worker.terminate();
      }
    });
  }

  for (const kind of isolated && sab ? ["wasm", "sab"] : ["wasm"]) {
    await test(kind + "/cross-site-messageerror", () => rejectAcrossClusters(kind));
    await test(kind + "/storage", () => rejected(() => history.replaceState(payload(kind), "")));
    await test(kind + "/worker", async () => {
      const active = new Worker("/payloads.js");
      try {
        const value = payload(kind);
        const reply = receive(active);
        active.postMessage({kind, value});
        use(kind, (await reply).value);
        count(kind, value, 2);
      } finally {
        active.terminate();
      }
    });
    await test(kind + "/delayed-worker-port", async () => {
      const active = new Worker("/payloads.js");
      const {port1, port2} = new MessageChannel();
      try {
        const value = payload(kind);
        active.postMessage({kind, route: "port"}, [port2]);
        const reply = Promise.race([receive(port1), receive(active)]);
        port1.postMessage(value);
        use(kind, await reply);
        count(kind, value, 2);
      } finally {
        port1.close();
        active.terminate();
      }
    });
    await test(kind + "/clone-failure-and-repeat", async () => {
      const {port1, port2} = new MessageChannel();
      try {
        const value = payload(kind);
        rejected(() => port1.postMessage([value, () => {}]));
        for (let i = 0; i < 3; ++i) {
          const reply = receive(port2);
          port1.postMessage(value);
          use(kind, await reply);
        }
        count(kind, value, 3);
      } finally {
        port1.close();
        port2.close();
      }
    });
    await test(kind + "/discard-unstarted-port", async () => {
      const {port1, port2} = new MessageChannel();
      const value = payload(kind);
      let delivered = false;
      port2.addEventListener("message", () => { delivered = true; });
      port1.postMessage(value);
      port2.close();
      port1.close();
      await delay(40);
      check(!delivered, "closed port delivered");
      use(kind, value);
      count(kind, value, 1);
    });
    await test(kind + "/worker-teardown", async () => {
      const worker = new Worker("/payloads.js");
      const value = payload(kind);
      let delivered = false;
      worker.onmessage = () => { delivered = true; };
      worker.postMessage({kind, value});
      worker.terminate();
      await delay(80);
      check(!delivered, "terminated worker replied");
      use(kind, value);
      count(kind, value, 1);
    });
    await test(kind + "/broadcast-live-and-closed", async () => {
      const name = "process-local-" + kind;
      const sender = new BroadcastChannel(name);
      const live = new BroadcastChannel(name);
      const dropped = new BroadcastChannel(name);
      const worker = new Worker("/payloads.js");
      try {
        const ready = receive(worker);
        worker.postMessage({route: "broadcast", kind, name});
        check((await ready).ready, "wrong worker reply");
        const value = payload(kind);
        let late = false;
        dropped.onmessage = () => { late = true; };
        const replies = Promise.all([receive(live), receive(worker)]);
        sender.postMessage(value);
        dropped.close();
        const [local, remote] = await replies;
        check(remote.received, "worker did not consume broadcast");
        use(kind, local);
        count(kind, value, 2);
        check(!late, "closed channel received broadcast");
      } finally {
        worker.terminate();
        sender.close();
        live.close();
        dropped.close();
      }
    });
    await test(kind + "/broadcast-no-other-recipients", async () => {
      const sender = new BroadcastChannel("alone-" + kind);
      const value = payload(kind);
      let delivered = false;
      sender.onmessage = () => { delivered = true; };
      sender.postMessage(value);
      await delay(40);
      sender.close();
      check(!delivered, "sender got its own message");
      use(kind, value);
      count(kind, value, 1);
    });
  }
  await finish({isolated: crossOriginIsolated, sab, tests});
}
