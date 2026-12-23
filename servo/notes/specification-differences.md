# Where the patches knowingly differ from specifications

Some patches do what other browsers or the WPT pages do, where a specification says something else. Each one belongs in this list, with a preference that turns it off.

The preferences are named `compat_*_enabled` and are on by default. Turn one off with `--pref compat_drag_target_enabled=false`. The checkbox “Match other browsers where they differ from specifications” on `servo:preferences` changes all of them.

## With a preference

| Stage or entry | Specification | What the patch does | Why | Preference |
|---|---|---|---|---|
| 933 `workerredirect`, 1122 `moduleserviceworker` and `workercsperror` | Service Workers: a script that is redirected, or blocked by Content Security Policy, is a network error, so `register()` rejects with a `TypeError` | Rejects with a `SecurityError` | WPT | `compat_service_worker_security_error_enabled` |
| 1162 `beaconmixed` | [Beacon](https://w3c.github.io/beacon/#sendbeacon-method): `sendBeacon()` returns true once it starts a fetch | Returns false for a beacon blocked as mixed content | Chromium, Firefox and Safari do | `compat_beacon_mixed_content_enabled` |
| 1180 `dragsession` | [HTML](https://html.spec.whatwg.org/multipage/dnd.html#drag-and-drop-processing-model): the body replaces a target that does not cancel `dragenter` | Keeps the element under the pointer as the target | The WPT pages cancel only `dragover` | `compat_drag_target_enabled` |
| `sandboxedblob` | Mixed Content: only a potentially trustworthy URL may load, and an opaque origin is not | Loads a `blob:` URL with an opaque origin, such as a worker of a sandboxed page | WPT | `compat_opaque_blob_enabled` |
| `authentry` | Fetch: makes an authentication entry whatever the response is | Forgets credentials that the server answers with a 401 | Sending them again would only fail again | `compat_forget_refused_credentials_enabled` |
| `clickthrough` | [HTML](https://html.spec.whatwg.org/multipage/links.html), [DOM](https://dom.spec.whatwg.org/#concept-event-dispatch): a click activates one element at most | A control that has nothing to do passes the click to a link around it | Other browsers do ([whatwg/html#10032](https://github.com/whatwg/html/issues/10032)) | `compat_click_through_enabled` |
| `disabledmouseevents` | [HTML](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#enabling-and-disabling-form-controls:-the-disabled-attribute): a disabled control only blocks `click` | Blocks `mousedown`, `mouseup` and `dblclick` too | Other browsers and WPT | `compat_disabled_control_mouse_events_enabled` |
| `removedsrc` | [HTML](https://html.spec.whatwg.org/multipage/images.html#update-the-image-data): a queued task empties `currentSrc` | Empties it as soon as the last source attribute is gone | Other browsers do | `compat_empty_current_src_enabled` |
| `formplannedtarget` | [HTML](https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#plan-to-navigate): a form keeps one planned navigation | Calls to `submit()` with different targets all navigate | Other browsers and WPT | `compat_form_submit_targets_enabled` |
| `nullimageerror` | [HTML](https://html.spec.whatwg.org/multipage/images.html#update-the-image-data): an image without a usable source fires `error` if it has `src` or uses `srcset` or `picture` | Fires it only if there is a `src` | Other browsers and WPT | `compat_image_source_error_enabled` |
| `labelfocus` | [HTML](https://html.spec.whatwg.org/multipage/interaction.html#dom-focus): `focus()` on a label that is not focusable does nothing | Focuses the labeled control | Other browsers do | `compat_label_focus_enabled` |
| `inputoptional` | [HTML](https://html.spec.whatwg.org/multipage/semantics-other.html#selector-optional): `:optional` leaves out inputs to which `required` does not apply | Matches them | Other browsers do | `compat_optional_inputs_enabled` |
| `radiochecked` | [HTML](https://html.spec.whatwg.org/multipage/input.html#radio-button-state-(type=radio)): a click on a checked radio button fires `input` and `change` | Fires neither | Other browsers do | `compat_radio_reactivation_enabled` |
| `remotelocation` | [HTML](https://html.spec.whatwg.org/multipage/document-sequences.html#allowed-to-navigate): a sandboxed document can navigate an ancestor that is not top-level | Throws a `SecurityError`, if the ancestor is in another event loop | Other browsers and WPT | `compat_sandboxed_parent_navigation_enabled` |

`compatprefs` adds the beacon and drag preferences. On 279 drag and beacon pages, the defaults change no page result: 249 pass before and after. With both off, 80 of those stop passing, 76 of them drag pages.

`compatworkers`, which has not landed, adds the other three. On 991 service worker, login and policy pages at stage 1210, the defaults only change pages that differ between runs of the same build ([results](../pending/compatworkers/focused.json.gz)). With all three off, three pages stop passing: `registration-security-error.https.html`, which needs the `SecurityError`, and `sandboxed-iframe-fetch-event.https.html` and `worker-in-sandboxed-iframe-by-csp-fetch-event.https.html`, which need the `blob:` URLs. The Content Security Policy pages ask for a `SecurityError` too, but finish before they check it. No page there depends on forgetting refused credentials, which has unit tests.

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

Missing features and simplifications are not listed here. They stay in the notes of their own patches, such as [drag and drop](drag-and-drop.md#differences-from-the-specification). [What service workers intercept](service-worker-interception.md#where-the-patches-differ-from-the-specifications) has the differences of patches that have not landed.
