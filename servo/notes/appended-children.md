# Appending to a block without visiting its other children

Second part of [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139) for the box tree, after `blockrebuild`. With that entry and `plainboxes`, a text change on a page of 8,000 sections takes 2.1 ms and appending a section still takes 6.05 ms, against 3.2 ms in Chromium. In a profile of appends, 40% of the samples build the block that holds the sections again. All of its boxes are kept, but each is looked up through its element and read to find that out.

This was written before the code.

## The plan

Keep the boxes up to the last child that has not changed, and only build what comes after it.

An append gets a damage of its own, a subset of the bits of `DescendantHasBoxDamage`. Any other damage that joins it, for the same or another reason, sets more bits and leads to a full build. So a case that this misses is slow and not stale.

## What it depends on

| Input | How a change to it is noticed |
|---|---|
| Children removed, moved or inserted before the end | Script marks the parent with the full damage, as before. Only `ChildrenMutation::Append` is marked as an append. |
| The text of a child | Script marks the parent with the full damage, as before. |
| The boxes of a child, for example through `display` | Damage goes up from the child. The traversal notes the first child that sends some, and nothing from there on is kept. |
| The style of the block | Adds damage of its own, so all is built. |
| What the block above passed down | The block above is built again, so this one is not built in place. |
| Anonymous boxes at the end, which can take in the new children | Boxes are kept up to the last block-level element in normal flow. The rest is built again. |
| What is inside an anonymous box that is kept, such as a `<span>` between two blocks | An anonymous box has no element. It is reached through the `pseudo_boxes` of the block, which a full build empties. Those of kept boxes stay there, and their cached layout is dropped, since damage from inside does not reach them otherwise. |
| `::first-line`, `::first-letter`, `::before`, `::marker` | A block with one of them is built in full. |
| `::after` | It is at the end, so it is always built again. |
| Whether the block contains floats | If it did before, all is built. If it does now, its ancestors are built again. |
| A rendered legend, slots, ruby, math | A `<fieldset>`, a shadow host, a slot and such containers are built in full. |
