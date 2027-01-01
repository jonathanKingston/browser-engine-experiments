"use strict";

async function check() {
  const runtime = (globalThis.browser ?? globalThis.chrome).runtime;
  const first = await runtime.sendMessage("first");
  const second = await runtime.sendMessage("second");

  // The first responder can run before the observer. Only the second
  // dispatch must see the effects of removing the observer.
  if (first.tag !== "first" || first.sequence !== 1 ||
      second.tag !== "second" || second.sequence !== 2) {
    throw Error("expected first/1 and second/2 from one worker");
  }
  if (!second.removed || second.observations.length !== 1 ||
      second.observations[0] !== "first") {
    throw Error("observer must see only the first message");
  }
  return "PASS first/1 second/2 observed first";
}

const output = document.querySelector("output");
let timer;
const deadline = new Promise((_, reject) => {
  timer = setTimeout(() => reject(Error("reply timeout")), 5000);
});
Promise.race([check(), deadline])
  .then(result => { output.textContent = result; },
        error => { output.textContent = "FAIL " + error.message; })
  .finally(() => clearTimeout(timer));
