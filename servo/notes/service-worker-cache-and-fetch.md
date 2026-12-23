# Service worker cache and fetch events

Stages 1040–1047 add the `Cache` methods and stages 1048–1058 let a service worker answer navigations and subresource requests. They build on the [lifecycle stages](service-worker-lifecycle.md). The patches come from [#284](https://github.com/jonathanKingston/browser-engine-experiments/pull/284).

## Comparison

Three release builds ran the 1,587 pages used for stage 919 on Linux x86_64 with four processes. All three were built on stage 936, before stages 937–1039 landed, so each saved pair records its original source trees. No build crashed.

| Build | Pages passing | Assertions passing | Timeouts |
|---|---:|---:|---:|
| `workerimports` | 903 | 13,334 | 96 |
| `streamlocked` ([pair](../results/focused/streamlocked.json.gz)) | 940 | 13,962 | 94 |
| `workerfetchbody` ([pair](../results/focused/workerfetchbody.json.gz)) | 1,001 | 14,411 | 98 |

The 139 pages with a changed page result, a changed harness status or a lost assertion ran three more times on each build, with a new browser for every page. Each build gave the same page counts in all three runs.

* **`streamlocked`** ([first](../results/batches/workerimports-streamlocked-control-1.json.gz), [second](../results/batches/workerimports-streamlocked-control-2.json.gz), [third](../results/batches/workerimports-streamlocked-control-3.json.gz)): all 38 gains repeat. The lost page, `getregistration.https.html`, and all five lost assertions pass on both builds. They fail only in the full run, most likely because of a worker that an earlier page left behind.
* **`workerfetchbody`** ([first](../results/batches/streamlocked-workerfetchbody-control-1.json.gz), [second](../results/batches/streamlocked-workerfetchbody-control-2.json.gz), [third](../results/batches/streamlocked-workerfetchbody-control-3.json.gz)): 66 of the 67 gains repeat. The other is `getregistration.https.html` again. Five of the six lost pages and 77 of the 87 lost assertions repeat. `installing.https.html` passes on both builds.

## With later stages underneath

The same 19 patches on top of stage 1031 (`rtcdatachannels`) then [ran the same pages](../results/batches/workerfetchbody-after-rtcdatachannels.json.gz). Stages 1032–1039, for masks and WebRTC, landed after that run and are not in it. It passed 1,002 pages and 14,449 assertions, with 95 timeouts and no crash. The eight pages that differed from the older build ran three more times on both, with a new browser for every page. Neither of the two pages lost in the full run fails there. `streams/idlharness.any.serviceworker.html` and `readable-streams/from.any.serviceworker.html` pass only on that build, and three pages no longer time out.

The WebTransport server that the runner now starts needs IPv6, which this machine lacks, so this run used the runner from before that change.

## Remaining losses

Navigations did not reach a service worker before these stages, so the network answered them and some tests passed without the feature they name. [Stages 1065–1077](service-worker-streams-and-preload.md) add navigation preload, and all five lost pages pass again.

* 73 assertions on seven pages need navigation preload: `navigation-headers`, `navigation-sets-cookie`, `same-site-cookies`, and `chunked-encoding`, `content-encoding`, `samesite-cookies` and `samesite-iframe` under `navigation-preload`. These include all five lost pages. In the first three, the preload case stops the page, so the cases after it do not run.
* Two need the Clients API: `controlled-iframe-postMessage.https.html` and the last case of `navigation-redirect.https.html?client`. Before, their frames loaded from the network.
* Two are in `fetch-event.https.html`. Its case for a reload through history traversal now times out, so the two after it do not run. Both pass again on top of stage 1031.

## Request bodies

`workerfetchbody` sends a request with a body to the network without asking the worker. The worker cannot see the body yet, so `respondWith(fetch(event.request))` sent a form submission without its data. The cost is that a worker cannot answer a POST itself. On the build without this patch, `fetch-response-xhr.https.html`, `invalid-blobtype.https.html` and `invalid-header.https.html` pass. Stage 1077 replaces it: [the worker can read request bodies](service-worker-streams-and-preload.md).
