# Scroll positions of hidden elements

`hiddenscroll` keeps the scroll position of an element that stops being a scroll container, until the element leaves the document. `servo/bench/hidden-scroll-offsets.html` checks it.

## Results that vary

The saved comparison with `hyphensproperty` has 5,421 pages. It gains four and loses three. Repeated runs show that only two of these come from the patch, both gains in `scroll-animations/scroll-timelines`: `pause-animation.html` and `scroll-animation-inactive-timeline.html`. They failed in all five runs before and passed in all five after.

The others vary on both builds. These are the full passes in the repeats:

| Page | Saved run | Before | After |
| --- | --- | --- | --- |
| `srcdoc-lifecycle-crash-crbug-1472607.https.html` | gained | 2 of 12 | 5 of 12 |
| `multiple-pickers-crash.html` | gained | 7 of 12 | 8 of 12 |
| `embedded-svg-document-fragment-does-not-scroll-parent.tentative.html` | lost | 0 of 12 | 5 of 12 |
| `no-speculative-fetch.tentative.optional.html` | lost | 4 of 12 | 8 of 12 |
| `moveBefore-range-iframe-crash.html` | lost | 18 of 22 | 15 of 22 |

The last page passed 12 of 12 on both builds with little else running. It times out when six processes run, so its row counts runs of the whole `dom/nodes/moveBefore` directory.

## Differences from Chromium

- `moveBefore()` on a hidden element keeps the position. Chromium resets it.
- Restoring a position that no longer fits fires no `scroll` event. Chromium fires one.
- An element that is removed and inserted again before the next layout keeps its position, as it did without the patch. Chromium resets it.
