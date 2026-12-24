# Service worker lifecycle

Stages 920–936 add the service worker lifecycle on top of `serviceworkers`. They also fix the three assertions that stage 919 lost. The patches come from [#284](https://github.com/jonathanKingston/browser-engine-experiments/pull/284).

## Losses from stage 919

| Case | Stage 919 | Stage 936 | Fixed by |
|---|---|---|---|
| `register-closed-window.https.html` | Timeout | Pass | `workerclosedwindow` |
| `http-to-https-redirect-and-register.https.html`, second assertion | Not run | Pass | `workerrefused` |
| Stopping 20 workers during a callback | Crash in 3 of 3 runs | No crash in 3 runs | `workerstopped` |

The first assertion of the redirect page still fails, as it did before stage 919.

The third loss was a crash on `trusted-types/ServiceWorkerContainer-register.https.html`. That page is intermittent and passed on both builds here, so the table uses a separate page. It starts this worker and terminates it when the message arrives, 20 times. Stage 919 fails the assertion `JS_IsExceptionPending(cx)`.

```js
const p = trustedTypes.createPolicy("p", {createScriptURL: () => { postMessage("in"); for (;;); }});
p.createScriptURL("x");
```

## Comparison

The [saved pair](../results/focused/workerimports.json.gz) covers the 1,587 pages used for stage 919, on Linux x86_64 release builds with four processes. Passes rose from 825 to 903 and no page was lost. It gained 530 assertions and lost ten. Timeouts fell from 150 to 97. Neither build crashed.

The 28 pages with a lost assertion or a new timeout or error ran twice more on each build ([first](../results/batches/serviceworkers-workerimports-control-1.json.gz), [second](../results/batches/serviceworkers-workerimports-control-2.json.gz)). The same ten assertions were lost each time.

* `decode-utf8.any.serviceworker.html` lost five. Its script needs shared memory, which is missing. A script that fails to evaluate now makes `register()` reject, so no test in it is reported.
* The JSON module, text module and `static-router-subresource.https.html` pages lost one each, because `register()` now rejects there too.
* `opaque-script.https.html` lost two. Its worker stores scripts with `Cache.put()`, which is missing. Before, the worker became active although its install event had failed, and the frame loaded the scripts from the network. Now a failed install makes the worker redundant. The `Cache` patches in #284 add the method.

Fifteen pages that already failed now time out instead, and eight that timed out now end in an error. None of them lost an assertion. One of the timeouts, `fetch-event-within-sw.https.html`, did not repeat.

Only stages 919 and 936 were built. The stages between them were not compiled one by one on this base.

## Updates, routes and clearing data

The entries `workerexposure`, `workerimportfailed`, `urlpatterncase`, `clearsitedata` and `xhruploadworker` fix gaps that were left in this area. On wpt.fyi, Chrome and Firefox both pass only one page listed here, `update-recovery`, so the patches follow the specifications where they can.

Two release builds ran 1,375 pages on Linux x86_64 with four processes: service workers, workers, XHR, the File API, `Clear-Site-Data`, URLs and URL patterns. The unpatched build passes 1,169 pages and 23,642 assertions, the patched one 1,177 and 23,663. No page or assertion is lost, and neither build crashes. The [saved pair](https://github.com/jonathanKingston/browser-engine-experiments/blob/14bc7350784153b5602651f8dc98658d6273227e/servo/pending/xhruploadworker/focused.json.gz) lists eight gained pages. Every changed page ran three more times on each build, with a new browser every time, and six of the eight repeat every time:

| Entry | Pages gained |
|---|---|
| `workerexposure` | `interface-requirements-sw` |
| `workerimportfailed` | `update-import-scripts` |
| `urlpatterncase` | `static-router-main-resource`, `static-router-subresource` |
| `clearsitedata` | `unregister-immediately`, `unregister-immediately-before-installed` |

The other two, `ServiceWorkerGlobalScope/unregister.https.html` and `xhr/send-redirect.htm`, also pass on the unpatched build. `clearsitedata` gains three assertions in `clear-site-data/storage.https.html`, `workerexposure` one in `FileAPI/BlobURL/cross-partition.https.html`, and `xhruploadworker` one in `fetch-event.https.html`.

### Clearing service workers

`Clear-Site-Data` only clears service workers. Local storage, IndexedDB, caches and cookies stay, so a page must not rely on it to log a user out.

Both specifications unregister as `unregister()` does, so a worker stays while a page uses it. The patch removes everything at once, as WPT expects. With `compat_clear_service_workers_at_once_enabled` off it follows the specifications, and both `unregister-immediately` pages time out again. A worker that is still passing on responses keeps its thread until it has finished. A page can otherwise lose the response that carried the header.

### Still failing

* **`fetch-event.https.html`** passes 34 of 43 assertions.
  * Seven expect a frame to load again when going back. Servo keeps the old document, so there is no request to mark. `reloadedframes` in [#360](https://github.com/jonathanKingston/browser-engine-experiments/pull/360) loads it again. That was not tested with these entries. `cache-keys-attributes-for-service-worker.https.html` fails for the same reason.
  * One expects a reload to have the cache mode `no-cache`. The HTML specification does not set one.
  * One expects the reload of a `POST` page to send the form again. The specification asks for that too. Servo’s reload button would then also send it again, without asking, so this is left for a patch that adds a prompt.
  * The page was reported to fail at random, with a worker that intercepts nothing. It gives the same result every time in a new browser. It fails when it runs [after a page that leaves a worker behind](#pages-that-depend-on-the-order).
* **`static-router-mutiple-conditions.https.html`** loads a `text/plain` response as a style sheet and waits for `load`. The HTML specification refuses the sheet and fires `error`, as Servo does. Chromium 159 refuses it too, but fires `load`.
* **`update-recovery.https.html`** expects a frame that fails to load to fire no `load` event. The HTML specification fires one, so that a page cannot tell that the load failed. Chromium 159 does too, for a worker that rejects, a connection error or a blocked frame, and fails this version of the test. WPT has since rewritten the test to wait for `load`. Both Servo builds pass that version, three times out of three, so there is nothing to fix here.
* **`crashtests/cache-response-clone.https.html`** reads a stream after `clone()` has locked it. `getReader()` throws, as Fetch and Streams require, and the test never ends. Only Firefox passes it.
* **`ServiceWorkerGlobalScope/error-message-event.https.html`** needs `MediaStreamTrack` to be transferable. `captureStream()` works.

### Pages that depend on the order

`fetch-cors-exposed-header-names.https.html` never unregisters its worker, whose scope is `resources/simple.html`. Other pages register theirs for `resources/` and load the same frame. The longer scope wins, so the old worker controls the frame and theirs intercepts nothing. Chromium 159 fails `static-router-fetch-event.https.html` in that order too, so this is a fault in the test.

One browser ran these pages after it, at least twice on each build, with the same result every time:

| Page | New browser, unpatched | After that page, unpatched | New browser, patched | After that page, patched |
|---|---|---|---|---|
| `fetch-event` | 33 of 43 | 11 | 34 of 43 | 11 |
| `fetch-event-within-sw` | 2 of 2 | 0 | 2 of 2 | 0 |
| `static-router-fetch-event` | 2 of 2 | 0 | 2 of 2 | 0 |
| `static-router-main-resource` | 8 of 9 | 7 | 9 of 9 | 8 |
| `static-router-subresource` | 17 of 18 | 14 | 18 of 18 | 15 |
| `static-router-multiple-caches` | 5 of 5 | 2 | 5 of 5 | 2 |

With four processes and reused browsers, chance decides which pages follow it. In five runs of the service worker folder on each build, `fetch-event` never changed, and `fetch-event-within-sw` failed once, on the unpatched build. Use a new browser for each page to compare these.
