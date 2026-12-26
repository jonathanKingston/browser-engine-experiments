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
