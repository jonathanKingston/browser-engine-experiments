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

## Window clients

Pending: `inheritcontroller`, `aboutclients`, `keepblankclient`, `windowclientnavigate`, `sandboxederror` and `focusedancestors`, in that order. They cover documents that take over the controller of the page that made them, and what a service worker can do with a window client.

* **Documents that are not fetched.** An `about:blank`, `about:srcdoc`, `blob:` or `javascript:` document gets the controller of its creator if both have the same origin. A document sandboxed to an opaque origin gets none. The constellation lists an `about:` client under the origin it recorded for the document itself, not under one that a content process sends.
* **The first `about:blank` of a frame or popup.** It is a client too. The document that replaces it keeps the client id if it reuses the window. Messages sent before then wait until the new document has been parsed, sets `onmessage` or calls `startMessages()`. As in HTML, the first document's own queue isn't enabled by parsing, so `addEventListener()` alone gets no messages there.

### `WindowClient.navigate()`

The manager checks that the calling worker is the active worker of the client. The constellation then asks the client's document to navigate. It settles the promise when a new document becomes active, or when the navigation ends without one. The result is `null` if the new document has another origin.

While the worker is still activating, the promise settles as soon as the navigation starts. The fetch of the new document waits for the worker to activate, so waiting for the document there would never end.

### Measurements

The [saved comparison](../pending/focusedancestors/focused.json.gz) covers all six entries as one batch, built on `weblocksnames`. It has all 340 service worker pages and 2,067 pages about frames, history, navigation, focus, windows, sandboxing and policies. Two release builds ran on the same Linux x86_64 machine with four processes.

* Six pages are gained: `about-blank-replacement`, `client-navigate`, `controlled-iframe-postMessage`, `local-url-inherit-controller`, `sandboxed-iframe-navigator-serviceworker` and `srcdoc-iframe`. Each gain repeats in three more runs per build with a new browser every time.
* The service worker pages ran in full three times per build, and the third run is the saved one. In the first, `clients-get`, `static-router-fetch-event` and `static-router-multiple-caches` were lost.
  * `clients-get` starts to listen for a message from its frame only after `load`. It also timed out in one of eight repeats on the older build, and in none of eight on the newer. With its frame and worker on a small page, the message came before `load` for 13 of 900 frames on the older build and 4 of 900 on the newer. None was lost otherwise.
  * The `static-router` pages depend on the order of the pages. `fetch-cors-exposed-header-names` never removes its worker for `resources/simple.html`. Run after it in the same browser, both builds fail exactly the assertions that were lost. Without it, both pass them.
* `history/the-history-interface/001.html` is lost, and `srcdoc-lifecycle-crash-crbug-1472607` loses an assertion. Neither is a regression. In 36 repeats per build, `001.html` fails 17 times on the older build and 13 on the newer, always including the same assertion. `srcdoc-lifecycle-crash-crbug-1472607` times out 36 and 29 times.
* `history.sub` and `same-document-traversal-cross-document-traversal` lose an assertion. Both also time out on the older build when repeated alone.

* With both new preferences off, the service worker pages lose five assertions: two in `client-navigate`, one in `sandboxed-iframe-navigator-serviceworker` and two in `windowclient-navigate`. The first two pages then fail.
* The two entries that add a preference were changed after these runs, so that they apply on newer stages. Only the order of the lines differs. That final tree was built too, and one more full run of the service worker pages has the same six gains and no lost page.

## Still failing

* `claim-shared-worker-fetch`, `client-url-of-blob-url-worker`, `clients-get-client-types`, `clients-matchall-blob-url-worker`, `clients-matchall-client-types` and `clients-matchall-include-uncontrolled` need workers to be clients too. The pending [interception patches](service-worker-interception.md) let service workers control them. They must then be listed here.
* `partitioned`, `partitioned-claim` and `partitioned-getRegistrations` need storage partitioned by top-level site. They pass with the pending [`partitionedworkers`](storage-partitioning.md).
* `openWindow()` and `focus()` always reject, and `ancestorOrigins` is missing.
* A page reached through a cross-origin redirect is not listed, because the constellation still checks the first URL of the navigation.
* A window opened with `noopener` is reported as `auxiliary`.
* `client-url-creation-url` waits for a message from a frame, but starts to listen only after the frame's `load` event. The frame sends the message while it is parsed, and Servo delivers it before `load`. Both orders are allowed, and a small page shows the same order before these entries.
* `clients-matchall-order` expects the window of the WPT runner page among the uncontrolled clients. Servo's test harness has no such window. `focusedancestors` fixes the one other failure.
* `windowclient-navigate` expects `top-level` as the frame type of a window opened with an opener. The specification says `auxiliary`, and `navigate-window` expects that too. The other 21 assertions pass.
