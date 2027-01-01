# Keep the last drawing of a changed SVG

Servo draws an inline `svg` element as an image. A change inside it means writing the element out as markup, reading that again and drawing it on another thread. Before `svglastdrawing`, the change also removed the old drawing at once, so the element showed nothing until the new one was finished. `foreignObject` elements stayed, because layout draws those itself. Unpatched Servo removes the drawing early too, by its source. We did not run it.

We saw this on a chart made with Recharts. Moving the pointer over it hid the bars, the logos and the grid, and left the labels under the axis and the tooltip.

## What the patch does

- The image cache keeps the last finished drawing of each element when its content changes, and layout shows that while the next one is loading or being drawn. This covers a new size too.
- If the content changes again before then, the older drawing stays.
- An SVG with `foreignObject` elements can have several images on top of each other. Each keeps its own last drawing.
- The old drawing is deleted after the first display list without it, so that no frame can refer to a deleted image.
- An element that leaves the document loses its drawings, as before. So does one whose new content can't be drawn.

Screenshots wait for unfinished images, so tests can't see the difference. A unit test in `components/net/tests/image_cache.rs` covers the cache.

## Results

Both builds ran on Linux with software rendering, at the end of the series (`serializedbodytypes`). We recorded the screen at 30 frames a second for 9 seconds, and counted the frames without the bars.

| Page | Before | With the patch |
|---|---:|---:|
| A chart with 12 bars, with the pointer moving over it | 18 of 270 | 0 of 270 |
| The same chart with 4,000 more paths, and a script that changes it on every frame for 5 seconds | 139 of 270 | 0 of 270 |

All 3,171 WPT pages in the `svg` folder or with `<svg` in their source give the same results, down to each assertion. 2,769 of them pass.

We also recorded a chart on artificialanalysis.ai itself for 14 seconds, with the pointer moving over it. The bars were missing from 139 of 420 frames before, and from none with the patch.

We did not run it on macOS.

## Let a drawing finish: `svgdrawinprogress`

With `svglastdrawing` alone, each change still cancels the drawing under way. The heavier chart above therefore kept its old look until the script stopped. On the live page, the highlight under the pointer lagged for the same reason.

`svgdrawinprogress` makes changes wait while a drawing is under way. They go into the next drawing together, so the SVG moves as fast as it can be drawn. The last change is always drawn. An element that leaves the document, or is no longer drawn, stops waiting.

| Page | What we counted | `svglastdrawing` | With both |
|---|---|---:|---:|
| The heavier chart | Shades shown over 9 seconds | 3 | 22 |
| The chart on artificialanalysis.ai | Changes of the highlight over 14 seconds | 2 | 15 |

Neither page had a frame without bars. The heavier chart stood still for 7 frames at most.

The 3,171 WPT pages give the same results again, down to each assertion. After that run we only added checks to the unit test, which isn't part of the browser. A page that hides, moves, removes and resizes SVGs in the middle of a drawing ends up the same on all three builds.

## Remove images that were never drawn: `svgabandonedimages`

A browser tab with animated charts grew to many gigabytes. Servo did this before the two patches above as well.

When an inline `svg` changed, was resized or was removed, the image cache removed the image that layout had last used for it. If layout had not used the newest image yet, nothing pointed to that one. It finished loading, and the cache then kept the parsed SVG and its source until the page went away. `svgdrawinprogress` made this rarer, because most changes now wait for the drawing. A new size and a replaced element don't wait.

`svgabandonedimages` makes the cache remember which source each element draws. When the element changes or goes, its image goes too. If it is still loading, it isn't kept when it arrives. Elements with the same source share an image, which stays until the last of them lets go.

We measured the memory of the whole browser on Linux, in MB:

| Page | Time | No patches | `svglastdrawing` | Also `svgdrawinprogress` | All three |
|---|---:|---:|---:|---:|---:|
| The chart with 12 bars, changed on every frame | 50 s | 286 to 844 | 274 to 836 | 278 to 448 | |
| The heavier chart, changed on every frame | 50 s | 724 to 2,558 | 715 to 2,470 | 448 to 656 | |
| The chart with 12 bars, replaced on every frame | 70 s | | | 414 to 882 | 409 to 504 |
| The same chart without a `viewBox`, resized on every frame | 70 s | | | 382 to 836 | 387 to 446 |
| Two copies of the chart, replaced on every frame | 70 s | | | 490 to 875 | 493 to 542 |
| artificialanalysis.ai, not touched | 4 min | 642 to 1,550 | | 697 to 835 | 693 to 843 |

The rise that is left on the live page is not a leak. Each serialization copies the elements of the SVG, and the copies wait for a garbage collection. Over 25 minutes, memory rose from about 800 to 1,090 MB twice, and fell back to about 800 each time.

A unit test covers images that are loaded but not drawn, images that are still loading, and shared ones. Two of the 3,171 WPT pages gave another result, `svg-with-outline.html` and `textpath-textlength-text-anchor-003.tentative.svg`. Both pass and fail at random. In eight more runs of each build they passed 2 and 0 times without this patch, and 1 and 3 times with it.
