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
| `styleerrorevent` | HTML: a `<style>` element whose contents a policy blocks gets no event | Fires `error` at it | Other browsers and WPT | `compat_style_error_event_enabled` |
| `javascripturltarget` | [CSP](https://www.w3.org/TR/CSP/#should-block-navigation-request): only the policies of the document that started the navigation apply to a `javascript:` URL | Also checks the policies of the document it runs in | Chrome and Safari do, and WPT tests it. See [whatwg/html#4651](https://github.com/whatwg/html/issues/4651) | `compat_javascript_url_target_policy_enabled` |
| `prefetchpolicy` | [CSP](https://www.w3.org/TR/CSP/#does-resource-hint-violate-policy): the source list of `default-src` cannot allow a prefetch | Lets it | `default-src 'self'` would otherwise block every prefetch. WPT expects otherwise | `compat_prefetch_default_src_enabled` |

`compatcsp` adds the preferences for `styleerrorevent`, `javascripturltarget` and `prefetchpolicy`. Turning them off was checked with small pages, not with WPT. `compatprefs` adds the beacon and drag preferences. On 279 drag and beacon pages, the defaults change no page result: 249 pass before and after. With both off, 80 of those stop passing, 76 of them drag pages.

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
