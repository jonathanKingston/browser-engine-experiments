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
