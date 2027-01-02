# Huge circles and curves on a canvas

A circle on a canvas can have a radius of millions of pixels. The pending entry `hugecanvascurves` makes that quick. It was found while testing [long dashed lines](canvas-long-dashes.md).

```js
context.arc(150, 50 + 1e9, 1e9, 0, 7);
context.fill();
```

## Cause

Curves become lines before they are drawn. How many depends on how far those may be off the curve. Three places used a fixed distance, whatever the size:

- An arc became curves that are within 0.01 of it, in the units of the path.
- `vello_cpu` makes lines that are within a quarter of a pixel.
- It does the same for the round joins and caps of a stroke, also for a very wide one.

The ends of the lines are 32-bit numbers. From about two million pixels on, two neighbouring numbers are a quarter of a pixel or more apart, so shorter lines add nothing. They only take time and memory. The test page used more than 6 GB.

## What it does

The distance now grows with the size, and is the step between two such numbers. For an arc this starts at a radius of about 84,000. For drawing it starts at two million pixels, and covers fills, clips, strokes and `strokeRect()`. Below those sizes nothing changes. The entry [`svghugearcs`](svg-direct-drawing.md#huge-radii-svghugearcs) does the same for arcs in SVG.

## Checks

"Before" is a build with all entries up to `linebreakcontents`. "After" also has `longdashes` and the next entry, `boundsofnan`.

| Check | Before | After |
|---|---|---|
| [`huge-canvas-curves.html`](../bench/huge-canvas-curves.html): 8 shapes from 10³ to 10³⁰⁰ pixels, as a fill, two strokes and a clip | Stopped at 6 GB | The slowest takes 2 ms, and wide text 14 ms |
| The same page: where the edge of a circle is, for a fill and a clip | | Up to 0.24 pixels off for a radius of up to 3 million, and 0.69 for 10 million |
| The same page: `isPointInPath()` and `isPointInStroke()` two and three pixels from that edge | | None is wrong |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 30000 | One fails, `canvas-30200`, fixed by `longdashes` | None fails |
| The same from seed 32000 | None fails | None fails |
| WPT on the usual 14,356 pages, with separate processes and in one process | | None changes for good in 12 more runs |
| WPT on the 5,834 pages of `html/canvas` and `svg`, in the same two ways | | None changes |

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

Read on 31 December 2026: Servo's main branch uses 0.01 for each arc and leaves the rest to `vello_cpu`, and so does the pin (`158dd1a9`). Keep this until both scale the distance.
