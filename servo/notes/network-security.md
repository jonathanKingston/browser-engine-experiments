# Networking, policies and navigation

The batch that ends at `debuggersecure` covers the WPT pages in networking and security that Safari Stable passes and stage `hyphensproperty` failed. This note lists what the larger patches leave out. [Differences from specifications](specification-differences.md) lists where they follow other browsers instead.

## Speculation rules

`speculationrules` prefetches documents for `<script type="speculationrules">` and for the `Speculation-Rules` header.

* `prerender` rules are ignored. Servo cannot render a page before the user navigates to it.
* `eager` rules wait for the same signs as `moderate` ones, such as the pointer resting on a link. `conservative` rules wait until the user presses it.
* A document has a limited number of prefetches at a time, and a navigation uses a response for up to five minutes.
* `No-Vary-Search` applies to prefetches. The HTTP cache does not use it.
* A prefetch from another site sends no credentials, and is not used if cookies exist for that site.
* A prefetch fails if a service worker controls its URL and the URL is on another site or redirects. A worker without a `fetch` handler does not keep a navigation from using a prefetch.
* Nothing hides the address of the user, so a rule that requires `anonymous-client-ip-when-cross-origin` does not prefetch from other origins.

## Web Authentication

`webauthentication` supports the virtual authenticators that a WebDriver client adds, and no others. A page that asks for a credential in a normal session waits until it aborts the request or its time runs out. Hence `dom_credential_management_enabled` stays off unless experimental features are on.

* Algorithms: ES256 with P-256 keys.
* Attestation is always `none`.
* The `appid`, `prf` and `largeBlob` extensions have no effect.
* A cross-origin frame cannot use credentials, also when `allow` delegates that.
* `signalUnknownCredential()` and the other signal methods are missing.
* A conditional request waits until it is aborted, because there is no autofill.

## WebTransport

* `atomicWrite()` must reject when flow control would block the write. The network stack does not tell script that, so the write waits.
* `commit()` does nothing. It should protect the data before it from a later reset, which needs a QUIC extension that is not widely supported.

## HTTP responses

`responsebytes` changes `http`, `httparse` and `hyper`, because their types refuse what other browsers accept. `StatusCode` holds 100 to 999 there, so a smaller status travels beside the response. A line that is not a valid header is skipped, also when it only has a lone carriage return. `fetch/h1-parsing/lone-cr.any.html` expects a network error for some of these, and no stable browser passes it.

## Expected losses

These pages passed before and fail now. None shows a mistake in the patches.

* `css/css-view-transitions/navigation/prerender-removed-during-navigation.html` and `transition-to-prerender.html` passed because nothing supported speculation rules. They need prerendering. Safari fails both.
* `cookies/name/name-ctl.html` and `cookies/value/value-ctl.html` lose the tests for a line feed and a carriage return in a cookie that HTTP sets. A header line that is not valid is skipped now, which is what the other pages for HTTP parsing need.
* `html/browsers/browsing-the-web/navigating-across-documents/plugin-document.historical.html` puts a PDF file in a frame. Servo has no viewer, so the file is a download now, and the frame keeps its `about:blank`. Safari and Chrome fail it too. Firefox passes, as its viewer has an origin of its own.
* `abort-document-window-stop.sub.window.html`, in the same directory, expects that the new page is current while the old one gets `unload`. That is the opposite order of the specification, and Safari, Chrome and Firefox fail it.
* `html/syntax/charset/xhr.html` goes from 11 to 15 tests out of 22, but loses the ones with a `<meta charset>` in a script, a style sheet or a title. Other browsers skip these elements when they look for it.
* `html/anonymous-iframe/embedding.tentative.https.window.html?3-3`, `5-5`, `7-7` and `9-9`, and `require-corp-embed-anonymous-iframe.tentative.https.window.html` passed because a page with an embedder policy did not check frames of its own origin. Now they need the `credentialless` attribute of frames. Firefox fails all of them. Safari passes `5-5` and `9-9`.
* `fetch/h1-parsing/h1-parsing.tentative.html` and `lone-cr.window.html` want an error for lines that are not valid. Servo skips many of them now. Safari, Chrome and Firefox fail these pages too, most of them with fewer passes than Servo.
* `mimesniff/mime-types/parsing.any.html` and its worker variant go from 942 to 1032 passes out of 1904, as many as Firefox, but lose one test each, for a space before the parameters of a blob's type. `serializedbodytypes` wins it back.
* `subresource-integrity/integrity-policy/tentative/signature.https.html` runs a script that has a signature instead of a hash. Servo doesn't check signatures, so `Integrity-Policy` blocks the script. Safari and Firefox fail the page too.

## Saved comparison

The comparison ran 23,005 pages, all from the directories that these patches can affect. The build before the batch passed 17,786 of them and the last one passes 18,397. The saved file leaves out the 1,206 pages under `encoding/legacy-mb-*`. All of them pass on both builds, and their 1.1 million tests would make the file five times as large.

It also lists pages that changed for other reasons:

* The names of the tests in `css/selectors/parsing/parse-is-where.html` and `location-protocol-setter.html` differ between runs, and all tests pass.
* `user-timing/measure_associated_with_navigation_timing.html` compares sums of times, which rounding can make unequal.
* `webauthn/getcredential-ui-mode-immediate.https.html` goes from 0 to 4 passes out of 6, then waits for a credential.
* `webstorage/localstorage-about-blank-3P-iframe-opens-3P-window.partitioned.html` failed before too. A message and a load race there.
* `link-error-handler-triggers-abort-crash.html` hangs on both builds in some loads. WebDriver reports that `about:blank` has loaded just before another document replaces it, so a script waits in the wrong document. With a small WebDriver client this happened for 5 of 24 browsers before the batch and 5 of 15 after it. In 20 WPT runs of the page it happened 0 and 3 times.
* `preload/prefetch-document.html` navigates once the server has seen the prefetch, which can be before the response is in the cache. In a loop of that step, the page was requested twice in 3 of 25 cases before the batch and 7 of 25 after it. In 20 WPT runs the page failed 0 and 2 times.
* These pages failed in the run after the batch, but did as well on both builds when repeated 5 to 15 times: `clear-site-data/clear-cache.https.html`, `moveBefore-range-iframe-crash.html`, `fetch/api/abort/general.any.html`, `redirect-keepalive.https.any.html`, `precommitHandler-redirect-throws.html` and `html/browsers/history/the-history-interface/001.html`.

## Pages that Servo doesn't follow

* `navigation-timing/response-start-after-coop-bcg-switch-no-tao.tentative.https.html` hides a redirect from the page that started the navigation. HTML shows it if that page has the same origin as the redirect. Only Safari passes.
* `navigation-api/ordering-and-transition/currententrychange-before-popstate-intercept.html` wants `popstate` before `finished` settles, after `intercept()` without a handler. `navigate-event/intercept-popstate-no-handler.html` wants the opposite, and so does HTML. Only Safari passes the first, and only Chrome and Firefox pass the second.

## Known gaps

* `content-security-policy/img-src/{css-filter,svg-use}-blocked.tentative.html` need external SVG filters and `<use>` targets.
* `service-workers/service-worker/update-recovery.https.html` expects no `load` event for a frame whose service worker rejected the request. Servo shows an error page and fires the event.

## Second batch

The batch that ends at `serializedbodytypes` covers pages that still failed at stage 2,978, `avifsignature`, with a process for each site.

* `preconnectlinks` opens one connection for each origin at a time, and closes it after 10 seconds without a request. The connection pool is not partitioned, and does not depend on credentials.
* `preconnecthints` only reads `rel=preconnect` of the first early hints response. Preloads in it wait for the final response.

The saved comparison has 5,848 related pages, run with a process for each site on top of stage 3,054, `quietprocessexit`. 5,048 passed before and 5,062 pass after.

Six pages got worse in that run. When repeated, five pass or come and go on both builds. `navigation-timing/test-timing-attributes-dependent-on-document-load.html` failed in 4 of 14 runs with the batch and in none of 14 without. The unload time of a frame is missing then, and the cause is not known. Two pages that failed before lose one test each:

* `html/browsers/windows/clear-window-name.https.html`: when a page sets `opener` to null just after `window.open()`, a document in another process can still get the opener back. `remoteopener` causes this.
* `fetch/api/response/response-consume.html` expects the form of the MIME type from before `serializedbodytypes`.

These pages still fail, and no patch is planned:

* `content-security-policy/frame-ancestors/frame-ancestors-from-serviceworker-cross-site.https.sub.html` wants a service worker for a frame that has a cross-site ancestor. Its storage is partitioned, as in Chrome, so no service worker controls it.
* `html/anonymous-iframe/embedding.tentative.https.window.html?5-5`, `6-6`, `9-9` and `10-10` need the `credentialless` attribute of frames. Safari passes them because it doesn't support that value of `Cross-Origin-Embedder-Policy`.
* `reporting/reporting-isolated-across-navigations.https.sub.html` reports a violation just before the document navigates, which never reaches the document.
* `content-security-policy/securitypolicyviolation/blockeduri-inline.html` wants the column of an inline script. The parser only counts lines.
* Strings from script are UTF-8, so pages that keep unpaired surrogates in form data or storage fail.
