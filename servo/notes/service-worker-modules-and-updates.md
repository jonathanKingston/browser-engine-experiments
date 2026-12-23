# Service worker modules and updates

Stages 1122–1125 run module service workers as modules, compare imported scripts during an update, update a worker after a navigation, and treat a response body that breaks off as a network error. They build on the [Clients API stages](service-worker-clients.md). The patches come from [#295](https://github.com/jonathanKingston/browser-engine-experiments/pull/295).

## Comparison

Two release builds ran 4,264 pages on Linux x86_64 with four processes: service workers, workers, module scripts, Fetch, XHR, streams, messaging and window controls. Both were built on stage 1077, before stages 1078–1121 landed, so the saved pair records its original source trees. The second build also had a blank line in `components/net/service_workers.rs` that the patch no longer adds.

| Build | Pages passing | Assertions passing | Timeouts |
|---|---:|---:|---:|
| `controlledprefetch` | 3,409 | 34,193 | 97 |
| `brokenbody` ([pair](../results/focused/brokenbody.json.gz)) | 3,443 | 34,281 | 96 |

37 pages are gained and three are lost. All 28 pages that the patches claim went from failing to passing.

Every page that got worse ran three more times on each build, with a new browser every time. None is worse there:

* **`fetch-event.https.html`** loses 22 assertions when `fetch-cors-exposed-header-names.https.html` runs before it in the same browser. That test never unregisters its worker, which goes on controlling `resources/simple.html`. The two together fail the same way on stages 1058 and 1077.
* **`string-compilation-base-url-inline-classic.html`**, **`huge-fetch.any.worker.html`** and **`cross-realm-read.html`** pass every time on both builds. The last two also failed at random in the full runs for the [stream and preload stages](service-worker-streams-and-preload.md).
* **`sandboxed-iframe-fetch-event.https.html`** passes 11 of 29 assertions and times out on both.
* **`static-router-mutiple-conditions.https.html`** now times out with one assertion passing, instead of finishing with none. Its module worker could not register before.

Every gained page also ran three more times on each build, with a new browser every time, and 35 of the 37 gains repeat every time. The other two, `stale-css.html` and `xhr/send-redirect.htm`, are flaky on both builds.

## Still missing

* The update check for workers older than a day (`update-after-oneday`).
* One assertion in `update-import-scripts`. It expects a failed import during the check to be remembered. An earlier version of this note said that the specification fetches it again, which was wrong. [`workerimportfailed`](service-worker-lifecycle.md#updates-routes-and-clearing-data) remembers it.
