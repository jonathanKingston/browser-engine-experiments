# What service workers intercept

These entries follow `workerfetchbody`. They cover which clients a service worker controls, and what the responses it hands on may be used for. [Results](../pending/cspevaldirective/focused.json.gz) compare `workerfetchbody` with `cspevaldirective` as one batch, on a series that already had `opaqueorigins`. That patch made `redirectedorigin` redundant, so the batch no longer has it.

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

`insecureancestor`, `sandboxedblob` and `sandboxedparent` gain no page yet. Their tests also need `clients.claim()` or `clients.matchAll()`, which [stages 1104–1114](service-worker-clients.md) add. This comparison is older. Copies of `secure-context`, `sandboxed-iframe-fetch-event` and `worker-in-sandboxed-iframe-by-csp-fetch-event` that ask the worker with a fetch instead fail before these patches and pass after them. `workercsperror` is needed by the pages that `workercspreport` gains.

## Losses in the comparison

The comparison covers 3,593 pages. Pages that changed ran twice more on both builds. 45 pages gained in all three runs and one lost. The 45 are the pages the batch gained before, without `http-to-https-redirect-and-register.https.html`, which `opaqueorigins` now gains.

`registration-updateviacache.https.html` loses 10 of its 25 assertions, because of `authentry`. The patch remembers a login and sends it with every later request to that origin, and `HttpCache` never stores a response to a request with an `Authorization` header. The test expects an imported script to come from the cache. It passes on its own and after pages without a login. It fails after pages that log in, such as `fetch-cors-xhr.https.html` and `fetch-response-taint.https.html`. The same order passes without the batch. The rule in `HttpCache` is for shared caches, and a browser cache is private, so the cache is the place to fix this.

The saved pair also lists five other lost pages and six more gains. They gave different results between runs of the same build:

| Page | Passes before | Passes after |
| --- | ---: | ---: |
| `document-write-iframe.html` | 3 of 3 | 2 of 3 |
| `request-cache-no-store.any.worker.html` | 3 of 3 | 2 of 3 |
| `fetch-mixed-content-to-inscope.https.html` | 3 of 3 | 2 of 3 |
| `ready.https.window.html` | 3 of 3 | 2 of 3 |
| `stylesheet-cssrules-serviceworker-passthrough-redirect.https.html` | 1 of 3 | 0 of 3 |

One browser ran out of memory in the first run of each build. `request-cache-no-store.any.worker.html` was open when that happened after the patches. The 18 pages that started shortly before either kill ran twice more on both builds, with the same results on each.

The pair was measured before `workerrequestbody` and the stages it needs landed. The 75 pages that changed ran again on the build of `workerrequestbody` with and without this batch. All 45 gains and the `registration-updateviacache` loss are the same there.

The four `webtransport` pages ran without WPT's HTTP/3 server on both builds.

## Clients

A worker that a service worker controls tells the manager so, and tells it again when it ends. The manager does not hear when a shared worker ends, so shared workers do not. A registration can replace a worker that still controls one.
