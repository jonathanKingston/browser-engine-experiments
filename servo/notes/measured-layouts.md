# Boxes that are laid out to be measured

To find the width of a box, Servo sometimes has to lay out its contents. Two pending entries fix what could go wrong when a layout from before that is used again.

## Lost boxes: `measuredlayouts`

The width of these boxes needs a layout:

- grids, when the size of a row or the baselines in it matter for the columns
- subgrids, which are laid out with provisional tracks
- boxes with a writing mode at a right angle to that of their parent, whose height is a width there
- cells of a table with such a writing mode

A layout replaces the fragments that scripts read. If the box that was measured, or one around it, then uses its last layout again, the page has the old fragments and the boxes of its contents have the new ones. `getBoundingClientRect()` returns an empty box at the origin for them until something lays them out again. They are painted in the right place.

The layout context now counts how often a formatting context is laid out. When the count changes while a box is measured, the last layout of that box is not used again. That includes every box around it that is being measured too.

| What it depends on | How a change to it is noticed |
|---|---|
| A layout of anything inside a box while it is measured | It is counted where formatting contexts are laid out, and not where they are measured. So it doesn't matter why it was laid out. |
| A measurement that comes from the cache | Nothing is laid out, and the last layout stays. |
| Boxes around the one that is measured | If they are being measured, they see the same count. If they are being laid out, they save their layout after this. |
| Layouts on other threads | They raise the count as well. That can only cost a layout. |

An earlier version marked each place that lays something out for a measurement. It missed one in flex containers.

The pin has this bug too: a grid with `align-items: baseline` loses boxes when `justify-items` changes on the block around it.

## Widths from an old height: `orthogonalheight`

A box at a right angle to its parent uses the height of its containing block as the space for its lines. A measured width is saved with whether it depends on that height. Such a box said that it only does if it has a size in percent, or stretches. So a flex item with vertical text inside kept its width when the container got another height. It now always says so.

The pin has another width for these boxes, which doesn't depend on the height. This is a bug of the series, with experimental web platform features on.

## Checks

[`subgrid-measured-items.html`](../bench/subgrid-measured-items.html) changes 31 kinds of page and compares each layout with one from scratch. It makes each of ten changes alone, and then a number of them in a row before it compares, since a comparison builds all boxes again. `?rounds=` and `?seed=` change those rows, and `?only=` picks some kinds of page.

These are the kinds that fail with 100 rows of changes for each kind, 110 checks in all. The pin has no subgrids, so it lays those out as ordinary grids.

| Kind of page | Pin | Series before both entries |
|---|---:|---:|
| Twice | 1 | 35 |
| Blocks on baselines in a grid | 15 | 14 |
| A table with vertical cells in a flow root | 6 | 0 |
| Blocks in a flex column | 2 | 0 |
| In a column flex container | 0 | 35 |
| With a percentage height | 0 | 32 |
| In a flow root | 0 | 27 |
| In a grid in a flow root | 0 | 26 |
| In a block in a flow root | 0 | 21 |
| In a flow root that inherits | 0 | 20 |
| Subgrid in a subgrid | 0 | 18 |
| Vertical text in a grid | 0 | 14 |
| Subgrid | 0 | 13 |
| In a grid | 0 | 12 |
| In a block | 0 | 8 |
| A ratio in a grid | 0 | 3 |
| Subgrid on one line | 0 | 2 |
| In a flex container | 0 | 2 |
| In a positioned box | 0 | 1 |
| All 31 kinds, of 3,410 | 24 | 283 |

None fail with `measuredlayouts` or with both entries.

On the pin only the grid with baselines loses boxes, in 13 of its 15 failures. The other 11 failures there have boxes with an old position or size. On the series all but one of the 283 lose boxes. Those pages have a subgrid, apart from the baselines, "Vertical text in a grid" and "A ratio in a grid".

These ran on the series through `popupopener`, with `measuredlayouts` and with both entries:

| Check | Result |
|---|---|
| `servo_fuzz.py --relayout`, 3,600 pages | The same two fail on all three builds: `canvas-22050` and `mathml-22211`. |
| [`in-flow-formatting-contexts.html`](../bench/in-flow-formatting-contexts.html) | 261 of 27,864 comparisons fail before and 250 with each entry. The 11 with subgrids pass. The others are the absolutely positioned boxes that `movedabsolutes` fixes. |
| `blocks-below-floats.html`, `append-children.html` and `block-changes.html` | All pass with both. The last two also pass before. |
| `moved-overflow.html` | The "vertical" case fails before and with both. |

WPT on `css/CSS2`, `css-flexbox`, `css-grid`, `css-tables`, `css-position`, `css-overflow`, `css-contain`, `css-lists`, `cssom-view` and `dom` runs 14,356 pages. Four differ between the three builds. These are their failures in 12 more runs on each:

| Page | Before | `measuredlayouts` | Both |
|---|---:|---:|---:|
| `caption-orthogonal-margin-in-table-block-axis.html` | 9 | 8 | 8 |
| `scroll-marker-in-display-none-column-crash.html` | 4 | 2 | 4 |
| `moveBefore-range-iframe-crash.html` | 1 | 5 | 3 |
| `scroll-marker-focus-scroll-crash.html` | 0 | 0 | 0 |

After the series grew to `blankframecanvas`, these ran again on that, with `measuredlayouts` and with both entries:

| Check | Before | `measuredlayouts` | Both |
|---|---:|---:|---:|
| `subgrid-measured-items.html` with another seed: failures of 3,410 | 290 | 2 | 0 |
| `in-flow-formatting-contexts.html`: failures of 27,864 | 11 | 0 | 0 |
| `servo_fuzz.py --relayout`: failures of 1,800 pages, the same ones | 4 | 4 | 4 |

The 2 failures with only `measuredlayouts` are the widths that `orthogonalheight` fixes. `blocks-below-floats.html`, `append-children.html` and `block-changes.html` pass with both.

A run of the 6,632 WPT pages in `css-writing-modes`, `css-sizing`, `css-grid`, `css-tables` and `css-flexbox` gives the same results, apart from `flexbox-align-self-horiz-001-block.xhtml` and `flexbox-align-self-horiz-001-table.xhtml`. Each failed once, and both pass in 12 more runs on each build.

The 14,356 pages of the list above also ran on the longer series, and the entries have that comparison. Five differ between the three builds. These are their failures in 12 more runs on each:

| Page | Before | `measuredlayouts` | Both |
|---|---:|---:|---:|
| `caption-orthogonal-margin-in-table-block-axis.html` | 7 | 9 | 7 |
| `moveBefore-range-iframe-crash.html` | 7 | 5 | 8 |
| `moveBefore-legend-input-crash.html` | 1 | 3 | 3 |
| `flexbox-align-self-horiz-001-table.xhtml` | 0 | 0 | 0 |
| `scroll-marker-focus-scroll-crash.html` | 0 | 0 | 0 |

`moveBefore-legend-input-crash.html` only times out while other pages run. Alone it passes in 19 of 19 runs, before and with `measuredlayouts`.

## Timings

Medians in ms over eight paired rounds on a 4-core Linux container. The first two kinds of page have 2,000 sections in a float, which are laid out to measure them. The others have 8,000 sections. The [results](../bench/compare/measuredlayouts) have every round. The interval is for before/both.

| Page | Change | Before | `measuredlayouts` | Both | Ratio (95% interval) |
|---|---|---:|---:|---:|---|
| Grids with baselines | Append a section | 4.92 | 4.8 | 5.06 | 0.983 (0.952–1.01) |
| Grids with baselines | Change the first text | 3.67 | 3.67 | 3.77 | 0.963 (0.956–0.992) |
| Grids with baselines | Change the last text | 3.65 | 3.67 | 3.75 | 0.969 (0.948–1.01) |
| Grids with baselines | Change a padding | 3.8 | 3.83 | 3.94 | 0.954 (0.941–1.01) |
| Grids with baselines | Change `justify-items` on the float | 4.09 | 4.12 | 4.16 | 0.996 (0.944–1.04) |
| Vertical text | Append a section | 2.12 | 2.13 | 2.15 | 0.995 (0.949–1.02) |
| Vertical text | Change the first text | 1.02 | 1.02 | 1.04 | 0.99 (0.917–1.06) |
| Vertical text | Change the last text | 1.01 | 1 | 0.995 | 1.02 (0.961–1.02) |
| Vertical text | Change a padding | 1.77 | 1.74 | 1.75 | 1 (0.94–1.02) |
| Vertical text | Change `justify-items` on the float | 18.1 | 18.4 | 17.8 | 0.989 (0.946–1.04) |
| Plain | Append a section | 3.21 | 3.2 | 3.2 | 1.01 (0.937–1.07) |
| Plain | Change the first text | 2.05 | 2.05 | 2.05 | 0.998 (0.995–1.01) |
| Plain | Change the last text | 2.05 | 2.04 | 2.04 | 1.01 (0.985–1.02) |
| Plain | Change a padding | 3.7 | 3.61 | 3.55 | 1.03 (0.969–1.06) |
| `flow-root` | Append a section | 11.8 | 11.6 | 12.5 | 0.95 (0.886–0.994) |
| `flow-root` | Change the last text | 10.4 | 10.4 | 10.6 | 0.984 (0.905–1) |
| `flow-root` | Change a padding | 10.9 | 11.2 | 11 | 0.992 (0.903–0.997) |
| A float at the top | Append a section | 8.8 | 9 | 8.39 | 1.03 (1–1.14) |
| A float at the top | Change the first text | 2.15 | 2.19 | 2.12 | 1.03 (0.995–1.07) |
| A float at the top | Change the last text | 2.06 | 2.13 | 2.05 | 1.01 (0.986–1.03) |
| A float at the top | Change a padding | 4.21 | 4.62 | 4.23 | 1.05 (0.968–1.13) |

What may cost more:

- With both entries, a text change in the grids with baselines takes 3.77 ms instead of 3.67, and an append of a `flow-root` section 12.5 ms instead of 11.8. With only `measuredlayouts` neither differs clearly.
- Peak memory is 1 to 2% higher on all pages, which is the program file. A copy of the program from before both entries also has 106 MB of its file in memory instead of 102 on an empty page. Other memory is the same.

Building all boxes of 2,000 sections again shows no clear difference. Speedometer 3 over five rounds has a geometric mean of 1.003 for before/`measuredlayouts` and 0.997 for `measuredlayouts`/both. No suite takes clearly longer by more than 1% from before to both.
