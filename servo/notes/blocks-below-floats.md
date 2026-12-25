# Keeping the layout of blocks below floats

Another part of [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139). Ordinary blocks reuse their last layout if nothing in them changed. In a formatting context with a float, none of them did, however far away the float was. After one 20px float, any small change to a page of 8,000 sections laid out all of them again.

The patch is still being measured and is not here yet.

## How it works

A layout next to floats reads them in few places. Each of them now notes how high up it looked. If a block without floats only looked below all of the floats that were there, its layout is the same as without floats, and it is kept. It can be used again if it would still only look below all floats from its new position.

## What it depends on

| Input | How a change to it is noticed |
|---|---|
| Floats before the block: added, removed, moved, resized or with another shape | Nothing about them is stored. The end of the lowest one is compared each time, both when a layout is kept and when it is used. |
| Negative margins that move contents up next to a float | The position is noted where the line or box looks for floats, so it includes them. |
| Floats inside the block | It is laid out again, as before. |
| `clear` on the block or inside | Laid out again. It also changes which margins collapse. |
| The margins before the block | It is only kept if they were added to the position together with exactly the margins at its start. What follows then only depends on the sum. |
| Where the next block starts | The change that the full layout made is stored and repeated. With `height: 0` and contents that overflow, this is not the size of the box. |
| `margin-trim` that removes margins next to floats | Laid out again. |
| `line-clamp`, which counts lines across blocks | Laid out again. |
| Absolutely positioned contents | Laid out again, as before. |
| The containing block, trimmed sides, and whether margins collapse with the parent | Compared, as before. |
| Positions near the limit of layout units, where sums are clamped | Laid out again if the position goes beyond a quarter of the limit at any time. It can be back in range at the end. |

[`blocks-below-floats.html`](../bench/blocks-below-floats.html) changes floats and blocks on 34 kinds of page, and compares each layout with one from scratch.
