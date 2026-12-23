# Where the patches knowingly differ from specifications

Some patches do what other browsers or the WPT pages do, where a specification says something else. Each one belongs in this list, with a preference that turns it off.

The preferences are named `compat_*_enabled` and are on by default. Turn one off with `--pref compat_drag_target_enabled=false`. The checkbox “Match other browsers where they differ from specifications” on `servo:preferences` changes all of them.

## With a preference

| Stage or entry | Specification | What the patch does | Why | Preference |
|---|---|---|---|---|
| 988 `flexmincontent` | [Flexbox](https://drafts.csswg.org/css-flexbox-1/#intrinsic-main-sizes): add up the items’ min-content contributions, or use an ideal algorithm that is not web compatible. An item that can’t shrink contributes at least its flex base size | Adds up the contributions, but lets such an item contribute less than a flex basis that comes from its content | WPT expects it, and Blink does it | `compat_flex_min_content_enabled` |
| 1066 `workerpreloadstate` | [Service Workers](https://w3c.github.io/ServiceWorker/#navigation-preload-manager-setheadervalue): trim a navigation preload header value, then validate it | Validates it first, so a leading or trailing newline is an error | Other browsers and WPT | `compat_navigation_preload_header_enabled` |
| 1110 `workergonepostmessage` | [Service Workers](https://w3c.github.io/ServiceWorker/#service-worker-postmessage-options): has no check for a removed frame | `ServiceWorker.postMessage()` throws an `InvalidStateError` there | Other browsers and WPT | `compat_service_worker_removed_frame_enabled` |
| 1113 `workermessagesource` | [Service Workers](https://w3c.github.io/ServiceWorker/#service-worker-postmessage-options): the incumbent global is the source of a message | Names the client that the `ServiceWorker` object belongs to | Other browsers and WPT | `compat_service_worker_message_source_enabled` |
| 1115 `webtransport` | [WebTransport](https://w3c.github.io/webtransport/#webtransport-constructor): parse the URL against the page’s base URL | Rejects a relative URL | Other browsers and WPT | `compat_webtransport_absolute_url_enabled` |
| 1162 `beaconmixed` | [Beacon](https://w3c.github.io/beacon/#sendbeacon-method): `sendBeacon()` returns true once it starts a fetch | Returns false for a beacon blocked as mixed content | Chromium, Firefox and Safari do | `compat_beacon_mixed_content_enabled` |
| 1180 `dragsession` | [HTML](https://html.spec.whatwg.org/multipage/dnd.html#drag-and-drop-processing-model): the body replaces a target that does not cancel `dragenter` | Keeps the element under the pointer as the target | The WPT pages cancel only `dragover` | `compat_drag_target_enabled` |

`compatprefs` adds both preferences. On 279 drag and beacon pages, the defaults change no page result: 249 pass before and after. With both off, 80 of those stop passing, 76 of them drag pages.

`compatserviceworkers`, `compatwebtransport` and `compatflexbox` add the others. With each one off, only its own lines change on [a local page](../bench/compat-preferences.html). Chromium 159 gives the same results as the defaults there. The WPT comparison is still to come.

## Without a preference yet

| Stage | Specification | What the patch does | Why |
|---|---|---|---|
| 1185 `servertiming` | Server Timing: any text up to the next separator is a name or value | Accepts only an HTTP token or a complete quoted string | Other browsers do |

This list comes from the comments in the patches. A patch that differs without saying so is not in it. The reasons are the patch authors’ own and were not checked again.

Missing features and simplifications are not listed here. They stay in the notes of their own patches, such as [drag and drop](drag-and-drop.md#differences-from-the-specification). [What service workers intercept](service-worker-interception.md#where-the-patches-differ-from-the-specifications) has the differences of patches that have not landed.
