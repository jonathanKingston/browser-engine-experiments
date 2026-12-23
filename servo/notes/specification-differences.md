# Where the patches knowingly differ from specifications

Some patches do what other browsers or the WPT pages do, where a specification says something else. Each one belongs in this list, with a preference that turns it off.

Most of the preferences are named `compat_*_enabled` and are on by default. Turn one off with `--pref compat_drag_target_enabled=false`. The checkbox “Match other browsers where they differ from specifications” on `servo:preferences` changes all of those. A difference inside a new feature can use the preference of that feature instead, which turns off all of it.

## With a preference

| Stage or entry | Specification | What the patch does | Why | Preference |
|---|---|---|---|---|
| 933 `workerredirect`, 1122 `moduleserviceworker` and 1241 `workercsperror` | Service Workers: a script that is redirected, or blocked by Content Security Policy, is a network error, so `register()` rejects with a `TypeError` | Rejects with a `SecurityError` | WPT | `compat_service_worker_security_error_enabled` |
| 1162 `beaconmixed` | [Beacon](https://w3c.github.io/beacon/#sendbeacon-method): `sendBeacon()` returns true once it starts a fetch | Returns false for a beacon blocked as mixed content | Chromium, Firefox and Safari do | `compat_beacon_mixed_content_enabled` |
| 1180 `dragsession` | [HTML](https://html.spec.whatwg.org/multipage/dnd.html#drag-and-drop-processing-model): the body replaces a target that does not cancel `dragenter` | Keeps the element under the pointer as the target | The WPT pages cancel only `dragover` | `compat_drag_target_enabled` |
| 1217 `scrolltimelines` | [Web Animations 2](https://drafts.csswg.org/web-animations-2/#play-an-animation): playing stops while the hold time is unresolved | Skips that step for scroll and view timelines | The animation would never get its start time | `layout_css_scroll_driven_animations_enabled` |
| 1217 `scrolltimelines` | [Scroll-driven Animations](https://drafts.csswg.org/scroll-animations-1/#viewtimeline-interface): a view timeline is inactive if its container does not overflow | Keeps it active | WPT needs it, and the formula for its progress has no such condition | `layout_css_scroll_driven_animations_enabled` |
| 1217 `scrolltimelines` | [Web Animations 2](https://drafts.csswg.org/web-animations-2/): no exception found for infinite iterations | `updateTiming({iterations: Infinity})` throws a `TypeError` with a scroll or view timeline | WPT | `layout_css_scroll_driven_animations_enabled` |
| 1228 `textfragments` | [Text fragments](https://wicg.github.io/scroll-to-text-fragment/#restricting-the-text-fragment): a text directive needs user activation and a top-level page, also in a document that is already loaded | Lets a script use one in a loaded document of its own origin without either, and refuses other origins | Chromium and Firefox do not need user activation there, and WPT pages rely on both | `compat_text_fragment_same_document_enabled` |
| 1228 `textfragments` | [Text fragments](https://wicg.github.io/scroll-to-text-fragment/#parse-a-text-directive): a `-` inside a term makes the directive invalid | Accepts it | WebKit does, and WPT has a term with one. Chromium rejects it | `compat_text_fragment_hyphen_enabled` |
| 1228 `textfragments` | [Text fragments](https://wicg.github.io/scroll-to-text-fragment/#navigating-to-text-fragment): open the hidden ancestors of the first element that contains the whole match | Opens those of the start of the match | Chromium and Firefox do. The draft lists this as an open issue | `compat_text_fragment_reveal_enabled` |
| 1243 `sandboxedblob` | Mixed Content: only a potentially trustworthy URL may load, and an opaque origin is not | Loads a `blob:` URL with an opaque origin, such as a worker of a sandboxed page | WPT | `compat_opaque_blob_enabled` |
| 1240 `authentry` | Fetch: makes an authentication entry whatever the response is | Forgets credentials that the server answers with a 401 | Sending them again would only fail again | `compat_forget_refused_credentials_enabled` |
| 1249 `execcopycut` | [Clipboard API](https://w3c.github.io/clipboard-apis/#copy-action): the copy action always returns true | `execCommand('copy')` returns false when nothing is selected and no listener supplied data. `queryCommandEnabled('copy')` returns false when nothing is selected | The WPT pages expect it | `compat_empty_copy_enabled` |
| 1258 `barprop` | [HTML](https://html.spec.whatwg.org/multipage/nav-history-apis.html#dom-barprop-visible): `BarProp.visible` is true for a window without a browsing context | Returns false once the frame of the window is removed | WPT, and Chrome and Safari pass its page | `compat_window_bars_enabled` |
| 1258 `barprop` | [HTML](https://html.spec.whatwg.org/multipage/nav-history-apis.html#window-open-steps): `popup` also makes a window opened with `noopener` or `noreferrer` a popup | A window without an opener is never a popup | WPT, and Chrome and Safari pass its page | `compat_window_bars_enabled` |
| 1260 `blankpagehide` | [HTML](https://html.spec.whatwg.org/multipage/document-sequences.html#creating-a-new-browsing-context): an initial `about:blank` document is never marked as showing, so it fires no `pagehide` | Fires `pagehide` and `visibilitychange` when it unloads | WPT expects both when a blank popup closes | `compat_blank_document_pagehide_enabled` |
| 1259 `frameunload` | HTML: removing a frame destroys its documents without unload events | Fires `pagehide`, `visibilitychange` and `unload` [just after the removal](removed-frame-unload.md#timing) | Chrome, Firefox and Safari fire them, but during the removal. WPT also has a page that forbids running script during it | `compat_removed_frame_unload_enabled` |
| 1267 `styleerrorevent` | HTML: a `<style>` element whose contents a policy blocks gets no event | Fires `error` at it | Other browsers and WPT | `compat_style_error_event_enabled` |
| 1274 `javascripturltarget` | [CSP](https://www.w3.org/TR/CSP/#should-block-navigation-request): only the policies of the document that started the navigation apply to a `javascript:` URL | Also checks the policies of the document it runs in | Chrome and Safari do, and WPT tests it. See [whatwg/html#4651](https://github.com/whatwg/html/issues/4651) | `compat_javascript_url_target_policy_enabled` |
| 1266 `prefetchpolicy` | [CSP](https://www.w3.org/TR/CSP/#does-resource-hint-violate-policy): the source list of `default-src` cannot allow a prefetch | Lets it | `default-src 'self'` would otherwise block every prefetch. WPT expects otherwise | `compat_prefetch_default_src_enabled` |
| 1283 `streamloaddelay` | [HTML](https://html.spec.whatwg.org/multipage/media.html#media-element-load-algorithm): a media element delays the load event until it has data | Fires the load event without waiting for a media stream | A stream may never have data, and then the event never fires. The patch author says that other browsers do not wait | `compat_media_stream_load_event_enabled` |
| `clickthrough` | [HTML](https://html.spec.whatwg.org/multipage/links.html), [DOM](https://dom.spec.whatwg.org/#concept-event-dispatch): a click activates one element at most | A control that has nothing to do passes the click to a link around it | Other browsers do ([whatwg/html#10032](https://github.com/whatwg/html/issues/10032)) | `compat_click_through_enabled` |
| `disabledmouseevents` | [HTML](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#enabling-and-disabling-form-controls:-the-disabled-attribute): a disabled control only blocks `click` | Blocks `mousedown`, `mouseup` and `dblclick` too | Other browsers and WPT | `compat_disabled_control_mouse_events_enabled` |
| `removedsrc` | [HTML](https://html.spec.whatwg.org/multipage/images.html#update-the-image-data): a queued task empties `currentSrc` | Empties it as soon as the last source attribute is gone | Other browsers do | `compat_empty_current_src_enabled` |
| `formplannedtarget` | [HTML](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#plan-to-navigate): a form keeps one planned navigation | Calls to `submit()` with different targets all navigate | Other browsers and WPT | `compat_form_submit_targets_enabled` |
| `nullimageerror` | [HTML](https://html.spec.whatwg.org/multipage/images.html#update-the-image-data): an image without a usable source fires `error` if it has `src` or uses `srcset` or `picture` | Fires it only if there is a `src` | Other browsers and WPT | `compat_image_source_error_enabled` |
| `labelfocus` | [HTML](https://html.spec.whatwg.org/multipage/interaction.html#dom-focus): `focus()` on a label that is not focusable does nothing | Focuses the labeled control | Other browsers do | `compat_label_focus_enabled` |
| `inputoptional` | [HTML](https://html.spec.whatwg.org/multipage/semantics-other.html#selector-optional): `:optional` leaves out inputs to which `required` does not apply | Matches them | Other browsers do | `compat_optional_inputs_enabled` |
| `radiochecked` | [HTML](https://html.spec.whatwg.org/multipage/input.html#radio-button-state-(type=radio)): a click on a checked radio button fires `input` and `change` | Fires neither | Other browsers do | `compat_radio_reactivation_enabled` |
| `remotelocation` | [HTML](https://html.spec.whatwg.org/multipage/document-sequences.html#allowed-to-navigate): a sandboxed document can navigate an ancestor that is not top-level | Throws a `SecurityError`, if the ancestor is in another event loop | Other browsers and WPT | `compat_sandboxed_parent_navigation_enabled` |

`compatcsp` adds the preferences for `styleerrorevent`, `javascripturltarget` and `prefetchpolicy`. Turning them off was checked with small pages, not with WPT. `compatprefs` adds the beacon and drag preferences. On 279 drag and beacon pages, the defaults change no page result: 249 pass before and after. With both off, 80 of those stop passing, 76 of them drag pages.

`textfragments` adds three. On its 46 pages, 21 assertions stop passing with all three off.

`compatworkers` adds the service worker, `blob:` and credential ones. On 991 service worker, login and policy pages at stage 1210, the defaults only change pages that differ between runs of the same build ([results](../results/focused/compatworkers.json.gz)). With all three off, three pages stop passing: `registration-security-error.https.html`, which needs the `SecurityError`, and `sandboxed-iframe-fetch-event.https.html` and `worker-in-sandboxed-iframe-by-csp-fetch-event.https.html`, which need the `blob:` URLs. The Content Security Policy pages ask for a `SecurityError` too, but finish before they check it. No page there depends on forgetting refused credentials, which has unit tests.

`blankpagehide` and `frameunload` add their own, tested both ways in [removed frames](removed-frame-unload.md#turning-the-events-off).

Nine `html/semantics` entries, from `clickthrough` to `remotelocation` in the table, add their own preferences. Each was turned off and stops passing at least one page that way.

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

Missing features and simplifications are not listed here. They stay in the notes of their own patches, such as [drag and drop](drag-and-drop.md#differences-from-the-specification). [What service workers intercept](service-worker-interception.md#where-the-patches-differ-from-the-specifications) describes those of `workercsperror`, `sandboxedblob` and `authentry` in more detail.
