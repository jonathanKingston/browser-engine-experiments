# Tables with percentage padding

The container of a table changes its width, and the table keeps an old padding. It paints its background and border at the old size, and columns around it can break in the wrong place. The pending entry `tablepadding` fixes this. `servo_fuzz.py` found it while working on [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139).

```html
<div id=d style="width: 200px"><table style="padding: 50% 0 0; background: gold"><tr><td>x</table></div>
<script>
d.offsetWidth;
d.style.width = "100px"; // The gold area should be 50px less high. It was not.
</script>
```

Percentages in the padding are of the width of the container. The table itself is as wide as its contents, so it often keeps its width when the container changes. A table then used its last layout again, as only its own width was compared. For other boxes that's right, since their padding is outside of what is stored. But the layout of a table includes the box of its grid, which has the padding.

## What it depends on

| A stored layout of a table depends on | How it is checked |
|---|---|
| Its own width and height | Compared, as before |
| Its style, with the padding | A change of style clears the layout, as before. |
| The width of the container, if a side of the padding has a percentage | New: it is stored with the layout, and compared. |

Without a percentage, nothing changes. A `calc()` with a percentage counts as one.

## Checks

"Before" is a build with all entries up to `zoomedcontents`, without `unvisitedboxes`.

| Check | Before | After |
|---|---|---|
| [`kept-box-sizes.html`](../bench/kept-box-sizes.html): 13 kinds of padding, in 6 kinds of containers and 4 kinds of tables, that get 4 other widths, against a fresh layout | 405 of 1,248 differ | None differs |
| WPT on the usual 14,356 pages, with separate processes and in one process | | None changes for good in 12 more runs |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 29000 | Two fail | The same two fail |

These are the WPT pages that differ with separate processes:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `inline-block-baseline-with-block-in-inline-001.html` | fails | passes | 11 | 10 |
| `container-iframe-resize-events.html` | fails | passes | 0 | 0 |
| `content-visibility-web-animation-in-auto-subtree.html` | fails | passes | 0 | 0 |
| `flexbox-align-self-baseline-horiz-001b.xhtml` | passes | fails | 0 | 0 |
| `caption-orthogonal-margin-in-table-block-axis.html` | passes | fails | 7 | 7 |
| `insertBefore-iframe-crash.html` | passes | fails | 0 | 0 |
| `moveBefore-legend-input-crash.html` | fails | passes | 0 | 0 |
| `moveBefore-range-iframe-crash.html` | passes | fails | 12 | 12 |

And in one process, where the full run before is without `zoomedcontents`:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `flexbox-align-self-horiz-001-block.xhtml` | fails | passes | 0 | 0 |
| `caption-orthogonal-margin-in-table-block-axis.html` | passes | fails | 7 | 8 |
| `moveBefore-iframe-crash.html` | passes | fails | 0 | 0 |
| `moveBefore-range-iframe-crash.html` | fails | passes | 12 | 12 |

`moveBefore-range-iframe-crash.html` always fails when it runs alone, on both builds.

Speedometer 3 is level on average: over 32 suites and five rounds, the geometric mean of before/after is 0.999. Five suites that were low in one of the comparisons then had 24 more rounds:

| Suite | Before/after (95% interval) |
|---|---|
| `React-Stockcharts-SVG` | 0.998 (0.972–1.04) |
| `TodoMVC-Angular` | 0.982 (0.926–1.01) |
| `TodoMVC-Angular-Complex-DOM` | 0.989 (0.971–1.03) |
| `TodoMVC-WebComponents` | 0.912 (0.869–1) |
| `TodoMVC-jQuery-Complex-DOM` | 0.983 (0.969–1.01) |

The low result of `TodoMVC-WebComponents` is noise. It varies between 42 and 124 ms from round to round, and a build that counts tables with percentage padding found none in any suite. The [results](../bench/compare/unvisitedboxes) are with those of `unvisitedboxes`. In them, `pad` has this entry and `zoom` doesn't.

## Timings

Medians over 12 rounds on a 4-core Linux container, with [`inv-kept-size.html`](../bench/compare/pages/inv-kept-size.html). The [results](../bench/compare/unvisitedboxes) have every round.

| Padding of 1,000 tables | Change | Before | After | Before/after (95% interval) | Before/copy |
|---|---|---:|---:|---|---:|
| Percentages | The width of the container | 4.45 ms | 9.86 ms | 0.455 (0.413–0.468) | 0.894 |
| Percentages | The height of the container | 3.09 ms | 3.46 ms | 0.892 (0.835–0.93) | 0.983 |
| Percentages | Build the page again | 50.2 ms | 53.8 ms | 0.906 (0.82–0.966) | 0.939 |
| Pixels | The width of the container | 2.98 ms | 3.2 ms | 0.964 (0.853–0.997) | 1.05 |
| Pixels | The height of the container | 2.85 ms | 3.06 ms | 0.99 (0.871–0.997) | 1.03 |
| Pixels | Build the page again | 51.3 ms | 54 ms | 0.931 (0.888–1.01) | 0.957 |

A new width of the container takes twice as long for tables with percentage padding, as they were not laid out before. A new height of the container and building the page again are at 0.89 and 0.91 for those tables, just outside of the noise. With padding in pixels, the intervals end at 1.

## Upstream

The pin (`158dd1a9`) and Servo's main branch, read on 30 December 2026, only compare the width and height of the table itself. There is no upstream change to use instead.
