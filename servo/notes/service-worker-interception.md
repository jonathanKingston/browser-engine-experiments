# What service workers intercept

These are stages 1235 to 1247. They were measured on `brokenbody`, stage 1125. They cover which clients a service worker controls, and what the responses it hands on may be used for. [Results](../results/focused/authcache.json.gz) compare `brokenbody` with `authcache` as one batch. `opaqueorigins`, which landed first, made `redirectedorigin` redundant, so the batch no longer has it.

## Where the patches differ from the specifications

`compatworkers` adds a preference that turns off each of the first three. [All such preferences](specification-differences.md) are in one list.

The Fetch, HTML and Service Worker specifications could not be reached while writing these. Steps are quoted from comments already in Servo or written from memory, so check them before sending anything upstream.

* `workercsperror` rejects `register()` with a `SecurityError`. The specification treats a script blocked by Content Security Policy as a network error, which gives a `TypeError`.
* `sandboxedblob` lets a `blob:` URL with an opaque origin past the mixed content check. The specification only allows URLs that are potentially trustworthy, and an opaque origin is not.
* `authentry` skips credentials that the server answers with a 401. Entries are kept per origin, because Servo does not store a realm.
* `opaqueorigins` compares a message’s origin with the final URL of the document, as `redirectedorigin` did in this batch. The script process reports that URL. The old check used the URL from before redirects, which script could not choose, so it was stricter against a compromised script process.

## What the embedder policy covers

`embedderpolicy` and `credentialless` apply the policy to subresources and to cached responses. They do not:

* check the policy of a frame or a dedicated worker against that of its parent
* check `Cross-Origin-Resource-Policy` on navigations, which [`navigationcorp`](pending-assertion-losses.md) adds
* read `Cross-Origin-Embedder-Policy-Report-Only`, or send any report

Servo does not have `crossOriginIsolated`, so an incomplete policy does not unlock anything.

`require-corp.https.html` loses “navigation CORP is checked for each redirect”. That frame always loaded. It reports over a `BroadcastChannel`, which the constellation refused to a document reached by a redirect until `opaqueorigins`. With `postMessage` instead, the assertion fails on both builds.

## Which patch gains which pages

Each gained page ran on the build after every patch. The builds were made before `workerfetchbody` was added below them, when the batch still had `redirectedorigin`.

| Entry | Pages gained |
| --- | ---: |
| `workerclients` | 3 |
| `cachenames` | 4 |
| `embedderpolicy` | 9 |
| `cachecorp` | 1 |
| `authentry` | 7 |
| `redirectedorigin`, now part of `opaqueorigins` | 1 |
| `credentialless` | 13 |
| `workercspreport` | 2 |
| `cspevaldirective` | 6 |

The batch now gains nine more pages, which timed out until [stages 1104–1114](service-worker-clients.md) added `clients.claim()` and `clients.matchAll()`. They are not in the table. Three of them, `secure-context`, `sandboxed-iframe-fetch-event` and `worker-in-sandboxed-iframe-by-csp-fetch-event`, test `insecureancestor`, `sandboxedblob` and `sandboxedparent`. `workercsperror` gains no page either. The pages that `workercspreport` gains ask for its `SecurityError`, but they finish at the violation event, before that check. They also pass with a `TypeError`.

## Results of the comparison

The comparison covers 3,593 pages. Pages that changed ran twice more on both builds. 54 pages gained in all three runs and none lost.

The saved pair also lists `credentials.tentative.any.html` as gained and `stale-css.html` as lost. `credentials.tentative.any.html` failed one of its three runs after the patches. `stale-css.html` passes one run in three on both builds.

Without `authcache`, the last entry, the other 12 gain the same 54 pages but lose eight. `registration-updateviacache.https.html` failed in four of five runs. Seven more failed at least once: `304-update.any.sharedworker`, `heuristic.any`, `heuristic.any.sharedworker`, `request-cache-default.any.sharedworker`, `request-cache-force-cache.any`, `request-cache-force-cache.any.sharedworker` and `update-no-cache-request-headers.https`. All eight pass in every run with it.

They have one cause. `authentry` remembers a login and sends it with every later request to that origin, and `HttpCache` never stored a response to a request with an `Authorization` header. The pages pass on their own. They fail after a page that logs in to the same origin, such as `authentication-redirection-stored-credentials.window.html` or `fetch-cors-xhr.https.html`. The same order passes without the batch.

`getregistration.https.html` also failed once without `authcache`. It passes after a login, and it failed without the batch in an earlier comparison, so it is unstable.

`blob-url-in-main-window-self-navigate-inherits.sub.html` crashed after the patches and timed out before them. It crashes on both builds in the reruns.

The four `webtransport` pages ran without WPT's HTTP/3 server on both builds.

## Caching responses to requests with credentials

`authcache` fixes those losses. The old rule is for shared caches, and a browser cache is private. The cache now stores these responses, with some limits:

* A response is only reused for a request with the same `Authorization` header. One without the header is only reused for a request without it. RFC 9111 allows more reuse, but servers often leave the header out of `Vary`.
* The same check applies to ranges and to the response that a 304 refreshes.
* A URL keeps at most one complete response with credentials for each set of `Vary` fields. A new login replaces the response for the old one.
* These responses are not written to the disk cache. It saves the request headers, and `Basic` credentials are a readable password.

## Clients

A worker that a service worker controls tells the manager so, and tells it again when it ends. Shared workers did not, because the manager never heard when one ended. The pending entry `sharedworkeruse` lets them, now that [the constellation lists workers](service-worker-clients.md#workers-as-clients).

## Images and other subresources

`cssimagecredentials` to `svgtarget` pass 39 more pages and lose none. Six are service worker pages, 32 are CSS shapes pages and one is a mask page. They fail three runs out of three on `opfssync` and pass three out of three with the entries. The comparison covers all of `/service-workers/`, Content Security Policy, fetch, forms, scripts, workers, messaging, SVG, and the CSS image and float pages.

The first comparison was one full run of 9,021 pages on each build. It also showed two more gains, `background-size-042.html` and `abort-after-receive.any.worker.html`, and five losses: `document-write-iframe.html`, `background-size-041.html`, `static-router-multiple-caches.https.html`, `send-redirect.htm` and `abort-during-headers-received.window.html`, which crashed. In six repeats of each, `send-redirect.htm` fails on both builds some of the time and the others always pass on both, so none of them comes from these entries. The crash left no message and its cause is not known. `performance-timeline.https.html` varies on both builds too.

The entries were first measured on `weblocksnames`, with the same 39 gains. They have since been rebased onto `svgcsstransform` without changing what they do. On a build there, the 39 gained pages pass three runs out of three. [The comparison of all service worker entries](service-worker-combined.md) has since replaced the saved pair, and repeated most of these pages.

| Entry | Service worker page |
|---|---|
| `cssimagecredentials`, `shapeoutsideimage`, `portmicrotasks` | `fetch-request-css-images.https.html` |
| `cspredirectcount`, `cspworkerpath` | `fetch-csp.https.html` |
| `mutedfunctions` | `opaque-script.https.html` |
| `multipartimage` | `multipart-image.https.html` |
| `formdatafiletype` | `fetch-request-xhr.https.html` |
| `svgtarget` | `svg-target-reftest.https.html` |

Limits:

- `mutedfunctions` goes by the URL of the script. If a page loads one URL both with and without CORS, errors in its functions stay hidden for both. A function called through another window, and reported there, still shows its error.
- An error in a string that a cross-origin script passes to a timer is visible, as the specification and WPT expect. That includes one thrown by a function of that script that the string calls.
- `multipartimage` shows only the first image and does not animate.
- A huge `shape-margin`, such as `1e9px`, removes the float area of an image. Gradients and `circle()` do the same without these entries.

### Still failing

| Page | Why |
|---|---|
| `fetch-canvas-tainting-video.https.html`, its `-cache` and `-with-range-request` variants, and three audio cases in `fetch-request-redirect.https.html` | The dummy media backend loads nothing, not even a WAV file without a service worker. The tainting checks need a run with GStreamer |
| `fetch-audio-tainting.https.html` | Servo has no `createScriptProcessor()`. The page also needs decoded audio, so this belongs with Web Audio |
| `embed-and-object-are-not-intercepted.https.html` | Servo does not load HTML in `<embed>`. The `embeddocument` entry of [#311](https://github.com/jonathanKingston/browser-engine-experiments/pull/311) adds that, but was not tried here |

### Left out on purpose

`xsl-base-url.https.html` needs XSLT, which browsers are removing. [Interoperability focus areas](interop-focus-areas.md) and [the oldest parts of the platform](oldest-platform.md) leave XSLT out for the same reason.
