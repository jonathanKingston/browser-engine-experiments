# Connection-Allowlist

A page can send [`Connection-Allowlist`](https://wicg.github.io/connection-allowlists/) to list the only URLs that it and its workers may connect to. Servo ignored the header. This is still a WICG proposal, so `network_connection_allowlist_enabled` is off by default and joins the other experimental features.

## Size

The core is about 340 lines, a third of them tests, in two patches. `inertlinks` and `errorpageicon` fix older bugs that the checks showed. The rest of the proposal is left out for now:

* **Reports.** `Connection-Allowlist-Report-Only` and `report-to` block nothing, so Servo ignores them. Reports need a new body type, a message from the network thread, and the source document of a navigation.
* **WebRTC.** The proposal blocks it unless the header has `webrtc=allow`. Servo does not block it yet. **With `dom_webrtc_enabled`, a page can still connect past its list.** Remote candidates can come from the session description as well as `addIceCandidate()`, so the block belongs at the media backend.
* **History.** The proposal checks a history traversal against the page being left. Servo usually has the old document and connects to nothing. If it dropped the document, it reloads it with the policies of the page that first opened it.
* **Navigation preload.** The test pages also check the request against the service worker's own list. The proposal does not mention it, so Servo only checks the list of the page that navigates.
* **`iframe` requirements.** No browser passes the pages for the `connectionAllowlist` attribute.
* Payments, web authentication, speculation rules, early hints and FedCM, which Servo does not have.

Servo does not act on `preconnect` or `dns-prefetch`, so there is nothing to block. `WindowClient.navigate()` and `Clients.openWindow()` always fail in Servo.

## `inertlinks`

`DOMParser`, `innerHTML`, `insertAdjacentHTML()` and `<template>` all parse into a document with no browsing context. Servo started `prefetch`, `preload`, `modulepreload` and `icon` links from there. HTML only fetches a link that is browsing-context connected.

These documents have no policies, so the requests also got past the page's Content Security Policy, and the page never had to insert the markup. Links that a page did insert were often fetched twice. Style sheets already had this check.

## `errorpageicon`

After a top-level page loads, Servo asks its server for `/favicon.ico` if the page names no icon. It did this for error pages too. A navigation that a policy blocks shows an error page, so the blocked server still got a request, and a page could put data in the host name. Error pages no longer look for an icon.

## `connectionallowlist`

* The policy container keeps the parsed list, next to the Content Security Policy list. Dedicated, shared and service workers use the header of their own script. Workers at `blob:` and `data:` URLs inherit the list of the page that made them.
* The check is in main fetch, with the checks for bad ports, mixed content and Content Security Policy. Every one of them can block. It covers subresources, `keepalive`, `sendBeacon()`, `fetchLater()`, workers' scripts, WebSocket and WebTransport, and runs before a service worker sees the request.
* A redirect is blocked unless the header has `redirects=allow`. The first request has reached its server by then, but the next one is not sent. With `redirects=allow` the redirect can go anywhere. Any token other than `block` allows redirects, as the proposal says. A string does not.
* Only the first list in the header counts. Bad patterns and unknown items are skipped, so `()` and a list of only bad patterns block everything. A header that is not a valid structured field is ignored.
* Compiling a URL pattern takes about 0.35 ms and every request brings its own copy of the list, so the 128 latest patterns stay compiled. Checking ten patterns then takes about 0.01 ms.

## `connectionallowlistnavigation`

`navigationpolicy` gives links, forms, `location` and `window.open()` the policies of the document that starts them. It hides them from the request when the destination is `document`, because Content Security Policy's fetch directives do not cover top-level navigations. A connection allowlist does, so the request now keeps the allowlists. Without that, a page could navigate a window anywhere.

A middle click and the first `about:blank` page of a new window had no policies from the page that opened them. They now have all of them, as HTML says. Otherwise a page could open an empty window and connect from there.

## Checked by hand

Small pages on a local server made each kind of request, and a script compared the result with the server's log. A request that should be blocked must never appear there, and neither must any that the page did not plan. The second check is what found `errorpageicon`. All of it ran in one process and with `--multiprocess`, except the middle click, which ran in one process.

## Measurements

Measured on stage 1279 with #363's `emptylinkheader`, `linkheadermodulepreload` and `wasmmoduleclone` and #405's two entries on top. The comparison has 4,343 pages: the 92 for this feature, and others for Content Security Policy, fetch, workers, WebSocket, links and navigation. Passing pages go from 3,407 to 3,441. In `connection-allowlist` they go from 12 to 44. That includes `link_header_modulepreload_deny`, which #363 had lost. The other page it lost, `link_header_prefetch_as_document_deny`, only fails when `linkheaderprefetch` is there. With that patch on top of these, all 14 `link` pages pass. The other three pages that gained had timed out before, and nothing here explains them, so they may be chance.

One page lost its pass. `window-open-popup` reads the location of a window while one document replaces another. It failed 5 of 25 runs without these patches and 7 of 25 with them.

With the preference off, the page of subresource requests sends the same requests as before.

These pages under `connection-allowlist` still fail:

* `reporting-*`, `fedcm-reporting`, `service-worker-reporting*` and `webrtc-queuereport-*` need reports.
* `webrtc-block*` and `webrtc-local-scheme-block` need the WebRTC part.
* `payment-request-*`, `web_auth_*`, `speculation_rules_*`, `early_hints_*` and `iframe-connectionallowlist-*` need features that are left out.
* `webtransport-*` time out because the test machine ran without the HTTP/3 server. WebTransport uses the same check, but it is untested here.
* `link_header_prefetch_allow` and `link_header_prefetch_as_document_allow` need `linkheaderprefetch`, and pass with it.
* `service-worker-navigation-preload` checks the worker's own list, as above.
* `service-worker-shared-worker` gives a shared worker an empty list, which blocks the `importScripts()` call that it answers messages with. The page failed before too, but now it times out.
* `iframe-contentwindow-injection` reads frames at `about:`. Servo gives them an opaque origin.
