# Iframe refresh and traversal

The full run through stage 846 in [#235](https://github.com/jonathankingston/browser-engine-experiments/pull/235) lost five navigation and user activation pages. The `refreshload`, `framehistory` and `framesandbox` stages fix two of them. These checks ran on Linux x86_64 release builds. Stage 825 was not built, so no loss is attributed to a stage between 825 and 846.

| Page | Failed without these stages | Failed with these stages | Result |
|---|---:|---:|---|
| `same-document-refresh.html` | 32 of 40 | 0 of 40 | Fixed by `refreshload`. A zero-second refresh could navigate the frame before its parent heard of the load. |
| `back-forward-multiple-frames.html` | 40 of 40 | 0 of 40 | Fixed by `framehistory` and `framesandbox`. |
| `window-open-multi-global.html` | 28 of 160 | 34 of 160 | Not fixed here. The click arrived before the new window had painted. With the WebDriver input stages from [#242](https://github.com/jonathankingston/browser-engine-experiments/pull/242) added, none of 160 failed. |
| `consumption-sameorigin.html` | 0 of 160 | 3 of 160 | Not fixed. The click never reached the child frame. It also timed out in 2 of 15 early runs without these stages, and in 3 of 160 with the #242 stages added. |
| `iframe-sandboxed-navigated-by-itself.html` | 0 of 52 | 0 of 52 | Not reproduced on Linux. |

The first two rows start at `wdcaret` and the next two at `fontloadevent`, two stages later. The last row combines runs that start at `areainset` and `fontloadevent`.

## Comparison

The [saved pair](../results/focused/framesandbox.json.gz) covers 1,352 navigation, history, iframe, object and user activation pages. It gained four page passes and lost one. No page newly crashed. The page results below are from 40 more runs on each build.

* `back-forward-multiple-frames.html`, `dispose-for-navigation-in-child.html` and `dispose-for-navigation-in-child-entries-updated.html` never passed before and always passed after.
* `the-history-interface/001.html` was the fourth gain. It is not credited to these stages. It passed 24 times before and 19 after.
* `navigation-unload-same-origin-fragment.html` was the loss. It passed 18 times before and 20 after.
* `same-document-refresh.html` passed on both sides of the pair, so it shows no gain there. The repeats above are its evidence.

## Timeouts that depend on page order

Two click pages timed out more often with these stages at first. The runner shuffles pages for each run, and both depend on the page that ran before them in the same browser. With the order fixed, the builds do not differ measurably.

| Page | Page before it | `wdcaret` | With these stages |
|---|---|---:|---:|
| `navigation-state-reset-sameorigin.html` | `consumption-sameorigin.html` | 56 of 140 | 62 of 140 |
| `cross-origin-top-navigation-with-user-activation-in-parent.window.html` | `back-forward-multiple-frames.html` | 17 of 40 | 20 of 40 |

The second page did not time out in 20 runs with the #242 stages added. The first still did, in 23 of 70. Its click is hit tested against the frame's previous document, which has already closed. The constellation then logs `Unknown pipeline id … for input event. Ignoring.` In 20 logged runs on `wdcaret`, that line appeared in all six timeouts and in none of the others. To reproduce it, run the two pages in that order with one process.

## Hangs reported as crashes

Four pages each recorded one `CRASH` after 22 seconds on builds with these stages. The recorded stack matches the `close-race` in [WebDriver hangs reported as crashes](webdriver-hangs-reported-as-crashes.md), and it predates these stages. Over 40 runs of 74 user activation pages, it happened twice in 2,960 without them and once with them. In all three, WebDriver was waiting for a window that never opened. With `webdriverclosed` added, 12 runs of 300 popup rounds passed.
