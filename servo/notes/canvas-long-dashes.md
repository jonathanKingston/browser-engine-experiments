# Long dashed lines on a canvas

A dashed line on a canvas can be far longer than the canvas. The pending entry `longdashes` only cuts the part that can be seen into dashes. It was found while following up on `canvas-30200`, a page from `servo_fuzz.py` that used up all of its time.

## Cause

`vello_cpu` cuts the whole line into dashes, and then finds out which of them are on the canvas. So the time and the memory depend on the length of the line divided by the length of the pattern, and a page picks both. The test pages used more than 6 GB before they were stopped.

`isPointInStroke()` had the same problem, and `canvashittest` gave it a limit: from 100,000 dashes, it took the line as solid. That was also wrong for a long line with ordinary dashes.

## What it does

- **Up to 10,000 dashes:** nothing changes.
- **All on the canvas:** nothing changes up to a million dashes either.
- **Partly on the canvas:** the path is cut to the part that can be seen before it is cut into dashes. Each remaining part keeps its place in the pattern. Lines are cut exactly. Long curves are cut in halves, and those outside are left out.
- **More than a million dashes that can be seen:** the line is solid.

"Can be seen" is measured in the coordinates of the path, so it follows rotation, skew and scale. It includes the line width with its caps and mitered corners, and 400 pixels around the canvas for the blur of a shadow. Where a closed path starts, the last dash goes on into the first one, with a join. A cut path has to keep that, so the two are put together again.

A page sees the limit as a solid line. On a canvas 1,000 pixels wide, a straight line only gets there with dashes shorter than a thousandth of a pixel, which would look like one lighter color. Skia has the same limit of a million. HTML lets a browser [set limits](https://html.spec.whatwg.org/multipage/infrastructure.html#conformance-classes) on input against such pages, so there is no preference.

`strokeText()` only gets the limit, and counts 16 times the font size for the outline of each letter. SVG doesn't use this code. `tiny-skia` draws it, and has its own limit.

## Checks

"Before" is a build with all entries up to `linebreakcontents`. "After" also has the next two entries, `hugecanvascurves` and `boundsofnan`.

| Check | Before | After |
|---|---|---|
| [`long-dashed-lines.html`](../bench/long-dashed-lines.html): 17 shapes with 14 styles and 5 patterns, up to 20 million pixels long, against the same dashes on a shorter line | Not run: it uses too much memory | 3,375 drawn, none differs. The slowest takes 4 ms |
| The same page: `isPointInStroke()` against the picture | | 73,893 points, none differs |
| [`many-dashes.html`](../bench/many-dashes.html): from 100 to 10³⁰⁰ pixels long, with patterns down to nothing | Stopped at 6 GB | Up to 0.8 seconds and 574 MB, for a million dashes that can be seen |
| Unit tests: 15 long paths with 27 strokes, against dashing all of the path | | Lines and boxes are the same. Curves differ at up to 2 of 1,200 points, at the ends of dashes |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 30000 | One fails, `canvas-30200` | None fails |
| The same from seed 32000 | None fails | None fails |
| WPT on the usual 14,356 pages, with separate processes and in one process | | None changes for good in 12 more runs |
| WPT on the 5,834 pages of `html/canvas` and `svg`, in the same two ways | | None changes |

The first page covers lines, corners, curves, boxes and closed paths. It turns, skews and scales them, evenly and not. The styles are wide lines, round and square caps, long mitered corners, shadows of lines that are themselves outside, a clip, gradients, dash offsets, and the operations `copy`, `source-in` and `destination-out`.

### Time for ordinary dashes

[`dashed-chart.html`](../bench/dashed-chart.html), all on the canvas. These are medians of seven rounds, with both builds in turn:

| Drawing | Before | After | Before/after, in pairs |
|---|---:|---:|---:|
| A chart with 1,000 points | 7.09 ms | 7.36 ms | 0.97 |
| A chart with 5,000 points | 57.19 ms | 55.98 ms | 1.01 |
| A chart with 50,000 points | 40.06 ms | 40.15 ms | 0.99 |
| 100 grid lines | 7.10 ms | 7.04 ms | 1.01 |
| 200 circles | 26.39 ms | 26.44 ms | 1.00 |
| 200 boxes | 5.62 ms | 5.78 ms | 0.97 |

Boxes are about 3% slower, in each of the seven rounds. A box now becomes a path first, to count its dashes.

Speedometer 3 is level: over 32 suites and five rounds, the geometric mean of before/after is 1.009, and 1.012 for a build against a copy of itself. The lowest suite is `TodoMVC-Svelte` at 0.877, and the next is at 0.970. The copy has its lowest at 0.962. This was measured on a build from before the last small changes to how dashes are cut. The [results](../bench/compare/longdashes) have every round.

These are the WPT pages that differ with separate processes:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `inline-block-baseline-with-block-in-inline-001.html` | passes | fails | 10 | 11 |
| `event-listener-not-fully-active-navigated.html` | fails | fails | 3 | 4 |
| `moveBefore-range-iframe-crash.html` | fails | passes | 0 | 0 |

And in one process:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `flexbox-align-self-horiz-001-table.xhtml` | fails | passes | 0 | 0 |
| `caption-orthogonal-margin-in-table-block-axis.html` | fails | passes | 9 | 6 |
| `moveBefore-range-iframe-crash.html` | passes | fails | 0 | 0 |

## Upstream

Read on 31 December 2026: Servo's main branch passes dashes to `vello_cpu` without a limit, and so does the pin (`158dd1a9`). Neither `kurbo` nor `vello_cpu` leaves out dashes that can't be seen. Skia does so for lines and rectangles. Keep this until there is something like it to use instead.
