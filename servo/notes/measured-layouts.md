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

The pin has this bug too, without subgrids: a grid with `align-items: baseline` loses boxes when `justify-items` changes on the block around it.

## Widths from an old height: `orthogonalheight`

A box at a right angle to its parent uses the height of its containing block as the space for its lines. A measured width is saved with whether it depends on that height. Such a box said that it only does if it has a size in percent, or stretches. So a flex item with vertical text inside kept its width when the container got another height. It now always says so.

The pin has another width for these boxes, which doesn't depend on the height. This is a bug of the series, with experimental web platform features on.

