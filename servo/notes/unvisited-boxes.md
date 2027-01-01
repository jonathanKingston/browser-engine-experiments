# Boxes that the display list doesn't visit

A script collapses a column or row of a table, and then asks for the position of something inside. The page can crash. The pending entry `unvisitedboxes` fixes this. `servo_fuzz.py` found it while working on [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139).

```html
<table><col id=c><tr><td><div id=d style="transform: translate(5px)">x</div></table>
<script>
d.getBoundingClientRect();
c.style.visibility = "collapse";
d.getBoundingClientRect(); // index out of bounds: the len is 2 but the index is 2
</script>
```

Each box remembers its node in the scroll tree, and its position. Building the stacking contexts updates both. That doesn't go into the contents of a collapsed cell, or of a box whose transform can't be inverted, such as `scale(0)`. Neither is displayed. The contents of a collapsed cell kept what they had:

- The node is from an older scroll tree. If the new tree is shorter, the page crashes. If not, the node can be that of another box.
- The position is where the box was before.

With `scale(0)`, the nodes were forgotten, but not the positions. So `getBoundingClientRect()` gave another place than in a new page with the same contents.

## What it depends on

| Contents of a box that isn't visited | What happens now |
|---|---|
| Boxes, floats and lines, at any depth | Their node, clip and position are forgotten, as in a new layout. |
| Absolutely positioned boxes that belong to a box further out | The same. They are only reached from their place in the contents, so nothing else visits them. |
| The box is shown again | The next traversal visits the contents, and stores everything again. |

A box without a node has no transform, so queries use a size of zero, as they already did for `scale(0)`.

## Checks

"Before" is a build with all entries up to `keptrows`, and the one after this, `zoomedcontents`.

| Check | Before | After |
|---|---|---|
| [`unvisited-boxes.html`](../bench/unvisited-boxes.html): 7 ways to hide 17 kinds of contents, in 3 kinds of pages. Each of the 357 cases ran on its own before, and all in one page after. | 99 crash, 114 differ from a fresh layout | None of 1,071 comparisons differs |
| WPT on the usual 14,356 pages, with separate processes and in one process | | None changes for good in 12 more runs |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 30000 | Four fail | Three of them fail. A legend in `svg-30275` now has the right position |
| The same from seed 28000, with this and the next two entries | Five fail | None fails |

These are the WPT pages that differ with separate processes:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `inline-block-baseline-with-block-in-inline-001.html` | fails | passes | 11 | 11 |
| `container-iframe-resize-events.html` | fails | passes | 0 | 0 |
| `content-visibility-web-animation-in-auto-subtree.html` | fails | passes | 0 | 0 |
| `flexbox-align-self-baseline-horiz-001a.xhtml` | passes | fails | 0 | 0 |
| `scroll-marker-in-display-none-column-crash.html` | passes | fails | 0 | 0 |
| `scrollend-event-fires-on-visual-viewport.html` | fails | fails | 12 | 12 |
| `moveBefore-legend-input-crash.html` | fails | passes | 0 | 0 |
| `moveBefore-range-iframe-crash.html` | passes | fails | 12 | 12 |

And in one process, where the full run before is without `zoomedcontents`:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `flexbox-align-self-horiz-001-block.xhtml` | fails | passes | 0 | 0 |
| `insertBefore-iframe-crash.html` | passes | fails | 0 | 0 |

`moveBefore-range-iframe-crash.html` and `scrollend-event-fires-on-visual-viewport.html` always fail when they run alone, on both builds.

Speedometer 3 is level: over 32 suites and five rounds, the geometric mean of before/after is 0.998, and 1.014 for a build against a copy of itself. The lowest suites are `TodoMVC-Angular` at 0.895 and `TodoMVC-WebComponents` at 0.91. The copy has one at 0.872. Five suites that were low in one of the comparisons then had 24 more rounds:

| Suite | Before/after (95% interval) |
|---|---|
| `React-Stockcharts-SVG` | 1.02 (1–1.06) |
| `TodoMVC-Angular` | 0.951 (0.932–1.02) |
| `TodoMVC-Angular-Complex-DOM` | 1.01 (0.983–1.04) |
| `TodoMVC-WebComponents` | 0.948 (0.876–0.999) |
| `TodoMVC-jQuery-Complex-DOM` | 0.991 (0.981–1.01) |

`TodoMVC-WebComponents` varies between 42 and 124 ms from round to round. Against the build without any of the three entries, it is at 0.953 (0.855–1.09). But this is noise: a build that counts how often the new code runs found zero for `TodoMVC-WebComponents` and `TodoMVC-Angular`. It runs 90 to 120 times in each of the suites with a complex DOM, and never in the others.

## Timings

Medians over 12 rounds on a 4-core Linux container, with [`inv-unvisited.html`](../bench/compare/pages/inv-unvisited.html). The [results](../bench/compare/unvisitedboxes) have every round, also for the next two entries. In them, `zoom` is the build before this entry, `after` has this entry, and `before` and `copy` have none of the three.

| Hidden contents | Change | Before | After | Before/after (95% interval) | Before/copy |
|---|---|---:|---:|---|---:|
| 1,000 rows, a collapsed column | The height of a box before it | 1.04 ms | 1.11 ms | 0.916 (0.87–1.05) | 0.956 |
| 1,000 rows, a collapsed column | The transform of a box before it | 0.665 ms | 0.66 ms | 0.946 (0.844–1.13) | 0.972 |
| 4,000 rows, a collapsed column | The height of a box before it | 4.55 ms | 5.62 ms | 0.981 (0.717–1.26) | 0.972 |
| 4,000 rows, a collapsed column | The transform of a box before it | 2.54 ms | 2.54 ms | 1.05 (0.909–1.33) | 0.998 |
| 1,000 boxes in `scale(0)` | The height of a box before it | 0.33 ms | 0.375 ms | 0.853 (0.733–1.05) | 0.944 |
| 1,000 boxes in `scale(0)` | The transform of a box before it | 0.195 ms | 0.215 ms | 0.907 (0.746–1.1) | 0.852 |
| 4,000 boxes in `scale(0)` | The height of a box before it | 1.18 ms | 1.19 ms | 0.983 (0.918–1.11) | 1.06 |
| 4,000 boxes in `scale(0)` | The transform of a box before it | 0.75 ms | 0.755 ms | 1.01 (0.869–1.15) | 1.17 |

There is no clear difference. The new work is to go through the hidden contents each time that the stacking contexts around them are built.

## Upstream

The pin (`158dd1a9`) and Servo's main branch, read on 30 December 2026, also return early for a collapsed cell without clearing its contents, and only forget the nodes with `scale(0)`. This was not run on the unpatched pin. There is no upstream change to use instead.
