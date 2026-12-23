# Content Security Policy pages that still time out

`styleerrorevent` through `javascripturltarget` report blocks that used to be silent. These pages still time out. Each cause was checked in a build with those stages.

| Page | Cause |
|---|---|
| `parsing/invalid-bytes.html`, `generic/only-valid-whitespaces-are-allowed.html`, `trusted-types/navigate-to-javascript-url-csp-headers.html`, `trusted-types/should-sink-type-mismatch-violation-be-blocked-by-csp-001.html`, `trusted-types/should-trusted-type-policy-creation-be-blocked-by-csp-002.html` | The HTTP client rejects a response if a header holds a control character or continues on another line, so the frame never loads. A local server showed this for U+0001, U+000B, U+000C, U+007F, a bare CR and a folded line. Asking the client to skip invalid headers would drop the policy and allow what it blocks. |
| `inheritance/about-blank-from-javascript-url-inherits-csp-from-initiator.sub.html`, second test of `inheritance/blob-url-inherits-from-initiator.sub.html` | Setting `location` on a cross-origin window in another script thread throws a `SecurityError`. |
| `inheritance/location-reload.html`, last test | Reloading a `srcdoc` frame loses its content. |
| `frame-src/frame-src-redirect.html` | The page expects the redirect target in `blockedURI`. Servo reports the violations with the URL before the redirect, as the [specification](https://www.w3.org/TR/CSP/#should-block-request) asks. The target of a cross-origin redirect is not the embedder's to read. Firefox does not pass this page either. |
| `svg/object-in-svg-foreignobject.sub.html` | Servo draws inline SVG as an image and does not render `foreignObject`, so an `<embed>` inside it is never set up. |
| `img-src/svg-use-blocked.tentative.html`, `img-src/css-filter-blocked.tentative.html` | Servo does not load external resources for `<use>` or `filter: url()`. There is no request to block. |
| `subresource-integrity/integrity-policy/script.https.html?reporting=true` | `Integrity-Policy` is not implemented. |
| `reporting/document-reporting-default-endpoint.https.sub.html`, `reporting/document-reporting-path-absolute.https.sub.html` | They wait for a deprecation report about `webkitRequestAnimationFrame()`, which Servo does not generate. |

`inheritance/history-multi-frame-navigation.html` failed its first check before and now times out. The policy is inherited, so the page goes on to a same-document navigation while its parent has a history navigation pending, and stops there. The unpatched build stops at the same step if the policy is removed from the page.

The last same-origin test of `inheritance/history.sub.html` also used to fail its first check. It now gets past it and sometimes times out after `history.back()`. That race has not been traced.

`trusted-types/navigate-to-javascript-url-csp-headers.html` has a second problem. Each `require-trusted-types-for` policy runs the check again, and each run reports every policy, so five policies give 30 violations instead of 5.

## Comparison

The saved pair covers 3,068 pages on Linux x86_64: all of `content-security-policy` except `blob-url-in-main-window-self-navigate-inherits.sub.html`, and the neighbouring frame, navigation, form, reporting, trusted types and `fetch/metadata` tests. That page [hangs WebDriver](../../crashes/README.md) without the stages in 4 of 4 runs and passes with them in 4 of 4. 20 of the pair's 22 gains come from the stages. `the-history-interface/001.html` and `same-document-traversal-cross-document-traversal.html` are flaky on both builds.

None of the three losses comes from the stages:

* `navigation-unload-same-origin-fragment.html` failed 10 of 24 repeats without the stages and 13 of 24 with them.
* `replace-before-load/window-open-popup.html` failed 4 of 24 without them and 3 of 24 with them.
* `iframe-src-204-pushState-replaceState.html` passed every repeat, 171 on each build. The error it met, "The operation is insecure", also comes up now and then in `iframe-src-204.html` on both builds.

`frame-src/frame-src-same-document-meta.sub.html` times out in both reports of the pair, but passed 23 of 24 repeats with the stages and none without them. It calls `window.open()` with the name of a frame. If the frame's document is still in another script thread, Servo returns early and nothing is loaded or reported.

## Prefetches

No policy blocked a prefetch. The `csp` crate looks a prefetch up as `default-src`, which had no fallback list, so every directive answered "allowed". Five tests passed only because resource timing reported empty bodies, until `timingbodysizes` measured them.

`prefetchpolicy` allows a prefetch if its URL matches the source list of `default-src` or of any other directive that controls fetches. Directives such as `base-uri` do not count. The same check runs again on each redirect. The specification leaves `default-src` itself out, so `default-src 'self'` would allow no prefetch at all. WPT expects such a prefetch to load, so the patch lets it. Set `compat_prefetch_default_src_enabled` to false for the specified behaviour. One existing crate test expected `'self'` on `notriddle.com` to match `www.notriddle.com`. It passed because of the bug, so its URL changed. Servo ignores `Link: rel=prefetch` headers, so they cannot get around a policy.

The tests for blocked prefetches wait for a resource timing entry, so `failedfetchtiming` comes first. Servo left out blocked requests, following an old draft of Resource Timing. The Fetch specification reports them, without details such as connection times. `eventsourcetiming`, `responsestatus` and `timingschemes` landed later and changed the same code, but still left out failed fetches. `entries-for-network-errors.sub.https.html` timed out for that reason. It now finishes, and fails only because `contentEncoding` is missing.

The saved pair for these two stages covers 2,624 pages: `content-security-policy`, `trusted-types`, every page that reads performance entries, and nearby fetch, preload, integrity and service worker tests. Eight of its 11 gains come from the stages and held in 8 of 8 repeats. The other three are flaky. So are the three losses, all of which also fail without the stages:

* `redirect-keepalive.https.any.html` timed out in 3 of 24 repeats without the stages and 5 of 24 with them.
* `internal-resources-not-counted.html` failed 7 of 8 and 6 of 8.
* `measure_associated_with_navigation_timing.html` failed 5 of 8 and 6 of 8, from rounding.
