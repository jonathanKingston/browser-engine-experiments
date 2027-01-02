"use strict";

const runtime = (globalThis.browser ?? globalThis.chrome).runtime;
const observations = [];
let replies = 0;

function accepts(tag, sender) {
  return sender.id === runtime.id && sender.url === runtime.getURL("popup.html") &&
         (tag === "first" || tag === "second");
}

function observe(tag, sender) {
  if (accepts(tag, sender)) {
    observations.push(tag);
    runtime.onMessage.removeListener(observe);
  }
  return false;
}

function respond(tag, sender, sendResponse) {
  if (accepts(tag, sender)) {
    sendResponse({
      tag,
      sequence: ++replies,
      observations: observations.slice(),
      removed: !runtime.onMessage.hasListener(observe)
    });
  }
}

runtime.onMessage.addListener(observe);
runtime.onMessage.addListener(respond);
