# Service worker clients

Stages 1104–1114 add the service worker Clients API and what its pages depend on: message sources, workers that outlive the document that registered them, and immutable global prototypes. They build on the [stream and preload stages](service-worker-streams-and-preload.md). The patches come from [#293](https://github.com/jonathanKingston/browser-engine-experiments/pull/293).

## Comparison

Two release builds ran 4,264 pages on Linux x86_64 with four processes: service workers, workers, Fetch, XHR, streams, messaging, cookie store, Web IDL, and history, iframe and window controls. Both were built on stage 1077, before stages 1078–1103 landed, so the saved pair records its original source trees.

| Build | Pages passing | Assertions passing | Timeouts | Crashes |
|---|---:|---:|---:|---:|
| `workerrequestbody` | 3,368 | 33,972 | 144 | 1 |
| `controlledprefetch` ([pair](../results/focused/controlledprefetch.json.gz)) | 3,409 | 34,193 | 97 | 0 |

42 pages are gained and one is lost. The lost page and the two lost assertions are flaky on both builds:

* **`fetch/stale-while-revalidate/stale-css.html`** ran 12 more times on each. It failed 8 times before and 6 times after.
* **`preload/prefetch-document.html`** loses one assertion in half of 30 runs, and **`xhr/send-redirect.htm`** fails in 12 of 30. The [stream and preload stages](service-worker-streams-and-preload.md) measured both on two older builds.

Every gained page ran three more times on each build, with a new browser every time. 37 of the 42 gains repeat. `clients-get-cross-origin.https.html` timed out in one of its three runs. The other five also pass alone on the older build, so they are not gains of these patches: `redirect-keepalive`, `controller-on-reload`, `ready`, `skip-waiting-without-using-registration` and `abort-during-done`.

## Still failing

* `partitioned`, `partitioned-claim` and `partitioned-getRegistrations` need storage partitioned by top-level site.
* `openWindow()`, `focus()` and `navigate()` always reject, and `ancestorOrigins` is missing.
* A page reached through a cross-origin redirect is not listed, because the constellation still checks the first URL of the navigation.
* A window opened with `noopener` is reported as `auxiliary`.

## Workers as clients

Five pending entries, `clientworkers` to `redirectedcontroller`, make dedicated, shared and `blob:` URL workers clients too.

A worker tells the constellation when it has its script, when it is about to run it, and when it ends. The constellation compares its origin with the one it holds for the pipeline, and ignores the worker if they differ. It lists workers after windows, in creation order. `clients.get()` waits for a worker that has not run its script yet, as it does for a document.

Two release builds ran 3,142 pages on Linux x86_64 with four processes: all of `/service-workers/`, and the pages elsewhere that run in or test workers. WPT’s HTTP/3 server was off for both.

| Build | Pages passing | Assertions passing | Timeouts | Crashes |
|---|---:|---:|---:|---:|
| `weblocksnames` | 2,485 | 26,440 | 106 | 0 |
| `redirectedcontroller` ([pair](../pending/redirectedcontroller/focused.json.gz)) | 2,495 | 26,463 | 106 | 0 |

Nine pages under `/service-workers/service-worker/` are gained. Each passes in three more runs with a new browser every time, and in none of three without the patches:

* `claim-shared-worker-fetch` and `claim-worker-fetch`
* `client-url-of-blob-url-worker`, `clients-get-client-types`, `clients-matchall-blob-url-worker`, `clients-matchall-client-types` and `clients-matchall-include-uncontrolled`
* `worker-interception` and `worker-interception-redirect`

The pair also lists `fetch-event-within-sw` and `static-router-multiple-caches` as gained. They pass on both builds with a new browser, so they only depend on the pages before them.

| Entry | Pages gained |
|---|---|
| `clientworkers` | `claim-shared-worker-fetch`, `client-url-of-blob-url-worker`, `clients-get-client-types`, `clients-matchall-blob-url-worker` |
| `sharedworkeruse` | `clients-matchall-client-types`, `clients-matchall-include-uncontrolled` |
| `workerclientid` | `worker-interception` |
| `blobworkerclaim` | `claim-worker-fetch` |
| `redirectedcontroller` | `worker-interception-redirect` |

The pair lists one lost page and one more lost assertion, both outside `/service-workers/`:

* **`fetch/api/crashtests/huge-fetch.any.worker.html`** failed once, just after another variant of the page had requested the same cacheable resource in that browser. On its own it passes in all 35 runs of each build. The failure did not come back, so its cause is not confirmed.
* **`html/cross-origin-embedder-policy/shared-workers.https.html`** fails its assertion “derived from owner set” for a `blob:` URL in 49 of 60 runs before and 50 of 60 after. Three frames race to create the worker, and it only passes if the one with the policy is first.

`clients-get.https.html` times out in 3 of 30 runs on both builds when it follows `clients-get-cross-origin` in the same browser.

After the comparison, only a unit test in the last entry changed.

`blobworkerclaim` [differs from the specification](specification-differences.md). A worker with a `blob:` URL inherits the service worker of its creator, but no scope matches its URL, so `claim()` would never reach it. The entry matches the creator’s URL instead. Three assertions of `claim-worker-fetch` need this.

These gaps remain:

* **`controlled-dedicatedworker-postMessage`** fails two assertions. Its service worker waits for `clients.get(event.resultingClientId)` before it answers the request for the worker’s script. The specification makes that call wait until the worker is execution ready, which needs the script. Only Safari passes.
* A shared worker is not listed if the document it starts for has gone before its script arrives, because the constellation then has no origin to check it against.
* A dedicated worker that a shared worker created is dropped along with the document that the shared worker started for, even if both go on running.
