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
* `html/browsers/browsing-the-web/navigating-across-documents/plugin-document.historical.html` puts a PDF file in a frame. Servo has no viewer, so the file is a download now, and the frame keeps its `about:blank`. Other browsers fail it too.
* `abort-document-window-stop.sub.window.html`, in the same directory, expects that the new page is current while the old one gets `unload`. That is the opposite order of the specification, and other browsers time out.
* `html/syntax/charset/xhr.html` goes from 11 to 15 tests out of 22, but loses the ones with a `<meta charset>` in a script, a style sheet or a title. Other browsers skip these elements when they look for it.

## Pages that Servo doesn't follow

* `navigation-timing/response-start-after-coop-bcg-switch-no-tao.tentative.https.html` hides a redirect from the page that started the navigation. HTML shows it if that page has the same origin as the redirect.
* `service-workers/service-worker/update-recovery.https.html` expects no `load` event for a frame that failed to load. HTML fires it.
