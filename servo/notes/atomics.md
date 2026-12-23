# Atomics, shared memory and the rest of test262

Servo turned off SpiderMonkey's `sharedMemoryAndAtomics` realm option, which hides `Atomics` as well as `SharedArrayBuffer`. JavaScript always has `Atomics`. Only the `SharedArrayBuffer` constructor depends on cross-origin isolation. The entries `sharedviews`, `waitasynctimeout` and `atomics` share one matched pair, saved with `atomics`, against `rtcdatachannels`. All builds ran on Ubuntu 24.04 x86_64 with the dummy media backend.

The three shared memory entries gain 136 of 6,971 pages and lose none. That is all 108 `Atomics` pages Chrome and Safari passed, and 28 others in encoding, compression, WebAssembly, Web Crypto, web audio, structured cloning and navigation. By assertion they gain 492. Three assertions in `html/cross-origin-opener-policy/resource-popup.https.html` were lost. That page gives a different mix on nearly every run, on both builds. The URLs are the 232 test262 pages from the dashboard, every page that mentions shared memory or isolation, the directories for workers, messaging, isolation, WebAssembly, encoding and binary data, and a sample of the rest.

## Shared memory

The realm option also lets `WebAssembly.Memory({shared: true})` create shared memory, and SpiderMonkey has no separate switch for that. Chrome and Firefox allow it on pages that are not isolated too. In Servo:

* `SharedArrayBuffer` stays undefined in windows, frames and workers. Script can still reach the constructor through `memory.buffer.constructor`.
* Shared memory cannot leave its agent. The structured clone policy still refuses it, so `postMessage()` to a worker, frame, port or broadcast channel throws `DataCloneError`, as do `structuredClone()` and `history.pushState()`. No second thread can write to it, so it does not make a precise timer.
* mozjs panics when it borrows a view on shared memory. The bindings now throw a `TypeError` first, as Web IDL requires unless the type has `[AllowShared]`. IndexedDB keys use a separate path and report `DataError`.
* `XMLHttpRequest.send()` turns a bare `SharedArrayBuffer` into the string `[object SharedArrayBuffer]`, where WPT expects a `TypeError`. A view throws.
* `TextEncoder.encodeInto()` accepts shared memory. `TextDecoder`, `TextDecoderStream` and WebGL should too, but their IDL does not say so yet and they throw.
* mozjs passes no callback for delayed tasks, and `Atomics.waitAsync()` with a timeout would have called a null pointer. Servo now installs one that uses the event loop's timers.
* `Atomics.wait()` throws in workers as well as windows. Dedicated and shared workers should be allowed to block. With no way to share memory between agents, waiting there could only time out.

If Servo gains cross-origin isolation, define the constructor and allow cloning only for isolated realms in the same agent cluster. Structured clones are written for another process at present, so that needs more than the policy flag. Blocking in workers should come with it.

## Pages still failing

These are the other pages under `third_party/test262` that Chrome and Safari passed and Servo failed when this work started. The names in the last column are from Firefox's own `js/src/tests/jstests.list` at 164.0a1, which skips the same tests.

| Pages | Cause | Where it is tracked |
|---:|---|---|
| 48 | SpiderMonkey: completion values of statements in `eval()` | [bug 1317378](https://bugzilla.mozilla.org/show_bug.cgi?id=1317378) |
| 33 | SpiderMonkey: evaluation order in compound, logical, increment and decrement assignments | [bug 1286997](https://bugzilla.mozilla.org/show_bug.cgi?id=1286997) |
| 16 | SpiderMonkey: strict assignment to a binding that `with` has lost | [bug 605515](https://bugzilla.mozilla.org/show_bug.cgi?id=605515) |
| 7 | SpiderMonkey: order of the lazy `name` and `length` properties of functions | [bug 1629803](https://bugzilla.mozilla.org/show_bug.cgi?id=1629803) |
| 1 | SpiderMonkey: `sort()` keeps holes in an array of holes | [bug 2097956](https://bugzilla.mozilla.org/show_bug.cgi?id=2097956) |
| 1 | SpiderMonkey build option: attributes of `RegExp.input` | Below |
| 6 | Version gap: limits of `Iterator.prototype.take()` and `drop()` | Fixed in Firefox main, not in mozjs 153.8 or 153.9 |
| 9 | Test harness race on unhandled rejections | Below |
| 3 | Time zone of the recorded run | Below |

A newer mozjs would fix only the six `Iterator` pages. They need a small change to the self-hosted `Iterator.js`, so a backport to the ESR branch would do as well. The replay cannot patch mozjs today. Its prebuilt library would have to be built from source, on every machine that replays the series. The other 105 need new work in SpiderMonkey.

The attributes of `RegExp.input` and the other static properties are chosen when SpiderMonkey is compiled, and only Firefox Nightly gets the ones test262 expects. There is also a runtime preference, `Prefs_experimental_legacy_regexp_`. Setting it before the engine starts gained 20 other test262 pages out of 7,134 and lost none, but not this one. It makes the accessors throw for subclasses and other realms, which release versions of Firefox do not do. It is left out here.

The nine pages are five of `import()` with a bad specifier, `Promise.allSettled` (2), `Promise.race` and `async-function/evaluation-body`. Each leaves a rejected promise unhandled on purpose. The WPT wrapper fails a test on `unhandledrejection` unless the page's `load` event has already ended it. HTML queues the rejection task first, on the same task source as the end of parsing. Servo, Firefox and Ladybird follow that order and fail. The wrapper is what needs fixing.

The three `Date.prototype.toISOString` pages pass on Linux in UTC and New York, and fail with `TZ=Europe/London`. London was an hour ahead in January 1970 but not in the year −271821, which the test does not allow for.
