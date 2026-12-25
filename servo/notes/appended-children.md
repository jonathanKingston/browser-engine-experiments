# Appending to a block without visiting its other children

`appendinplace` is the second part of [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139) for the box tree, after `blockrebuild`. With that entry and `plainboxes`, a text change on a page of 8,000 sections takes 2.1 ms and appending a section still takes 6.05 ms, against 3.2 ms in Chromium. In a profile of appends, 40% of the samples build the block that holds the sections again. All of its boxes are kept, but each is looked up through its element and read to find that out.

## How it works

The entry keeps the boxes up to the last child that has not changed, and only builds what comes after it.

An append gets a damage of its own, a subset of the bits of `DescendantHasBoxDamage`. Any other damage that joins it, for the same or another reason, sets more bits and leads to a full build. So other kinds of damage are slow and not stale. What the full build did for the boxes that are now kept has to be found by hand, which is the list below.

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

What still builds all of the boxes: an append to `<body>`, to an independent formatting context such as a flow root or a scroller, or to a block that has floats, and the append of only text.

## Checks

Before is the series through `capsgroupcheck` with `blockrebuild`, and after adds this entry.

- [`append-children.html`](../bench/append-children.html) compares changed blocks with a layout from scratch, 16,626 times. All are equal, before and after.
- An earlier version left an anonymous box that was kept out of reach of later changes inside it. The check page did not cover that then. `servo_fuzz.py --relayout` found it on 14 of 3,600 pages. The final version passes all 14, and fails on three of the 3,600 that also fail without it.
- On 3,600 pages from other seeds, three fail before and three after. Two are the same. `dom-1144` failed only before and `edit-1200` only after. In 15 more runs each, `edit-1200` fails twice before and never after, and `dom-1144` passes every time.
- WPT on `css/CSS2`, `css-flexbox`, `css-grid`, `css-tables`, `css-position`, `css-overflow`, `css-contain`, `css-lists`, `cssom-view` and `dom` differs on three of 14,356 pages. All three fail some of the time on both builds, so the changes in the saved comparison are not due to the entry:

| Page | Fails before | Fails after |
|---|---:|---:|
| `inline-block-baseline-with-block-in-inline-001.html` | 5 of 42 | 11 of 41 |
| `caption-orthogonal-margin-in-table-block-axis.html` | 31 of 42 | 25 of 41 |
| `iframe-document-preserve.window.html` | 4 of 10 | 3 of 10 |

The first two measure text in Ahem without waiting for the font. A copy of the first that measures again after the font has loaded is right every time on both builds, and gives the wrong value of the test when it measures at once or has no font.

## Timings

Medians in ms on a 4-core Linux container. The interval is for before/after. The [results](../bench/compare/appendinplace) have every round.

| Append a section to | Before | After | Ratio (95% interval) |
|---|---:|---:|---|
| 500 sections | 1.15 | 0.895 | 1.31 (0.949–1.56) |
| 2,000 sections | 3.54 | 2.59 | 1.37 (1.26–1.39) |
| 8,000 sections | 17.3 | 12.7 | 1.3 (1.09–1.41) |

This is over eight rounds. Most of the rest is the walk for the stacking context tree, which `plainboxes` shortens. Over ten rounds on builds that have that entry and other pending ones too:

| Append a section to | Before | After | Ratio (95% interval) |
|---|---:|---:|---|
| 500 sections | 0.675 | 0.285 | 2.3 (1.73–2.53) |
| 2,000 sections | 1.81 | 0.895 | 1.99 (1.95–2.08) |
| 8,000 sections | 6.32 | 3.15 | 2.01 (1.95–2.26) |

An insertion at the end of the list in `inv-listops` takes 9.05 ms before and 7.49 ms after.

Changes of text, padding, `isolation` and `transform` show no clear difference, and neither does the first layout. In the first set, peak memory is up to 2% higher after, and the whole run of `inv-listops-insert`, which inserts at the start, takes 3% longer (0.5–10%). The second set shows neither.

Speedometer 3 over six rounds has a geometric mean of 1.009 for before/after across 32 suites. The suites range from 0.957 to 1.079, and each has rounds on both sides of 1.
