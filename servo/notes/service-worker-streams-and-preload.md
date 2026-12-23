# Service worker streams, preload and routes

Stages 1065–1077 stream the bodies of service worker responses, add navigation preload and static routes, and let a worker read request bodies. They build on the [cache and fetch stages](service-worker-cache-and-fetch.md). The patches come from [#296](https://github.com/jonathanKingston/browser-engine-experiments/pull/296).

## Comparison

Two release builds ran 3,588 pages on Linux x86_64 with four processes: service workers, streams, Fetch, XHR, timing, preload, the HTTP cache, COOP and COEP. Both were built on stage 1058, before stages 1059–1064 landed, so the saved pair records its original source trees.

| Build | Pages passing | Assertions passing | Timeouts | Crashes |
|---|---:|---:|---:|---:|
| `workerfetchbody` | 2,387 | 34,010 | 173 | 1 |
| `workerrequestbody` ([pair](../results/focused/workerrequestbody.json.gz)) | 2,423 | 34,287 | 162 | 0 |

41 pages are gained and five are lost. The five pages that stages 1040–1058 lost for want of navigation preload pass again.

The pages that got worse, and the gains that the patches do not explain, ran three more times on each build, with a new browser for every page. Four pages then ran 30 times on each.

* **`prefetch-transfer-size-iframe.html`** is the only loss that repeats. It expects a transfer size of 0, which Servo used to report for everything. Servo resolves the relative link in that test against the parent page and loads a 404 page, whose real size it now reports.
* **`xhr/send-redirect.htm`** fails in 12 of 30 runs on both builds.
* **`huge-fetch.any.js`** sometimes gets an empty body when its variants run one after another. That happened in 4 of 12 rounds before and 1 of 12 after.
* **`prefetch-document.html`** loses one assertion in 15 of 30 runs on both builds.
* **`skip-waiting-without-using-registration.https.html`** and **`cross-realm-read.html`** pass every time on both builds. Each failed once, in the full run.
* **`resource-popup.https.html`** passes five to nine of its 12 assertions, at random, on both builds.
* `redirect-keepalive`, `ServiceWorkerGlobalScope/unregister`, `getregistration`, `installing` and `navigation-redirect.https.html?default` also pass on the older build when they run alone. They are not gains of these patches.

## With later stages underneath

A release build of stage 1077 ran 677 of these pages: service workers, streams and the pages the patches claim. It passes 505, against 502 for the same patches on stage 1058. Two pages lose an assertion. `claim-with-redirect.https.html` passes five times out of five alone, and `performance-timeline.https.html` has a rounding flake on both builds.

## Not run

* The machine has no IPv6. WebTransport pages need it, and so do four of the `servo-net` HTTPS unit tests.
* macOS.

## Still failing

* `navigation-headers.https.html` passes 43 of 83 assertions and `same-site-cookies.https.html` 16 of 66. Both time out before their last cases. [Later entries](service-worker-navigations-and-timing.md) end the timeouts and fix the first page.
* `navigation-preload/redirect.https.html` needs `clients.matchAll()`. [Stages 1104–1114](service-worker-clients.md) add it, and the page then passes three of four assertions. [`preloadredirect`](service-worker-navigations-and-timing.md) fixes the last one.
* Most static router pages register a module worker. [Stages 1122–1125](service-worker-modules-and-updates.md) add those.
* Two static router assertions need `ignoreCase` to cover wildcard patterns, a bug in the `urlpattern` crate. [`urlpatterncase`](service-worker-lifecycle.md#updates-routes-and-clearing-data) fixes it.
* Static routes have no resource timing.
* Removing a frame, or navigating it away, does not cancel a page load that never ends. Servo cannot cancel a navigation fetch once it has started.
