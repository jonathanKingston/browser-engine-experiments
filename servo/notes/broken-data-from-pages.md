# Broken data from a page's process

With separate processes, pages send images, fonts, canvases and messages to the browser's own process. A page's process can end at any moment. It can also be taken over, and then it can send anything. Neither should end the browser or stop the other pages. This is a side path of [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139): its next part sends long display lists through shared memory, so receiving it has to be safe first.

[`sealedmemory`](sealed-shared-memory.md) comes first. It keeps a page from making shared memory shorter while the browser reads it. These pending entries follow, in this order:

| Entry | What went wrong | What happens now |
|---|---|---|
| `unmappablememory` | The browser's thread for incoming messages panicked on memory that is larger than its address space. | That memory counts as empty. |
| `receivedmemorylimits` | The browser copied memory of any size, and took it for granted that it fits the image. | Sizes are checked before the copy, and updates of missing images are skipped. |

## Memory that can't be mapped

The seal keeps memory from getting shorter, but the sender can still make it longer, up to 8 EiB. The memory doesn't have to exist for that. `ipc-channel` maps what it receives in the thread that receives messages for all pages, and an assertion there ended that thread when the mapping failed.

The memory now arrives empty, as it does without a seal. An error would stop the router along with all of its other channels. The same goes if the size can't be read.

Copying the handle to such memory maps it again, so the copy can be empty too, if there is no room for a second mapping.

## Memory of the wrong size

Memory that can be mapped can still be far too large to copy. Memory of 64 TiB ended the browser, as it had no room for the copy. Image data with too few bytes stopped the thread that draws the canvases of all pages. The browser now checks these sizes first:

| Data | What is accepted | Otherwise |
|---|---|---|
| Images to paint | At least what their size and format need, and at most 4 GiB | A transparent pixel takes the place of the image. |
| Pictures for a canvas, such as image data | Exactly what their size needs | A transparent pixel takes the place of the picture. `putImageData` then draws nothing. |
| Fonts | Up to 2 GiB, and not empty | The font isn't added, and its text isn't painted. |
| Pieces of an upload | Up to 16 GiB | The upload fails. |

A page can also ask to update an image that the browser doesn't have, or no longer has. WebRender panicked then, which ended the browser. The browser now remembers the images that it added, and skips such an update.

## Checks

Before is `sealedmemory` on the series through `blankframecanvas`.

| Check | Entry | Result |
|---|---|---|
| Tests of `ipc-channel` | `unmappablememory` | All pass. Two are new, and fail with the old assertion. None covers a size that can't be read. |
| Tests of Servo | `receivedmemorylimits` | All pass. The new ones cover the sizes of images, among them sizes whose product overflows, of pictures for a canvas, and the limit itself. The parts for fonts, uploads, `putImageData` and missing images were only tried in the browser. |
| WPT on `css/CSS2`, `css-flexbox`, `css-grid`, `css-tables`, `css-position`, `css-overflow`, `css-contain`, `css-lists`, `cssom-view` and `dom`, 14,356 pages in one process | `unmappablememory` | Five differ once. All of them vary on both builds or pass in every repeat. |
| The same | `receivedmemorylimits` | Two differ once. `moveBefore-iframe-crash.html` varies on both builds, and `scroll-marker-focus-scroll-crash.html` passes in every repeat. |
| `servo_fuzz.py --relayout` with separate processes, 3,600 pages from seed 24000 | Both | The same five fail as before: `edit-24116`, `canvas-24270`, `layout-24297`, `svg-24329` and `canvas-24396`. |

Two pages hang depending on the page before them in the same browser. In one order, with one browser, `moveBefore-range-iframe-crash.html` and `scroll-marker-in-display-none-column-crash.html` hang 10 of 10 times on every build, also before these entries. With several browsers at once, the order is up to chance.

## Timings

Medians over 12 rounds on a 4-core Linux container. All builds ran in the same rounds. The last column compares the build with `sealedmemory` to a copy of itself, to show what differs by chance.

Speedometer 3 ran for five rounds, over 32 suites. The copy has a geometric mean of 1.03 there.

### `unmappablememory`

Before has `sealedmemory`. The [results](../bench/compare/unmappablememory) have every round.

| Page | Measure | Before | After | Before/after (95% interval) | Before/copy |
|---|---|---:|---:|---|---:|
| Canvas, 800px | 2,000 images | 42.8 ms | 47.2 ms | 0.923 (0.886–0.989) | 0.967 |
| Canvas, 800px | 5,000 rectangles | 7.88 ms | 7.81 ms | 0.979 (0.903–1.06) | 1.01 |
| Canvas, 800px | 100 rectangles with shadows | 12.1 ms | 12.3 ms | 0.977 (0.9–1.03) | 0.98 |
| Canvas, 1600px | 2,000 images | 47.5 ms | 48.5 ms | 1 (0.914–1.06) | 0.968 |
| Canvas, 1600px | 5,000 rectangles | 9.34 ms | 9.84 ms | 0.94 (0.864–0.995) | 0.993 |
| Canvas, 1600px | 100 rectangles with shadows | 15.8 ms | 16.2 ms | 0.963 (0.917–1) | 0.941 |
| 1,000 sections | Frame after a change of text | 12.3 ms | 12.1 ms | 0.989 (0.891–1.15) | 1.04 |
| 1,000 sections | Frame after a change of color | 15.1 ms | 15.2 ms | 0.995 (0.966–1.04) | 1.03 |
| 2,000 sections | Frame after a change of text | 20.4 ms | 20.2 ms | 0.998 (0.972–1.02) | 1 |
| 2,000 sections | Frame after a change of color | 28 ms | 28 ms | 0.999 (0.994–1.02) | 1.01 |
| 8,000 sections | Frame after a change of text | 98 ms | 97.9 ms | 0.997 (0.957–1.02) | 0.985 |
| 8,000 sections | Frame after a change of color | 113 ms | 113 ms | 1 (0.974–1.01) | 1.01 |

Two of the canvas rows have an interval below 1. In an earlier run of 12 rounds they were at 1.03 (0.891–1.09) and 1.02 (0.975–1.06), so nothing here was slower in both.

Speedometer 3 has a geometric mean of 1.00 for before/after. No suite has an interval below 1.

### `receivedmemorylimits`

Before has `unmappablememory`. The [results](../bench/compare/receivedmemorylimits) have every round.

| Page | Measure | Before | After | Before/after (95% interval) | Before/copy |
|---|---|---:|---:|---|---:|
| Canvas, 800px | 2,000 images | 47.2 ms | 45 ms | 1.05 (0.98–1.1) | 0.967 |
| Canvas, 800px | 5,000 rectangles | 7.81 ms | 8.04 ms | 0.973 (0.917–1.03) | 1.01 |
| Canvas, 800px | 100 rectangles with shadows | 12.3 ms | 11.8 ms | 1.05 (1.03–1.08) | 0.98 |
| Canvas, 1600px | 2,000 images | 48.5 ms | 50.8 ms | 0.986 (0.902–1.06) | 0.968 |
| Canvas, 1600px | 5,000 rectangles | 9.84 ms | 11.3 ms | 0.976 (0.935–1.01) | 0.993 |
| Canvas, 1600px | 100 rectangles with shadows | 16.2 ms | 15.2 ms | 1.07 (1.05–1.15) | 0.941 |
| 1,000 sections | Frame after a change of text | 12.1 ms | 11.5 ms | 1.03 (1.01–1.14) | 1.04 |
| 1,000 sections | Frame after a change of color | 15.2 ms | 15.3 ms | 1.01 (0.952–1.04) | 1.03 |
| 2,000 sections | Frame after a change of text | 20.2 ms | 20.5 ms | 1.01 (0.921–1.11) | 1 |
| 2,000 sections | Frame after a change of color | 28 ms | 27.9 ms | 1.01 (0.987–1.03) | 1.01 |
| 8,000 sections | Frame after a change of text | 97.9 ms | 97.2 ms | 1.01 (1.01–1.03) | 0.985 |
| 8,000 sections | Frame after a change of color | 113 ms | 112 ms | 1 (0.985–1.02) | 1.01 |

Nothing here is slower. Rectangles with shadows were 5 to 8% faster in this run on all canvases, and 2 to 6% in an earlier one. The reason wasn't traced.

Speedometer 3 has a geometric mean of 1.00 for before/after. `TodoMVC-Svelte` and `TodoMVC-JavaScript-ES5-Complex-DOM` have an interval below 1. Over 24 more rounds they are at 1.01 (0.984–1.09) and 0.999 (0.971–1.02), so that was chance.

This build first seemed to use 13 MB more memory. Fresh copies of both builds use the same, 283 to 285 MB with 100 sections.
