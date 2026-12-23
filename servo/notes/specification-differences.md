# Where the patches knowingly differ from specifications

Some patches do what other browsers or the WPT pages do, where a specification says something else. Each one belongs in this list, with a preference that turns it off.

The preferences are named `compat_*_enabled` and are on by default. Turn one off with `--pref compat_drag_target_enabled=false`. The checkbox “Match other browsers where they differ from specifications” on `servo:preferences` changes all of them.

## With a preference

| Stage or entry | Specification | What the patch does | Why | Preference |
|---|---|---|---|---|
| 933 `workerredirect`, 1122 `moduleserviceworker` and `workercsperror` | Service Workers: a script that is redirected, or blocked by Content Security Policy, is a network error, so `register()` rejects with a `TypeError` | Rejects with a `SecurityError` | WPT | `compat_service_worker_security_error_enabled` |
| 1162 `beaconmixed` | [Beacon](https://w3c.github.io/beacon/#sendbeacon-method): `sendBeacon()` returns true once it starts a fetch | Returns false for a beacon blocked as mixed content | Chromium, Firefox and Safari do | `compat_beacon_mixed_content_enabled` |
| 1180 `dragsession` | [HTML](https://html.spec.whatwg.org/multipage/dnd.html#drag-and-drop-processing-model): the body replaces a target that does not cancel `dragenter` | Keeps the element under the pointer as the target | The WPT pages cancel only `dragover` | `compat_drag_target_enabled` |
| 1185 `servertiming` | [Server Timing](https://w3c.github.io/server-timing/#parse-a-server-timing-header-field): any text up to the next separator is a name or value | Accepts only an HTTP token or a complete quoted string, matches parameter names in any case, and rejects a duration with other text after it | WPT expects it, and Chromium 159 does it apart from the cases below | `compat_server_timing_enabled` |
| `sandboxedblob` | Mixed Content: only a potentially trustworthy URL may load, and an opaque origin is not | Loads a `blob:` URL with an opaque origin, such as a worker of a sandboxed page | WPT | `compat_opaque_blob_enabled` |
| `authentry` | Fetch: makes an authentication entry whatever the response is | Forgets credentials that the server answers with a 401 | Sending them again would only fail again | `compat_forget_refused_credentials_enabled` |

`compatprefs` adds the beacon and drag preferences. On 279 drag and beacon pages, the defaults change no page result: 249 pass before and after. With both off, 80 of those stop passing, 76 of them drag pages.

`compatworkers`, which has not landed, adds the other three. On 991 service worker, login and policy pages at stage 1210, the defaults only change pages that differ between runs of the same build ([results](../pending/compatworkers/focused.json.gz)). With all three off, three pages stop passing: `registration-security-error.https.html`, which needs the `SecurityError`, and `sandboxed-iframe-fetch-event.https.html` and `worker-in-sandboxed-iframe-by-csp-fetch-event.https.html`, which need the `blob:` URLs. The Content Security Policy pages ask for a `SecurityError` too, but finish before they check it. No page there depends on forgetting refused credentials, which has unit tests.

`compatservertiming` adds the one for `Server-Timing`. On [188 resource and server timing pages](../pending/compatservertiming/focused.json.gz), the default changes no result: 83 pass before and after. [With it off](../results/controls/compatservertiming-off.json.gz), only `server_timing_header-parsing` changes. It loses 36 assertions, because WPT expects the token rules there. On 428 fixed and random headers, turning it off gave the same results as a separate copy of the specified steps, while the default differed on 323.

The specified steps never store a parameter’s value, although `duration` and `description` read it. The patch stores it. They also stay at the `=` after an empty or repeated name, so the next name starts there: `a;dur=1;dur=2;desc=x` has no description.

Of the 27 fixed headers, Chromium 159 differs from the default on five. It reads `dur=+2` as 2 and `dur=1.` as 1, where Servo gives 0, and reads `dur=1e999` as infinity. It also ignores parameters after an empty one, as in `a;;dur=1` and `a;=x;dur=1`. The preference does not change these defaults. Firefox and Safari were not run.

## Without a preference yet

| Stage | Specification | What the patch does | Why |
|---|---|---|---|
| 988 `flexmincontent` | Flexbox: its own algorithm for the min-content size of a single-line container | Adds up the items’ min-content contributions | Blink, Gecko and WebKit do, and the specified one breaks pages |
| 1066 `workerpreloadstate` | Service Workers: trim a navigation preload header value, then validate it | Validates it first, so a leading or trailing newline is an error | Other browsers and WPT |
| 1110 `workergonepostmessage` | Service Workers: has no check for a removed frame | `ServiceWorker.postMessage()` throws an `InvalidStateError` there | Other browsers do |
| 1113 `workermessagesource` | Service Workers: the caller’s global is the source of a message | Names the client that the `ServiceWorker` object belongs to | Other browsers do |
| 1115 `webtransport` | WebTransport: parse the URL against the page’s base URL | Rejects a relative URL | Other browsers and WPT |

This list comes from the comments in the patches. A patch that differs without saying so is not in it. The reasons are the patch authors’ own and were not checked again.

Missing features and simplifications are not listed here. They stay in the notes of their own patches, such as [drag and drop](drag-and-drop.md#differences-from-the-specification). [What service workers intercept](service-worker-interception.md#where-the-patches-differ-from-the-specifications) has the differences of patches that have not landed.
