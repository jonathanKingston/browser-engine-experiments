"use strict";

// An ordinary service worker. No runtime namespace or page API is installed.
const boot = crypto.randomUUID();
let sequence = 0;

self.addEventListener("message", event => {
  if (event.origin !== self.location.origin || event.ports.length !== 1 ||
      event.data?.type !== "echo" || typeof event.data.nonce !== "string") {
    return;
  }
  event.waitUntil(Promise.resolve().then(() => {
    event.ports[0].postMessage({
      nonce: event.data.nonce,
      boot,
      sequence: ++sequence,
      serviceWorker: self instanceof ServiceWorkerGlobalScope,
      extendable: event instanceof ExtendableMessageEvent,
      scope: self.registration.scope,
      runtime: typeof self.browser?.runtime
    });
  }));
});
