# WebDriver hangs reported as crashes

The full run through stage 846 in [#235](https://github.com/jonathankingston/browser-engine-experiments/pull/235) records eight severe outcomes that these stages examine. They were checked on Ubuntu 24.04 x86_64, starting from stage 852. None was traced to stages 826–846, though two of the crashes did not reproduce.

wptrunner records `CRASH` when Servo does not answer a window list request within two seconds of an external timeout. A blocked WebDriver command therefore looks like a crash after about 22 seconds, or 72 seconds for a long test. wptrunner closes leftover windows at the start of the next test, so the hang is charged to the page after the one that caused it. Tests are assigned to workers by a randomised hash, so a focused repeat does not run them in the same order.

[webdriver-hangs.py](../bench/webdriver-hangs.py) reproduces two such hangs:

* `no-content`: starting a navigation aborts the old document, so its `load` event never fires. If the response is 204 or 205, the constellation still treats the window as loading and every later command for it waits up to 300 seconds. Stage 882 fixes this.
* `close-race`: a popup closes itself while the client switches to it. Stage 882 does not fix this. Stage `webdriverclosed` in [#167](https://github.com/jonathankingston/browser-engine-experiments/pull/167) does. On stage 852 all four processes hung within 124 rounds. With `webdriverclosed` applied, 1,000 rounds passed.

| Page | Result | Cause |
| --- | --- | --- |
| `css/css-view-transitions/navigation/two-phase/swap-continues-when-skipping-preview.tentative.https.html` | `CRASH` to `TIMEOUT` at 882 | Run straight after `reveal-after-aborted-navigation.html`, it inherits a window stuck on a 204 navigation. The remaining timeout is a missing feature that no browser passes. |
| `navigation-api/navigate-event/navigate-anchor-download.html` | `CRASH` to `OK` at 883 | `downloadRequest` was never set. All four assertions now pass. |
| `html/browsers/browsing-the-web/overlapping-navigations-and-traversals/nav-cancelation-1.html` | Crash not reproduced in about 200 runs | It opens no popup. The recorded 22 seconds match a blocked command, probably from the previous page. |
| `html/document-isolation-policy/credentialless-cross-origin-isolated.tentative.window.html` | Crash not reproduced in about 210 runs | It opens and closes four popups. The recorded 22 seconds match a blocked command, probably the close race. |
| `dom/nodes/crashtests/multiple-append-mutated-in-unload.https.html` | Still `CRASH` | It reloads an iframe forever and never fires `load`. |
| `html/anonymous-iframe/hasStorageAccess.tentative.https.window.html` | Still `ERROR` | `document.hasStorageAccess` is missing. |
| `html/cross-origin-opener-policy/reporting/access-reporting/property-location-set.https.html` | Still `TIMEOUT` | Opener policy access reporting is missing. |
| `html/document-isolation-policy/data-document-history.tentative.https.html` | Still `TIMEOUT` | Servo restores the iframe document from history without running its script again. Chromium loads it again. |

The [stage 882 pair](../results/focused/navigationabort.json.gz) covers 386 pages. Three left `CRASH`. It records one page gain, and losses in `navigation-unload-same-origin-fragment.html` and `same-document-refresh.html`. Both are intermittent on each build. Over 160 more runs per build, the first passed 59 times before the change and 57 after. Over 20 runs, the second passed six and eight times. The page gain, `navigate-child-function-parent.html`, passed all 20 repeats on both builds, so it is not credited to the stage.

The [stage 883 pair](../results/focused/downloadrequest.json.gz) covers 247 pages. The one lost assertion, in `intercept-cross-origin-focus-without-user-activation.html`, passed 19 of 20 repeats on both builds. Two pages that never reported a result swapped between `TIMEOUT` and `ERROR`. They were not repeated. These focused results do not change the full score.
