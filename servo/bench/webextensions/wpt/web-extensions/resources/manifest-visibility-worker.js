"use strict";

postMessage([
  typeof globalThis.browser?.runtime?.getManifest,
  typeof globalThis.chrome?.runtime?.getManifest
]);
