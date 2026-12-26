# Keeping blocks that are formatting contexts

`inflowcontexts` is another part of [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139). An ordinary block keeps its last layout if nothing in it changed. A block with `display: flow-root`, `overflow: hidden`, `flex` or `grid` only kept its contents. Its own sizes and margins were worked out again after every change on the page, and it got a new fragment. That also drops the overflow and the part of the stacking context tree that were saved for the old fragment. With 8,000 such sections, a small change takes about five times as long as with ordinary blocks.

The box is now saved next to its contents and used again.

## What it depends on

| Input | How a change to it is noticed |
|---|---|
| The style and contents of the box | The box is saved in the same place as the layout of its contents. Everything that marks that as out of date, or replaces it, does the same to the box. |
| The size and writing mode of the containing block | Compared. |
| `justify-items` and the internal values of `text-align` of the containing block, which `<center>` and `<div align>` set | Compared. |
| Whether the parent is an inline box, which margins count for stretching, and trimmed sides | Compared. |
| `position: relative` | The offset is worked out again. |
| Floats in the parent's formatting context, and `line-clamp` there | Laid out again. |
| Absolutely positioned descendants that belong to a box further up | Laid out again. |
| A writing mode at a right angle to the parent, which can depend on the viewport | Laid out again. |
| Size containment, which can use a remembered size, `content-visibility` and size containers | Laid out again. |
| A fieldset with a legend, and the legend | Laid out again. The legend has a height from its last layout. |
| Replaced elements, tables and subgrids | Laid out again. |
| Changes that keep fragments, such as a new color or transform, and only repair the current ones | A saved box is forgotten before the box is laid out in any other way, for example beside a float. So the saved one is always the current one. |
