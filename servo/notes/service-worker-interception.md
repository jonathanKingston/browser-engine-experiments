# What service workers intercept

These entries follow `brokenbody`, stage 1125. They cover which clients a service worker controls, and what the responses it hands on may be used for. [Results](../pending/cspevaldirective/focused.json.gz) compare `brokenbody` with `cspevaldirective` as one batch. `opaqueorigins`, which landed first, made `redirectedorigin` redundant, so the batch no longer has it.

## Where the patches differ from the specifications

The Fetch, HTML and Service Worker specifications could not be reached while writing these. Steps are quoted from comments already in Servo or written from memory, so check them before sending anything upstream.

* `workercsperror` rejects `register()` with a `SecurityError`. The specification treats a script blocked by Content Security Policy as a network error, which gives a `TypeError`.
* `sandboxedblob` lets a `blob:` URL with an opaque origin past the mixed content check. The specification only allows URLs that are potentially trustworthy, and an opaque origin is not.
* `authentry` skips credentials that the server answers with a 401. Entries are kept per origin, because Servo does not store a realm.
* `opaqueorigins` compares a message’s origin with the final URL of the document, as `redirectedorigin` did in this batch. The script process reports that URL. The old check used the URL from before redirects, which script could not choose, so it was stricter against a compromised script process.

## What the embedder policy covers

`embedderpolicy` and `credentialless` apply the policy to subresources and to cached responses. They do not:

* check the policy of a frame or a dedicated worker against that of its parent
* check `Cross-Origin-Resource-Policy` on navigations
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

The batch now gains nine more pages, which timed out until [stages 1104–1114](service-worker-clients.md) added `clients.claim()` and `clients.matchAll()`. They are not in the table. Three of them, `secure-context`, `sandboxed-iframe-fetch-event` and `worker-in-sandboxed-iframe-by-csp-fetch-event`, test `insecureancestor`, `sandboxedblob` and `sandboxedparent`. `workercsperror` is needed by the pages that `workercspreport` gains.

## Losses in the comparison

The comparison covers 3,593 pages. Pages that changed ran twice more on both builds. 54 pages gained in all three runs and one lost.

`registration-updateviacache.https.html` loses 10 of its 25 assertions, because of `authentry`. The patch remembers a login and sends it with every later request to that origin, and `HttpCache` never stores a response to a request with an `Authorization` header. The test expects an imported script to come from the cache. It passes on its own and after pages without a login. It fails after pages that log in, such as `fetch-cors-xhr.https.html` and `fetch-response-taint.https.html`. The same order passes without the batch. The rule in `HttpCache` is for shared caches, and a browser cache is private, so the cache is the place to fix this.

The saved pair also lists eight other lost pages. All eight passed in all three runs before the patches:

| Page | Passes after |
| --- | ---: |
| `304-update.any.sharedworker.html` | 2 of 3 |
| `getregistration.https.html` | 2 of 3 |
| `heuristic.any.html` | 2 of 3 |
| `heuristic.any.sharedworker.html` | 2 of 3 |
| `request-cache-default.any.sharedworker.html` | 2 of 3 |
| `request-cache-force-cache.any.html` | 2 of 3 |
| `request-cache-force-cache.any.sharedworker.html` | 1 of 3 |
| `update-no-cache-request-headers.https.html` | 2 of 3 |

All but `getregistration` fail because a response that should be cached is not. That matches the login problem above, but it has not been confirmed for these pages.

`blob-url-in-main-window-self-navigate-inherits.sub.html` crashed after the patches and timed out before them. It crashes on both builds in both reruns.

The four `webtransport` pages ran without WPT's HTTP/3 server on both builds.

## Clients

A worker that a service worker controls tells the manager so, and tells it again when it ends. The manager does not hear when a shared worker ends, so shared workers do not. A registration can replace a worker that still controls one.
