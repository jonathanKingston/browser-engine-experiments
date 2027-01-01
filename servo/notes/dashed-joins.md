# The miter limit is only for miter joins

A canvas line that goes far beyond the canvas is only cut into dashes where it can be seen. See [Long dashed lines on a canvas](canvas-long-dashes.md). How far a line reaches beyond its path depends on its width, and also on its miter limit, for sharp corners.

This also used the miter limit for round and bevel joins, which don't have one. With a huge `miterLimit`, everything counted as visible. So all of the line was cut into dashes, which takes time and memory for its length. From a million dashes, the line was solid.

Joins that aren't miter joins now reach as far as a square cap, which is the furthest that caps and these joins go. Miter joins still use the limit, as it can really take a sharp corner that far.

## Checks

| Check | Before | After |
|---|---|---|
| `dashed-joins.html`: the same picture and `isPointInStroke()` with a miter limit of 1 or 10⁹ as with 10, in four shapes up to 10⁸ pixels long | Stopped after 280 seconds, with differences | 384 checked, none differs. The slowest takes 0.4 seconds, for a line of 100,000 pixels that isn't cut before or after |
| `long-dashed-lines.html` | | 3,375 drawn and 73,893 points, none differs |
| Unit test `miter_limit_is_only_for_miter_joins` | Fails, as the line is solid | Passes |

Time for one line with a corner, with `lineJoin = "round"` and `dashed-joins.html?time`:

| Length in pixels | Miter limit 10, before and after | Limit 10⁹ before | After |
|---|---:|---:|---:|
| 1 million | 1–2 ms | 3,072 ms | 1.2 ms |
| 3 million | 1–2 ms | 10,728 ms | 0.7 ms |
| 10 million | 1 ms | 28,902 ms | 0.5 ms |
| 100 million | 1 ms | 0.9 ms, but solid | 0.6 ms |

The "before" of the following is a build with all entries up to `tablemeasures`, except that the full run of the 14,356 pages is from the first version of that entry.

| Check | Result |
|---|---|
| `servo_fuzz.py --relayout`, 400 pages of each of 9 kinds from seed 48000 | None fails, before and after |
| WPT on the 5,834 pages of `html/canvas` and `svg`, with separate processes | None changes for good in 12 more runs |
| WPT on the usual 14,356 pages, with separate processes | None changes for good in 12 more runs |

These are the WPT pages that differ in the full runs:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `drawimage_css_image_value_view_fragment.html` | fails | passes | 0 | 0 |
| `svg-with-outline.html` | passes | fails | 4 | 2 |
| `textpath-textlength-text-anchor-003.tentative.svg` | fails | passes | 3 | 3 |
| `inline-block-baseline-with-block-in-inline-001.html` | fails | passes | 12 | 12 |
| `flexbox-align-self-baseline-horiz-001b.xhtml` | passes | fails | 0 | 0 |
| `flexbox-align-self-horiz-001-table.xhtml` | passes | fails | 0 | 0 |
| `grid-container-baseline-first-item-in-grid-order.html` | passes | fails | 0 | 1 |
| `scroll-marker-focus-scroll-crash.html` | fails | passes | 0 | 0 |
| `moveBefore-range-iframe-crash.html` | fails | passes | 12 | 12 |

The last one depends on the page before it. After `scroll-marker-focus-scroll-crash.html`, as in these repeats, it times out in each of three runs. Alone or after another page it passes in each of three.

Speedometer wasn't run. For lines with fewer than 10,000 dashes, nothing changes.

## Upstream

Servo's main branch doesn't have `dashes.rs`, which is from `longdashes`.
