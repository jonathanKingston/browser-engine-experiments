# What service workers intercept

These entries follow `workerfetchbody`. They cover which clients a service worker controls, and what the responses it hands on may be used for. The batch is being measured again without `redirectedorigin`, which `opaqueorigins` made redundant. The results below come from the earlier run, which included it.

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

Each gained page ran on the build after every patch. The builds were made before `workerfetchbody` was added below them.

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

`insecureancestor`, `sandboxedblob` and `sandboxedparent` gain no page yet. Their tests also need `clients.claim()` or `clients.matchAll()`. Copies of `secure-context`, `sandboxed-iframe-fetch-event` and `worker-in-sandboxed-iframe-by-csp-fetch-event` that ask the worker with a fetch instead fail before these patches and pass after them. `workercsperror` is needed by the pages that `workercspreport` gains.

## Losses in the comparison

The comparison covers 3,593 pages and gains 46. It also records five lost pages. Both builds then ran each of them six more times, one page at a time.

| Page | Passes before | Passes after |
| --- | ---: | ---: |
| `request-keepalive-quota.html?include=slow-3` | 6 of 6 | 6 of 6 |
| `report-only-require-corp.https.html` | 6 of 6 | 6 of 6 |
| `redirect-keepalive.https.any.html` | 3 of 6 | 5 of 6 |
| `multiple-content-disposition.tentative.any.html` | 5 of 6 | 6 of 6 |
| `stale-script.html` | 2 of 6 | 3 of 6 |

`fetch-event.https.h2.html` once received the chunks of a streaming upload out of order. It did not happen again in six runs of either build. These patches do not touch request bodies.

## Clients

A worker that a service worker controls tells the manager so, and tells it again when it ends. The manager does not hear when a shared worker ends, so shared workers do not. A registration can replace a worker that still controls one.
