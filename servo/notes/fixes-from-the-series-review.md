# Fixes from the series review

Stages 849 to 861 fix bugs found while reviewing stages 19 to 554. Stages 862 to 864 fix three causes of WPT timeouts. They were built and measured together on Linux x86_64, unlike the macOS runs. The [1,856-page comparison](../results/focused/supersedeload.json.gz) of stages 848 and 864 went from 1,296 to 1,306 passing URLs, with 11 gains and one loss. Nine gains belong to these stages: two pages that remove pseudo-elements with counters, five clamping pages for ellipsis direction, vertical writing and empty lines, a cross-origin `window.open()` page and a page that calls `navigation.back()` from its own `navigate` event. The other two, `same-document-refresh.html` and `the-history-interface/001.html`, pass on some runs of stage 848. So does the lost page, `mo-lspace-rspace-with-positive-scriptlevel.html`, which also fails on some.

A [wider comparison](../results/batches/mapcontext-supersedeload.json.gz) covered 4,720 pages before stages 847 and 848 were added below these. It went from 3,464 to 3,472 passing URLs, with ten gains and two losses. The same nine pages gained. The tenth, `navigate-form-onformdata-navigate-crash.html`, also passes at stage 848. The losses are the MathML page above and `window-open-multi-global.html`, which timed out in two of 30 runs of stage 825.

Most of these bugs have no WPT that fails without the fix. The [review checks](../bench/review-fixes.html) cover the counter, line clamp, timeline and `srcdoc` changes. Stage 848 fails the first four checks, then the script thread stops on the fifth. Stage 864 passes all five. Chromium 159 passes the first four and does not send the `navigate` event used by the fifth. Separate local pages reproduced the cross-origin `window.open()` event, the dropped traversal after a reload, the redirect target in a paint entry, nested `use` elements, pseudo-element restyles and the empty SVG shape on stage 848. Each gave the expected result on stage 864.

The timeouts had these causes:

* WebDriver switched to a window that was closing itself, then waited up to five minutes for it. A loop that opens and closes windows hung stage 848 after eight switches. Stage 864 finished all 60 rounds.
* A second click on a link before its page arrived cancelled the first load and then lost its own. The page stayed where it was if it had used the Navigation API. Stage 864 loads the target.
* The promises from `navigation.back()` were left pending when the page called it again while handling that traversal.

One cause remains. WebDriver can click in a new window before the window accepts input, and the click is lost. `cross-origin-top-navigation-with-user-activation-in-parent.window.html` timed out in 19 of 150 runs without stages 862 to 864 and 11 of 150 with them, on an earlier Servo pin.

The [shadow cost page](../bench/canvas-shadow-cost.html) gives these medians of three runs, in milliseconds on four cores.

| Operation | Canvas | Stage 848 | Stage 864 |
|---|---|---:|---:|
| 2,000 images after one blurred shadow | 800×600 | 52.4 | 29.2 |
| 2,000 images after one blurred shadow | 1600×1200 | 55.4 | 44.2 |
| 100 blurred shadows | 800×600 | 15.2 | 15.7 |
| 100 blurred shadows | 1600×1200 | 69.8 | 25.9 |
| 30 shadows with an offset and no blur | 800×600 | 21.7 | 2.4 |
| 30 shadows with an offset and no blur | 1600×1200 | 89.8 | 12.4 |

Pixel hashes for seven shadow cases were identical on both builds.
