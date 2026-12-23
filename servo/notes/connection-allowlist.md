# Connection-Allowlist

A page can send [`Connection-Allowlist`](https://wicg.github.io/connection-allowlists/) to list the only URLs that it and its workers may connect to. Servo ignored the header. This is still a WICG proposal, so `network_connection_allowlist_enabled` is off by default and joins the other experimental features.

The three patches below are written and checked by hand. They are not parked yet, because their web-platform-tests runs are still to come.

## Size

The core is about 450 lines, a third of them tests, in two patches. `inertlinks` fixes an older bug that the checks showed. The rest of the proposal is left out for now:

* **Reports.** `Connection-Allowlist-Report-Only` and `report-to` block nothing, so Servo ignores them. Reports need a new body type, a message from the network thread, and the source document of a navigation. #350 rewrites that code for Content Security Policy, so this should follow it.
* **WebRTC.** The proposal blocks it unless the header has `webrtc=allow`. Servo does not block it yet. **With `dom_webrtc_enabled`, a page can still connect past its list.** Remote candidates can come from the session description as well as `addIceCandidate()`, so the block belongs at the media backend.
* **History.** The proposal checks a history traversal against the page being left. Servo usually has the old document and connects to nothing. If it dropped the document, it reloads it with the policies of the page that first opened it.
* **`iframe` requirements.** No browser passes the pages for the `connectionAllowlist` attribute.
* Payments, web authentication, speculation rules, early hints and FedCM, which Servo does not have.

Servo does not act on `preconnect` or `dns-prefetch`, so there is nothing to block. `WindowClient.navigate()` and `Clients.openWindow()` always fail in Servo.

## `inertlinks`

`DOMParser`, `innerHTML`, `insertAdjacentHTML()` and `<template>` all parse into a document with no browsing context. Servo started `prefetch`, `preload`, `modulepreload` and `icon` links from there. HTML only fetches a link that is browsing-context connected.

These documents have no policies, so the requests also got past the page's Content Security Policy, and the page never had to insert the markup. Links that a page did insert were often fetched twice. Style sheets already had this check.

## `connectionallowlist`

* The policy container keeps the parsed list, next to the Content Security Policy list. Dedicated, shared and service workers use the header of their own script. Workers at `blob:` and `data:` URLs inherit the list of the page that made them.
* The check is in main fetch, with the checks for bad ports, mixed content and Content Security Policy. Every one of them can block. It covers subresources, `keepalive`, `sendBeacon()`, `fetchLater()`, workers' scripts, WebSocket and WebTransport, and runs before a service worker sees the request.
* A redirect is blocked unless the header has `redirects=allow`. The first request has reached its server by then, but the next one is not sent. With `redirects=allow` the redirect can go anywhere. Any token other than `block` allows redirects, as the proposal says. A string does not.
* Only the first list in the header counts. Bad patterns and unknown items are skipped, so `()` and a list of only bad patterns block everything. A header that is not a valid structured field is ignored.
* Compiling a URL pattern takes about 0.35 ms and every request brings its own copy of the list, so the 128 latest patterns stay compiled. Checking ten patterns then takes about 0.01 ms.

## `connectionallowlistnavigation`

Links, forms, `location`, `window.open()`, refreshes, the navigation API and a middle click now carry the list of the document that starts them. Before, only frames loaded from an `iframe` or `object` had the policies of their page.

Documents at `blob:`, `data:` and `about:blank` URLs inherit the list too. Otherwise a page could open one and connect from there.

### Together with #350

`localurlpolicy` and `navigationpolicy` in #350 change the same lines, so whichever lands second has to be redone. #350 gives these navigations the whole policy container, which replaces most of this patch. One thing must survive: `navigationpolicy` uses an empty container for a request with the destination `document`, because Content Security Policy does not check it. A connection allowlist does. That empty container needs to keep `connection_allowlists`, or a page can navigate anywhere. The `navigation-*` pages catch this.

## Checked by hand

Small pages on a local server made each kind of request, and a script compared the result with the server's log. A request that should be blocked must never appear there. All of it ran in one process and with `--multiprocess`.
