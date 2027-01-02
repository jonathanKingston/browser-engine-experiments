# Shapes with coordinates that are not numbers

`tiny-skia` draws SVG pictures, and refuses a shape if one of its coordinates is infinite or not a number. It missed the first ones. The pending entry `boundsofnan` fixes this in `tiny-skia-path`. It was found by drawing random shapes with the library while working on `svghugecurves`.

## Cause

`Rect::from_points` finds the box around the points of a shape, and with it whether all of them are finite. It multiplies zero by each coordinate in turn. The result stays zero for numbers, and is not a number as soon as one of them isn't, or is infinite.

The loop starts after the first point, or after the first two if their number is even. Those only go into the smallest and the largest value so far, and comparisons drop a value that is not a number. So a shape whose second point is not a number got through, if the others are fine. A transform makes such points from large ones, when infinities with different signs are added.

After that, drawing the shape can go on forever, as a loop waits for a comparison that is never true.

Now the product starts with the first points. This costs one multiplication for each shape.

Skia's version of this function goes over all of the points.

## Checks

"Before" is a build with all entries up to `linebreakcontents`. "After" also has the two entries before this one, `longdashes` and `hugecanvascurves`.

| Check | Before | After |
|---|---|---|
| The tests of the library, with a new one for such a shape | The new one fails | All 223 pass |
| About 50 million random shapes with coordinates up to 10³⁸, drawn by the library | Some go on forever | All end |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 30000 | One fails, `canvas-30200`, fixed by `longdashes` | None fails |
| The same from seed 32000 | None fails | None fails |
| WPT on the usual 14,356 pages, with separate processes and in one process | | None changes for good in 12 more runs |
| WPT on the 5,834 pages of `html/canvas` and `svg`, in the same two ways | | None changes |

No page is known that gets there. 1,500 random SVG pages with huge coordinates and transforms didn't.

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

`tiny-skia`'s main branch, read on 31 December 2026, still starts with zero. Drop this when it doesn't.
