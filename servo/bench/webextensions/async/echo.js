const boot = crypto.randomUUID();
let installed;
let installs = 0;
let messages = 0;

browser.runtime.onInstalled.addListener(async details => {
  if (details.reason !== "install" || ++installs !== 1) throw Error("install");
  installed = crypto.randomUUID();
  if (useCache) {
    const cache = await caches.open("synthetic-install");
    await cache.put(self.location.href, new Response(installed));
  }
});

browser.runtime.onMessage.addListener(async (message, sender) => {
  if (sender.id !== browser.runtime.id || ++messages !== 1) throw Error("sender");
  await new Promise(resolve => setTimeout(resolve, 10));
  let value = installed;
  if (useCache) {
    const cache = await caches.open("synthetic-install");
    value = await (await cache.match(self.location.href)).text();
  }
  return {nonce: message.nonce, boot, value: value ?? "missing", installs};
});

// Ordinary client messages can only observe execution identity and counts.
self.addEventListener("message", event => {
  if (event.origin === self.location.origin && event.ports.length === 1 &&
      event.data?.type === "echo") {
    event.ports[0].postMessage({boot, installs, messages});
  }
});
