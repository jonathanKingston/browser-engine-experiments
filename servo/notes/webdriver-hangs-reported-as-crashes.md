# WebDriver hangs reported as crashes

The full run through stage 846 in [#235](https://github.com/jonathankingston/browser-engine-experiments/pull/235) records eight severe outcomes that these stages examine. They were checked on Ubuntu 24.04 x86_64, first at stage 852 and then on builds of `wdcaret`, `navigationabort` and `downloadrequest`. None was traced to stages 826–846, though two of the crashes did not reproduce.

wptrunner records `CRASH` when Servo does not answer a window list request within two seconds of an external timeout. A blocked WebDriver command therefore looks like a crash after about 22 seconds, or 72 seconds for a long test. wptrunner closes leftover windows at the start of the next test, so the hang is charged to the page after the one that caused it. Tests are assigned to workers by a randomised hash, so a focused repeat does not run them in the same order.

[webdriver-hangs.py](../bench/webdriver-hangs.py) reproduces four such hangs:

* `no-content`: starting a navigation aborts the old document, so its `load` event never fires. If the response is 204 or 205, the constellation still treats the window as loading and every later command for it waits up to 300 seconds. `navigationabort` fixes this.
* `close-race`: a popup closes itself while the client switches to it. `navigationabort` does not fix this. Stage `webdriverclosed` in [#167](https://github.com/jonathankingston/browser-engine-experiments/pull/167) does. On stage 852 all four processes hung within 124 rounds. With `webdriverclosed` applied, 1,000 rounds passed. `wdcaret` and `navigationabort` still hang.
* `removed-frame`: a page removes an iframe while the client clicks in it, so the rest of the click is never acknowledged. `exitpipelineinput` fixes this. See [WebDriver and removed frames](webdriver-removed-frames.md).
* `worker-start`: a window opens while a worker is starting. `namespacelock` fixes this. See [below](#a-window-opens-while-a-worker-starts).

The seven pending window and input stages from [#242](https://github.com/jonathankingston/browser-engine-experiments/pull/242) do not replace either fix. With them applied after `wdcaret`, both cases still hang and the `swap-continues-when-skipping-preview` crash below still occurs.

| Page | Result | Cause |
| --- | --- | --- |
| `css/css-view-transitions/navigation/two-phase/swap-continues-when-skipping-preview.tentative.https.html` | `CRASH` to `TIMEOUT` with `navigationabort` | Run straight after `reveal-after-aborted-navigation.html`, it inherits a window stuck on a 204 navigation. The remaining timeout is a missing feature that no browser passes. |
| `navigation-api/navigate-event/navigate-anchor-download.html` | `CRASH` to `OK` with `downloadrequest` | `downloadRequest` was never set. All four assertions now pass. |
| `html/browsers/browsing-the-web/overlapping-navigations-and-traversals/nav-cancelation-1.html` | Crash not reproduced in about 200 runs | It opens no popup. The recorded 22 seconds match a blocked command, probably from the previous page. |
| `html/document-isolation-policy/credentialless-cross-origin-isolated.tentative.window.html` | Crash not reproduced in about 210 runs | It opens and closes four popups. The recorded 22 seconds match a blocked command, probably the close race. |
| `dom/nodes/crashtests/multiple-append-mutated-in-unload.https.html` | Still `CRASH` | It reloads an iframe forever and never fires `load`. |
| `html/anonymous-iframe/hasStorageAccess.tentative.https.window.html` | Still `ERROR` | `document.hasStorageAccess` is missing. |
| `html/cross-origin-opener-policy/reporting/access-reporting/property-location-set.https.html` | Still `TIMEOUT` | Opener policy access reporting is missing. |
| `html/document-isolation-policy/data-document-history.tentative.https.html` | Still `TIMEOUT` | Servo restores the iframe document from history without running its script again. Chromium loads it again. |

The `navigationabort` comparison with `wdcaret` covers 386 pages. Two left `CRASH`: `navigate-anchor-download.html`, which then timed out, and `transition-to-prerender.html`. The second passed all 20 repeats on both builds, so its gain is not credited to the stage. The one lost pass, in `navigation-unload-same-origin-fragment.html`, is intermittent. Over 80 more runs per build it passed 24 times before the change and 34 after.

The `downloadrequest` comparison with `navigationabort` covers 247 pages. The one lost assertion, in `intercept-cross-origin-focus-without-user-activation.html`, times out intermittently on both builds. Replayed after its real predecessors, it timed out in 17 of 72 runs before the change and 25 of 72 after. That does not show a clear difference, and the patch does not touch code the test uses. Neither build reported a result for `download-referrerpolicy.html`, which changed from `TIMEOUT` to `ERROR`. These focused results do not change the full score.

## A window opens while a worker starts

This is a Servo bug: the unpatched pin hangs with the same stack. Two threads wait for each other:

| Thread | Holds | Waits for |
| --- | --- | --- |
| A new worker, in `PipelineNamespace::auto_install` | The `PIPELINE_NAMESPACE_INSTALLER` lock | The constellation to send it an id namespace |
| The constellation, in `PipelineNamespace::set_installer_sender` | | The same lock, to start the script thread for a new window |

The constellation never handles another message. WebDriver then waits up to 300 seconds in `wait_until_browsing_context_is_open` for a window that cannot open. wptrunner opens a window for every test, so any worker that is still starting can cause it. That includes a shared worker left over from the page before, which is why the page varies.

`namespacelock` copies the request sender, releases the lock and waits for the reply on its own channel.

`webdriver-hangs.py … worker-start --rounds 500`, on Linux x86_64 release builds:

| Build | Runs | Result |
| --- | --- | --- |
| Unpatched pin | 2 | Hung at rounds 0 and 3 |
| `querytransition` | 2 | Hung at rounds 3 and 5 |
| `namespacelock` | 3 | All passed 500 rounds |

`no-content` and 500 rounds of `close-race` still pass with `namespacelock`.

One WPT run of 3,550 pages on `querytransition` also hung with this stack, on `/workers/shared-worker-partitioned-cookies.tentative.https.html`. Earlier runs recorded unexplained hangs on `abort-during-done.window.html`, `shared-worker-partitioned.tentative.html`, `require-corp-sw.https.html` and `open_initial_size.html`. They fit this cause, but nobody captured their stacks.

The `namespacelock` comparison with `querytransition` covers 3,551 fast pages, mostly workers, Fetch, XHR and window controls. Neither run hung, so the pair shows only that nothing else changed. The evidence for the fix is `worker-start`. Two pages lost their one assertion. Both are intermittent, and fail as often on each build in 40 more runs:

| Page in `fetch/stale-while-revalidate` | Failures before | Failures after |
| --- | ---: | ---: |
| `stale-css.html` | 35 | 36 |
| `stale-script.html` | 10 | 10 |
