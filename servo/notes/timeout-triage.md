# Why Servo pages time out

This note sorts 100 web-platform-tests pages that time out in Servo and pass in at least two of Chrome, Firefox and Safari. It was written against stage `opaqueorigins`.

* 99 pages still timed out with four processes. The 11 with a known fix aside, all of them also timed out when run one at a time, so none is just slow.
* Nine small bugs are fixed in stages 1190–1198, from `shadowtreescroll` to `danglingtarget`. Ten pages now finish with every assertion passing.
* No timeout was traced to a mistake in our patches. Two pages finish on the unpatched pin and wait on ours because of what our patches add. They are the `shape-outside` and `fetch/range` pages below.

| Result | Pages |
| --- | ---: |
| Fixed by the entries here | 10 |
| Fixed by other open PRs | 2 |
| Preference is off | 8 |
| Missing feature | 36 |
| Bug in Servo | 16 |
| Test environment | 3 |
| Covered by other threads | 16 |
| Cause not confirmed | 8 |
| Finishes now | 1 |
| **Total** | **100** |

"Confirmed with a small page" means that a short page written for this note shows the same fault. I ran most of those pages on the unpatched pin too, and the faults were there as well. The pin doesn't have `getAnimations()`, so for `bodyoffsetflush` and animations inside `<svg>` I compared the source instead.

`going-back.sub.https.html` finishes, but some of its assertions fail. It still times out on the unpatched pin.

## Fixed by these stages

Each cause was confirmed with a small page. All nine bugs are also in Servo without our patches.

| Entry | Stopped at | Page |
| --- | --- | --- |
| `shadowtreescroll` | Waiting for a scroll event on the subscroller. The window scrolled instead. | `css/css-scroll-anchoring/shadow-dom-subscroller.html` |
| `viewportedgepoint` | The click. A point exactly on the bottom edge of the viewport counted as inside, so WebDriver didn't scroll and the click missed. | `fullscreen/rendering/fullscreen-root-fills-page.html`<br>`css/selectors/focus-visible-018-2.html` |
| `redirectuserinfo` | Waiting for the frame to load after a redirect to a URL with a user name. | `fetch/security/redirect-to-url-with-credentials.https.html` |
| `preloadascase` | Waiting for `load` on `as="IMAGE"`. | `preload/link-preload-as-case-insensitive.html` |
| `movebeforepicture` | Waiting for `load` after `moveBefore()` into a `picture`. | `dom/nodes/moveBefore/relevant-mutations.html` |
| `bodyoffsetflush` | Waiting for `transitionend`. Reading `offsetTop` on the body didn't update style. | `css/css-transitions/inherit-background-color-transition.html` |
| `svgevtname` | The SVG handler, which threw because `evt` was not defined. | `css/selectors/crashtests/chrome-bug-565742178.html` |
| `xhrabortopen` | Waiting for `loadend` after a handler called `open()`. | `xhr/open-during-abort-event.htm` |
| `danglingtarget` | The click. The link replaced the test page instead of opening a window. | `html/browsers/windows/dangling-markup-window-name.html` |

## Fixed by entries in other open PRs

I found and tested the same two fixes, then dropped mine.

* `invalidtabindex` in #311: `html/interaction/focus/sequential-focus-navigation-and-the-tabindex-attribute/focus-tabindex-order.html`. Tab skipped an element whose `tabindex` was not a number.
* `popupancestor` in #335: `cookies/origin-bound-cookies/scheme-bound-cookies.https.html`. An HTTP popup opened from an HTTPS page had its own scripts blocked as mixed content.

## The feature is built but its preference is off

With all five preferences on, the first seven pages pass. The wake lock page finishes but fails its three assertions: the request is denied and `iframe.allow` is missing.

| Pages | Cause | Stops at | Page |
| ---: | --- | --- | --- |
| 4 | `largest_contentful_paint_enabled` (#322) | Waiting for a `largest-contentful-paint` entry | `largest-contentful-paint/element-only-when-fully-active.html`<br>`largest-contentful-paint/image-element-when-fully-active.html`<br>`largest-contentful-paint/image-removed-after-paint.html`<br>`soft-navigation-heuristics/lcp/tentative/element-only-when-fully-active.html` |
| 1 | `dom_visual_viewport_enabled` (#322) | `window.visualViewport` is undefined | `visual-viewport/viewport-resize-event-on-load-overflowing-page.html` |
| 1 | `dom_adoptedstylesheet_enabled` | The script throws because `document.adoptedStyleSheets` is undefined | `css/cssom/CSSStyleSheet-constructable-concat.html` |
| 1 | `dom_geolocation_enabled` | The frame throws on `navigator.geolocation` and never replies | `geolocation/non-secure-context-https-iframe.http.sub.html` |
| 1 | `dom_wakelock_enabled` | The frame throws on `navigator.wakeLock` and never replies | `screen-wake-lock/wakelock-enabled-by-permissions-policy.https.html` |

## Missing features, confirmed with a small page

| Pages | Cause | Stops at | Page |
| ---: | --- | --- | --- |
| 4 | `Link` headers only handle `preload`, not `modulepreload` or `prefetch` | Waiting for the resource to be requested. The `as=document` page was not probed separately | `connection-allowlist/tentative/link_header_modulepreload_allow.sub.window.html`<br>`connection-allowlist/tentative/link_header_prefetch_allow.sub.window.html`<br>`connection-allowlist/tentative/link_header_prefetch_as_document_allow.sub.window.html`<br>`preload/link-header-modulepreload.html` |
| 3 | `WebAssembly.Module` can't be cloned. `originAgentCluster` is missing too. | Posting the module throws `DataCloneError`, so no reply comes | `html/browsers/origin/origin-keyed-agent-clusters/2-iframes/parent-yes-child1-yes-subdomain-child2-yes-subdomain2.sub.https.html`<br>`html/browsers/origin/origin-keyed-agent-clusters/2-iframes/parent-yes-child1-yes-subdomain-child2-yes-subdomainport.sub.https.html`<br>`webmessaging/message-channels/messageerror-listener-gc.html` |
| 3 | An `OffscreenCanvas` made from a canvas element can't be transferred ([servo/servo#37882](https://github.com/servo/servo/issues/37882)) | `postMessage()` throws, so the worker never starts drawing | `html/canvas/offscreen/manual/text/canvas.2d.offscreen.worker.direction.html`<br>`html/canvas/offscreen/manual/text/canvas.2d.offscreen.worker.lang.html`<br>`html/canvas/offscreen/manual/text/canvas.2d.offscreen.worker.lang.inherit.html` |
| 3 | Clipboard commands. `execCommand()` has no `copy`, `cut` or `paste`, Ctrl+Shift+V does nothing, and cutting or pasting in editable content fires no input events and changes nothing | Waiting for `copy`, `paste` or `input` | `clipboard-apis/events/copy-event.html`<br>`editing/other/paste-as-plaintext-data.tentative.https.html`<br>`input-events/input-events-cut-paste.html` |
| 2 | `PerformanceEventTiming` | Waiting for an `event` entry | `event-timing/gap-keydown-keyup.html`<br>`event-timing/gap-pointerdown-pointerup.html` |
| 2 | Web Serial | The frame throws and never replies | `serial/serial-allowed-by-permissions-policy.https.sub.html`<br>`serial/serial-default-permissions-policy.https.sub.html` |
| 2 | `requestIdleCallback()` | The call throws in a frame or before the test ends | `requestidlecallback/callback-iframe-different-origin.html`<br>`css/css-tables/crashtests/atomic-item-crash.html` |
| 2 | `window.find()` | The call throws before the test ends | `css/css-masking/clip-path/clip-path-document-element-dynamic-resource-crash.html`<br>`editing/crashtests/insertimage-with-replacing-selection-in-picture-element.html` |
| 2 | `rel=compression-dictionary` | Waiting for the dictionary to be fetched | `fetch/compression-dictionary/dictionary-fetch-with-link-element-baseURL.tentative.https.html`<br>`fetch/compression-dictionary/dictionary-fetch-with-link-element-events.tentative.https.html` |
| 2 | Framesets have no box and `<frame>` never loads (#329) | Waiting for the frame, or for a click on it | `fullscreen/crashtests/frameset-crash.html`<br>`referrer-policy/generic/unsupported-elements.html` |
| 2 | `::marker` never animates | Waiting for `animationstart` or `transitionend` | `css/css-animations/animationevent-marker-pseudoelement.html`<br>`css/css-transitions/non-rendered-element-004.tentative.html` |
| 1 | `SharedArrayBuffer` | The child page throws and never replies | `html/infrastructure/safe-passing-of-structured-data/shared-array-buffers/window-failure.https.html` |
| 1 | `crossOriginIsolated` | The frame throws a `ReferenceError` and never replies | `html/document-isolation-policy/no-secure-context-https-iframe.tentative.html` |
| 1 | `execCommand('insertText')` returns false on text fields | Waiting for `textInput` | `uievents/textInput/api.html` |
| 1 | Ctrl+Home in editable content | Waiting for the scroll position to change | `css/css-scroll-anchoring/contenteditable-insert-line-at-top.tentative.html` |
| 1 | CSS animations on elements inside `<svg>` | Waiting for the animation | `web-animations/crashtests/stroke-animation-with-color-mix.html` |
| 1 | `foreignObject` has no layout | Its observer never reports an intersection | `intersection-observer/svg-overflow-clip-margin-iframe.sub.html` |
| 1 | `drawImage()` rejects an image from `computedStyleMap()` | The call throws in the load handler | `css/css-images/image-orientation/image-orientation-none-cross-origin-canvas-css-image-value.sub.html` |
| 1 | `shape-outside: url()` never fetches | Waiting for the image request. The unpatched pin fails at once because it doesn't support the property. Our patches turn it on, so the page now waits | `css/fetching/fetch-resources.https.sub.html` |
| 1 | Overlay scrollbars take no space and can't be dragged | Waiting for a scroll event after a drag | `inert/inert-scrollbar-hittest.html` |

## Bugs in Servo, confirmed with a small page

| Pages | Cause | Stops at | Page |
| ---: | --- | --- | --- |
| 3 | `window.opener` is undefined through the proxy of a cross-site window. Storage is not partitioned either, as far as I can tell, so fixing this may only turn the timeouts into failures | The popup can't reply to its opener | `IndexedDB/idb-partitioned-basic.sub.html`<br>`webstorage/localstorage-basic-partitioned.sub.html`<br>`webstorage/sessionStorage-basic-partitioned.sub.html` |
| 2 | A `BroadcastChannel` created in a shared worker delivers nothing once the window that created the worker has closed. The worker itself still answers | Waiting for the broadcast | `workers/SharedWorker-creator-gone-broadcastchannel.https.window.html?extendedLifetime=false`<br>`workers/SharedWorker-creator-gone-broadcastchannel.https.window.html?extendedLifetime=true` |
| 1 | A frame can't reach its sibling through a cross-origin parent. `parent[1]` throws. The page also needs `WebAssembly.Module` to be cloned | The frame throws `SecurityError` before posting the module | `html/browsers/origin/origin-keyed-agent-clusters/getter-special-cases/two-sandboxed-iframes.https.html` |
| 1 | `moveBefore()` starts no transition. I didn't find the cause in the code | Waiting for `transitionrun` | `dom/nodes/moveBefore/css-transition-trigger.html` |
| 1 | First contentful paint ignores content that can be scrolled to but starts outside the viewport | Waiting for the paint entry | `paint-timing/fcp-only/fcp-with-rtl.html` |
| 1 | A blob URL revoked just after a navigation starts gives its document an opaque origin | The new document can't reach its opener | `FileAPI/url/url-in-tags-revoke.window.html` |
| 1 | `onerror` on a `<body>` made by the fragment parser is not passed to the window. The specification may support Servo here | Waiting for the handler | `html/webappapis/scripting/events/onerroreventhandler.html` |
| 1 | A mouse press in a frame doesn't keep the mouse there. `mouseup` goes to the top page | Waiting for `mouseup` in the frame | `uievents/mouse/cancel-mousedown-in-subframe.html` |
| 1 | If a `blur` handler moves focus to a hidden element, nothing removes it again until the page next changes | Waiting for a second `blur` | `shadow-dom/focus/focus-shadowhost-display-none.html` |
| 1 | Moving the caret doesn't scroll a text input | Waiting for `scrollLeft` to change | `dom/events/scrolling/input-text-scroll-event-when-using-arrow-keys.html` |
| 1 | The HTTP library rejects a response whose header value has a control character | The frame gets a network error and never reports | `x-frame-options/get-decode-split.html` |
| 1 | A shared worker made from a blob URL in a cross-site popup fires neither `connect` nor `error` | Waiting for either event | `FileAPI/BlobURL/cross-partition-worker-creation.https.html` |
| 1 | A page kept for the back button keeps its IndexedDB connection open and is not discarded when another page needs to upgrade the database | Waiting for the version 2 upgrade | `IndexedDB/back-forward-cache-open-connection.window.html` |

## Test environment

`fetch/range/general.window.html` passes on the unpatched pin. Since our `mediaerror` stage, an element whose backend can't start reports `error` at once, so `progress` never fires. That follows from having no decoder. I expect it to pass with a real backend but haven't run one.

| Pages | Cause | Stops at | Page |
| ---: | --- | --- | --- |
| 3 | The build uses the dummy media backend. Audio never decodes and `currentTime` stays at 0 | Waiting for `progress` or for audio data | `fetch/range/general.window.html`<br>`webaudio/the-audio-api/the-audiobuffersourcenode-interface/audiobuffersource-multi-channels.html`<br>`webaudio/the-audio-api/the-mediastreamaudiosourcenode-interface/mediastreamaudiosourcenode-routing.html` |

## Covered by other threads

I confirmed the listed step with a small page, except for the service worker pages, and went no further.

| Pages | Cause | Stops at | Page |
| ---: | --- | --- | --- |
| 3 | History: the page is restored from the history cache, so `load` doesn't run again | Waiting for a message sent on `load` | `fetch/metadata/generated/window-history.sub.html`<br>`fetch/metadata/generated/window-history.https.sub.html`<br>`html/user-activation/iframe-traverse-to-entry-initiated-by-crossorigin-parent.html` |
| 3 | Service workers | Waiting for the worker to control a frame. On the unpatched pin these fail at once because the API is missing | `fetch/api/request/destination/fetch-destination-iframe.https.html`<br>`fetch/api/request/destination/fetch-destination-worker.https.html`<br>`fetch/security/dangling-markup/dangling-markup-mitigation-allowed-apis.https.html` |
| 3 | SVG images: no pattern, no `#svgView`, and `createImageBitmap()` rejects | Waiting for `load`, or stopped by the exception | `html/canvas/element/manual/drawing-images-to-the-canvas/createpattern_svg_image_element_view_fragment.html`<br>`html/canvas/element/manual/drawing-images-to-the-canvas/createpattern_svg_image_view_fragment.html`<br>`html/canvas/element/manual/imagebitmap/createImageBitmap-svg-resize.html` |
| 1 | History: restored from the history cache, as [already recorded](webdriver-hangs-reported-as-crashes.md). Its script also needs `crossOriginIsolated` | Waiting for a second message from the frame | `html/document-isolation-policy/data-document-history.tentative.https.html` |
| 1 | Web Locks: `navigator.locks` is missing | The call throws | `notifications/crashtests/show-and-close.https.html` |
| 1 | Popups lose their name across sites (#335) | Waiting for the second page to load in the named window | `html/browsers/windows/targeting-cross-origin-nested-browsing-contexts.html` |
| 1 | Navigation: starting one cancels fetches in progress, even when the response is a 204 | Waiting for the fetch to settle | `html/document-isolation-policy/navigate-across-policies.tentative.https.html` |
| 1 | Navigation: no `pagehide` on a new popup's first `about:blank`, and its base URL is not updated | Waiting for `pagehide` | `html/infrastructure/urls/base-url/document-base-url-window-initiator-is-not-opener.https.window.html` |
| 1 | Navigation: a popup sent to `about:srcdoc` stays same-origin | Waiting for access to the popup to throw | `html/browsers/sandboxing/sandbox-window-open-srcdoc.html` |
| 1 | Navigation: `location.reload()` in a `srcdoc` frame loads an empty document | Waiting for the frame to run again | `notifications/global-teardown-crash.html` |

## Guesses, not confirmed with a small page

| Pages | Cause | Stops at | Page |
| ---: | --- | --- | --- |
| 2 | Early Hints. I found no handling of 103 responses in `components/net` | The server holds its response until the preload arrives | `loading/early-hints/preload-finished-before-final-response.h2.window.html`<br>`loading/early-hints/preload-finished-while-receiving-final-response-body.h2.window.html` |
| 2 | No JPEG XL decoder. A small page confirms that a still `.jxl` image fires `error` | Waiting for the image's `load` | `jpegxl/animated-img-timeout.html`<br>`jpegxl/html-embed-object-iframe.html` |
| 1 | No AVIF decoder is enabled in `Cargo.toml` | Waiting for the image's `load` | `avif/animated-avif-timeout.html` |
| 1 | HSTS upgrades a third-party frame, which other browsers don't do. `load` fires but no message arrives. The pending `firstpartyhsts` fixes it | Waiting for the frame's message | `hsts/third-party-subframe-hsts-upgrade.tentative.sub.html` |
| 1 | `<a ping>` is reflected but I found no code that sends it | Waiting for the server to see the ping | `fetch/orb/tentative/ping.optional.html` |
| 1 | WebDriver treats `<input type=button>` as a field that can't be typed in. A `<button>` works | Waiting for `click` after a key press | `uievents/interface/keyboard-click-event.html` |
## Follow-ups, in order

Page counts are the most that a fix could turn into finished pages.

1. **Decide on the preferences.** Seven pages pass as soon as five features are on. #322 covers four LCP pages and `visualViewport`. Constructable stylesheets and geolocation are not in it.
2. **Handle `modulepreload` and `prefetch` in `Link` headers.** Four pages. The `<link>` element already supports both, and only `process_link_header` leaves them out.
3. **Clone `WebAssembly.Module`.** Three pages, and a fourth with `parent[1]` below. The origin-keyed pages also check `originAgentCluster`, so some assertions will still fail.
4. **Add `crossOriginIsolated`.** One page, and part of another. Returning `false` is enough until Servo can isolate a page. It is the smallest item here.
5. **Transfer an `OffscreenCanvas` that has a placeholder.** Three pages.
6. **Clipboard commands and input events.** Three pages, and probably many failed assertions in `editing` and `input-events`.
7. **Reach cross-site windows properly.** Return `opener`, and let a frame index the children of a cross-origin parent. Four pages. Three of them also expect partitioned storage.
8. **Add `requestIdleCallback()`, `window.find()` and `PerformanceEventTiming`.** Two pages each. [Done](idle-find-event-timing.md) in a parked batch.
9. **Keep a shared worker's `BroadcastChannel` working after its creator closes.** Two pages.
10. **Fetch images in `shape-outside`.** One page. Our patches turn the property on, so this gap is ours to close.
11. **Discard a cached page that blocks a database upgrade.** One page, but it can hang a real site.
12. **Check the guesses above.** Early Hints and JPEG XL cover two pages each.

## How it was run

Linux x86_64 with the dummy media backend, Servo `875075355c` and WPT `c154e12b61`. The container has no IPv6, so the WebTransport HTTP/3 server was off. The list ran with four processes, then one page at a time with console output, then on the unpatched pin.

The [saved comparison](../results/focused/danglingtarget.json.gz) covers 3,010 results from the listed pages and their neighbours. Pages passing go from 2,021 to 2,032. Twelve pages are gained and one is lost, and 25 assertions are gained and two lost. Pages that changed without a clear reason ran again on both builds:

| Page | Before | After |
| --- | --- | --- |
| `stylesheet-cssrules-serviceworker-passthrough-redirect.https.html` | Times out in 20 of 20 | Times out in 20 of 20 |
| `cross-origin-top-navigation-without-user-activation.window.html` | Finishes in 9 of 9 | Finishes in 9 of 9 |
| `prefetch-document.html` | Third assertion passes in 20 of 41 | 18 of 54 |
| `navigation-unload-same-origin-fragment.html` | Passes an assertion in 6 of 10 | 4 of 10 |
| `closed-attribute.window.html` | Finishes in 19 of 19 | Finishes in 19 of 19 |
| `dangling-markup-mitigation-allowed-apis.https.html` | Times out in 8 of 8 | Times out in 8 of 8 |

These changes are intermittent and are not credited to the entries. That includes the one lost page, which passed only in the first "before" run.

The entries were built and measured on `opaqueorigins`. They apply to the current end of the series but have not been built there. The rooting lint passes on the measured source.
