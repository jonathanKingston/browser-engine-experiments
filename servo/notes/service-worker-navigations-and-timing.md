# Service worker navigations and timing

Ten pending entries, from `workerredirectbase` to `cachedtiming`, fix redirects, navigation preload and timing entries for pages with a service worker. They follow stage 1279 (`weblocksnames`) as one batch and come from [#412](https://github.com/jonathanKingston/browser-engine-experiments/pull/412). They build on the [stream and preload stages](service-worker-streams-and-preload.md).

Two preferences turn off what departs from a specification. The [table of differences](specification-differences.md) lists both.

## Origins

A navigation that a worker passes on keeps its own origin, so a cross-site form post still looks cross-site to the server. The worker's process never supplies that origin. Net keeps it, gives the worker a random id, and checks the worker's origin and the method, mode and URL of the request that comes back with it.

Net forgets the navigation once the worker has responded. A worker that sends the request again later sends its own origin.

## Comparison

Two release builds ran 4,095 pages on Linux x86_64 with four processes: service workers, workers, Fetch, the HTTP cache, XHR, beacons, preload, cookies, CSP, mixed content, iframes, history and all timing tests.

| Build | Pages passing | Assertions passing | Timeouts | Crashes |
|---|---:|---:|---:|---:|
| `weblocksnames` | 3,025 | 26,625 | 132 | 1 |
| `cachedtiming` ([pair](https://github.com/jonathanKingston/browser-engine-experiments/blob/9f63fc27e4164d41cf3c3260d3845e743a34b8d6/servo/pending/cachedtiming/focused.json.gz)) | 3,034 | 26,738 | 128 | 0 |

After the run, only a unit test of `workerbodysize` changed.

Every page that changed ran three more times on each build, with a new browser each time. Ten pages fail every time before and pass every time after:

* nine under `service-workers/service-worker/`: `navigation-headers`, `navigation-preload/redirect`, `navigation-redirect-resolution`, `navigation-timing`, `navigation-timing-sizes`, `performance-timeline`, `resource-timing`, `resource-timing-cross-origin-server-timing` and `resource-timing-fetch-variants`
* `performance-timeline/case-sensitivity.any.worker.html`

`same-site-cookies.https.html` goes from 16 to 40 of 66 assertions, and `resource-timing-bodySize.https.html` from 6 to 22 of 24. The other seven gains in the pair are chance: the older build also passes those pages in some runs.

## Lost pages

No page fails every time on the newer build alone. Eight pages stop passing in the pair, and more varied in later runs.

* **Test order.** `fetch-cors-exposed-header-names.https.html` leaves a worker registered for `resources/simple.html`. Any of `fetch-event`, `fetch-event-within-sw`, `static-router-fetch-event`, `static-router-main-resource` and `static-router-multiple-caches` then fails in the same browser, three times out of three on both builds. `navigation-headers`, `navigation-preload/redirect` and `same-site-cookies` used to time out, which restarted the browser. They finish now, so the worker can reach more pages.
* **`update-not-allowed.https.html`** rarely hangs in its last assertion. In new browsers that happened in 2 of 300 runs, and in none of 300 before. It also happened once on each build in a browser that had run other tests. It hangs without these entries too, and [`workerendmessages`](service-worker-combined.md#messages-lost-at-the-end-of-an-event) fixes it.
* **`clients-get.https.html`** times out in 6 of 60 runs, and in 2 of 60 before. The page can miss a message that its frame sends before the page listens.
* These also vary on both builds. Each count is out of 30 runs unless noted. The stale, preload and `iframe-src-204` runs came before the last fix to `workerbodysize`:

| Page | Fails before | Fails after |
|---|---:|---:|
| `frame-src-same-document-meta.sub.html`, 90 runs | 3 | 7 |
| `document-write-iframe.html` | 1 | 2 |
| `redirect-keepalive.https.any.html` | 9 | 7 |
| `navigation-unload-same-origin-fragment.html` | 21 | 11 |
| `window-open-popup.html` | 6 | 10 |
| `stale-script.html` | 10 | 8 |
| `stale-css.html` | 8 | 8 |
| `stale-image.html` | 14 | 15 |
| `link-header-preload-delay-onload.html` | 2 | 3 |
| `iframe-src-204.html` | 3 | 1 |
| `same-document-traversal-cross-document-traversal.html`, 60 runs | 35 | 30 |

`huge-fetch.any.sharedworker.html` failed once in the full run and passes three times out of three alone on both builds.

## Preferences and other checks

With `compat_service_worker_navigation_redirect_enabled` off, `navigation-preload/redirect` fails as before. `navigation-headers` stops after 29 assertions, not 43. Net now knows the redirects of a navigation that a worker passes on, and Fetch refuses such a response. With `compat_service_worker_timing_enabled` off, the four pages about worker times and server timing fail as before.

Each entry builds alone, and the lint check passes. Seven `servo-net` unit tests fail on both builds. Four need IPv6, and three start a runtime that is already running.

## Still failing

* `navigation-redirect-body.https.html` navigates a `<frame>`, which needs [#311](https://github.com/jonathanKingston/browser-engine-experiments/pull/311). The same page with an `<iframe>` passes, also without these entries.
* `same-site-cookies.https.html` finds `SameSite=Strict` cookies on cross-site navigations, with or without a worker.
* `resource-timing-bodySize.https.html` expects the size of a cross-origin response that the worker passes on, although the timing allow check fails.
* A navigation inside an `object`, `embed` or `frame` sends `Sec-Fetch-Dest: iframe`.
* A script that `importScripts()` fails to load has no timing entry.
* A response from the HTTP cache has sizes of 0.
* Static routes have no resource timing.
