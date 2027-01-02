# Images whose zoom changes

A script changes `zoom`, and an image, canvas or iframe inside keeps its old size. The pending entry `zoomedcontents` fixes this. `servo_fuzz.py` found it while working on [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139).

```html
<div id=d style="font-size: 0"><canvas></canvas></div>
<script>
d.offsetWidth;
d.style.zoom = 2;
console.log(d.firstChild.getBoundingClientRect().width); // 300, not 600.
</script>
```

`zoom` is an experimental preference, and needs `--enable-experimental-web-platform-features`.

The box of an image holds the natural size of the image, with the zoom already in it, since the entry `naturalzoom`. So a new zoom needs a new box. A changed zoom only asked for a new layout, which reads the old box. It mostly worked by luck, as a new zoom also changes the size of the font, and that builds the boxes again. With `font-size: 0` it doesn't.

## What it depends on

Now a change of the effective zoom builds the boxes of the element again. It is inherited, so this also covers a zoom that changes on a parent.

## Checks

"Before" is a build with all entries up to `keptrows`, without `unvisitedboxes`.

| Check | Before | After |
|---|---|---|
| [`kept-box-sizes.html`](../bench/kept-box-sizes.html): the zoom of 10 kinds of boxes, changed on the box or its parent, against a fresh layout | 48 of 160 differ | None differs |
| WPT on the usual 14,356 pages, with separate processes | | None changes for good in 12 more runs |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 29000 | Two fail | The same two fail |

These are the WPT pages that differ. The run in one process also had the next entry, `tablepadding`, and nothing changed for good there either.

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `container-iframe-resize-events.html` | passes | fails | 0 | 0 |
| `content-visibility-web-animation-in-auto-subtree.html` | passes | fails | 0 | 0 |
| `flexbox-align-self-horiz-001-table.xhtml` | fails | passes | 0 | 0 |
| `caption-orthogonal-margin-in-table-block-axis.html` | fails | passes | 4 | 7 |
| `moveBefore-legend-input-crash.html` | passes | fails | 0 | 0 |

Speedometer 3 is level: over 32 suites and five rounds, the geometric mean of before/after is 0.997, and 1.014 for a build against a copy of itself. Five suites that were low in one of the comparisons then had 24 more rounds:

| Suite | Before/after (95% interval) |
|---|---|
| `React-Stockcharts-SVG` | 1 (0.976–1.02) |
| `TodoMVC-Angular` | 1.02 (0.975–1.09) |
| `TodoMVC-Angular-Complex-DOM` | 1 (0.979–1.02) |
| `TodoMVC-WebComponents` | 1.05 (0.981–1.06) |
| `TodoMVC-jQuery-Complex-DOM` | 1.01 (1–1.02) |

The [results](../bench/compare/unvisitedboxes) are with those of `unvisitedboxes`. In them, `zoom` has this entry and `before` doesn't.

## Timings

Medians over 12 rounds on a 4-core Linux container, with [`inv-kept-size.html`](../bench/compare/pages/inv-kept-size.html). The [results](../bench/compare/unvisitedboxes) have every round.

| Canvases | Change | Before | After | Before/after (95% interval) | Before/copy |
|---|---|---:|---:|---|---:|
| 1,000, font size 12 | The zoom of all | 5.84 ms | 6.04 ms | 0.982 (0.933–1) | 0.983 |
| 1,000, font size 12 | The zoom of one | 1.74 ms | 1.81 ms | 0.983 (0.921–1.02) | 0.995 |
| 1,000, font size 12 | Build the page again | 10.6 ms | 11 ms | 0.987 (0.895–1.07) | 0.95 |
| 1,000, font size 0 | The zoom of all | 6.12 ms | 6.15 ms | 1.01 (0.966–1.04) | 1.01 |
| 1,000, font size 0 | The zoom of one | 1.83 ms | 1.78 ms | 1.03 (0.944–1.18) | 1.02 |
| 1,000, font size 0 | Build the page again | 11 ms | 11.2 ms | 1.01 (0.938–1.04) | 0.997 |

There is no clear difference.

## Upstream

`zoomdamage` and `naturalzoom` are from this series. The pin (`158dd1a9`) doesn't apply the zoom to natural sizes, so it doesn't have this fault. Keep this with `naturalzoom`.
