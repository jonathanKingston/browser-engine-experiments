# Where the patches knowingly differ from specifications

Some patches do what other browsers or the WPT pages do, where a specification says something else. Each one belongs in this list, with a preference that turns it off.

Most of the preferences are named `compat_*_enabled` and are on by default. Turn one off with `--pref compat_drag_target_enabled=false`. The checkbox “Match other browsers where they differ from specifications” on `servo:preferences` changes all of those. A difference inside a new feature can use the preference of that feature instead, which turns off all of it.

## With a preference

| Stage or entry | Specification | What the patch does | Why | Preference |
|---|---|---|---|---|
| 933 `workerredirect`, 1122 `moduleserviceworker` and `workercsperror` | Service Workers: a script that is redirected, or blocked by Content Security Policy, is a network error, so `register()` rejects with a `TypeError` | Rejects with a `SecurityError` | WPT | `compat_service_worker_security_error_enabled` |
| 1162 `beaconmixed` | [Beacon](https://w3c.github.io/beacon/#sendbeacon-method): `sendBeacon()` returns true once it starts a fetch | Returns false for a beacon blocked as mixed content | Chromium, Firefox and Safari do | `compat_beacon_mixed_content_enabled` |
| 1180 `dragsession` | [HTML](https://html.spec.whatwg.org/multipage/dnd.html#drag-and-drop-processing-model): the body replaces a target that does not cancel `dragenter` | Keeps the element under the pointer as the target | The WPT pages cancel only `dragover` | `compat_drag_target_enabled` |
| `scrolltimelines`, pending | [Web Animations 2](https://drafts.csswg.org/web-animations-2/#play-an-animation): playing stops while the hold time is unresolved | Skips that step for scroll and view timelines | The animation would never get its start time | `layout_css_scroll_driven_animations_enabled` |
| `scrolltimelines`, pending | [Scroll-driven Animations](https://drafts.csswg.org/scroll-animations-1/#viewtimeline-interface): a view timeline is inactive if its container does not overflow | Keeps it active | WPT needs it, and the formula for its progress has no such condition | `layout_css_scroll_driven_animations_enabled` |
| `scrolltimelines`, pending | [Web Animations 2](https://drafts.csswg.org/web-animations-2/): no exception found for infinite iterations | `updateTiming({iterations: Infinity})` throws a `TypeError` with a scroll or view timeline | WPT | `layout_css_scroll_driven_animations_enabled` |
| `textfragments`, pending | [Text fragments](https://wicg.github.io/scroll-to-text-fragment/#restricting-the-text-fragment): a text directive needs user activation and a top-level page, also in a document that is already loaded | Lets a script use one in a loaded document of its own origin without either, and refuses other origins | Chromium and Firefox do not need user activation there, and WPT pages rely on both | `compat_text_fragment_same_document_enabled` |
| `textfragments`, pending | [Text fragments](https://wicg.github.io/scroll-to-text-fragment/#parse-a-text-directive): a `-` inside a term makes the directive invalid | Accepts it | WebKit does, and WPT has a term with one. Chromium rejects it | `compat_text_fragment_hyphen_enabled` |
| `textfragments`, pending | [Text fragments](https://wicg.github.io/scroll-to-text-fragment/#navigating-to-text-fragment): open the hidden ancestors of the first element that contains the whole match | Opens those of the start of the match | Chromium and Firefox do. The draft lists this as an open issue | `compat_text_fragment_reveal_enabled` |
| `scrollcb`, pending | [Anchor Positioning](https://drafts.csswg.org/css-anchor-position-1/#fallback-apply): without `position-area`, options have to fit the containing block that scrolls with the content | Options have to fit the part of the scroll container that is in view | WPT | `layout_css_anchor_positioning_enabled` |
| `offsetcontainer`, pending | [CSSOM View](https://drafts.csswg.org/cssom-view/#dom-htmlelement-offsetparent): `offsetParent` is only null for some boxes, such as `position: fixed` ones | Also returns null for every element in the top layer | Chrome and Safari pass `anchor-in-popover.html`, which needs it | `compat_top_layer_offset_parent_enabled` |
| `zerowidthfloat`, pending | [CSS 2](https://drafts.csswg.org/css2/#float-position): lines, and floats on the same side, start past the edge of an earlier float, even one without any width | Ignores such a float, unless another float is next to the same content | Chromium does in the 12 cases compared, and WPT needs it | `compat_zero_width_floats_enabled` |
| `bulletspacing`, pending | [CSS Lists](https://drafts.csswg.org/css-lists-3/#marker-properties): `letter-spacing` and `word-spacing` take effect on the text of a marker | Ignores both for bullets such as `disc` | Other browsers draw bullets as graphics, which [CSS Counter Styles](https://drafts.csswg.org/css-counter-styles-3/#simple-symbolic) allows | `compat_bullet_spacing_enabled` |
| `sandboxedblob` | Mixed Content: only a potentially trustworthy URL may load, and an opaque origin is not | Loads a `blob:` URL with an opaque origin, such as a worker of a sandboxed page | WPT | `compat_opaque_blob_enabled` |
| `authentry` | Fetch: makes an authentication entry whatever the response is | Forgets credentials that the server answers with a 401 | Sending them again would only fail again | `compat_forget_refused_credentials_enabled` |

`compatprefs` adds the beacon and drag preferences. On 279 drag and beacon pages, the defaults change no page result: 249 pass before and after. With both off, 80 of those stop passing, 76 of them drag pages.

`compatworkers`, which has not landed, adds three more. On 991 service worker, login and policy pages at stage 1210, the defaults only change pages that differ between runs of the same build ([results](../pending/compatworkers/focused.json.gz)). With all three off, three pages stop passing: `registration-security-error.https.html`, which needs the `SecurityError`, and `sandboxed-iframe-fetch-event.https.html` and `worker-in-sandboxed-iframe-by-csp-fetch-event.https.html`, which need the `blob:` URLs. The Content Security Policy pages ask for a `SecurityError` too, but finish before they check it. No page there depends on forgetting refused credentials, which has unit tests.

`textfragments` adds the three `compat_text_fragment_*` preferences. On its 46 pages, 21 assertions stop passing with all three off.

## Without a preference yet

| Stage | Specification | What the patch does | Why |
|---|---|---|---|
| 988 `flexmincontent` | Flexbox: its own algorithm for the min-content size of a single-line container | Adds up the items’ min-content contributions | Blink, Gecko and WebKit do, and the specified one breaks pages |
| 1066 `workerpreloadstate` | Service Workers: trim a navigation preload header value, then validate it | Validates it first, so a leading or trailing newline is an error | Other browsers and WPT |
| 1110 `workergonepostmessage` | Service Workers: has no check for a removed frame | `ServiceWorker.postMessage()` throws an `InvalidStateError` there | Other browsers do |
| 1113 `workermessagesource` | Service Workers: the caller’s global is the source of a message | Names the client that the `ServiceWorker` object belongs to | Other browsers do |
| 1115 `webtransport` | WebTransport: parse the URL against the page’s base URL | Rejects a relative URL | Other browsers and WPT |
| 1185 `servertiming` | Server Timing: any text up to the next separator is a name or value | Accepts only an HTTP token or a complete quoted string | Other browsers do |

This list comes from the comments in the patches. A patch that differs without saying so is not in it. The reasons are the patch authors’ own and were not checked again.

Missing features and simplifications are not listed here. They stay in the notes of their own patches, such as [drag and drop](drag-and-drop.md#differences-from-the-specification). [What service workers intercept](service-worker-interception.md#where-the-patches-differ-from-the-specifications) has the differences of patches that have not landed.
