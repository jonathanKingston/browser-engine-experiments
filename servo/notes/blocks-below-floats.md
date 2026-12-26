# Keeping the layout of blocks below floats

`blocksbelowfloats` is another part of [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139). Ordinary blocks reuse their last layout if nothing in them changed. In a formatting context with a float, none of them did, however far away the float was. After one 20px float, any small change to a page of 8,000 sections laid out all of them again.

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
| Margins that weren't all known when a line or box looked for floats | The position that the search started from leaves some out, so a later change to one moves the block but not the search. The layout notes the margins that each search assumed. It is only kept if they are the ones at the start of the block. |
| A heading inside that spans all columns | Laid out again. The columns drop the floats before it, and keeping the block would not repeat that. |
| Where the next block starts | The change that the full layout made is stored and repeated. With `height: 0` and contents that overflow, this is not the size of the box. |
| `margin-trim` that removes margins next to floats | Laid out again. |
| `line-clamp`, which counts lines across blocks | Laid out again. |
| Absolutely positioned contents | Laid out again, as before. |
| The containing block, trimmed sides, and whether margins collapse with the parent | Compared, as before. |
| Positions near the limit of layout units, where sums are clamped | Laid out again if the position goes beyond a quarter of the limit at any time. It can be back in range at the end. |

[`blocks-below-floats.html`](../bench/blocks-below-floats.html) changes floats and blocks on 67 kinds of page, and compares each layout with one from scratch. `?only=` picks some of them.

## Checks

Before is the series through `serializedbodytypes`. The three entries of this note and the [tree of floats](float-tree-in-place.md) were tested as one chain: each build adds one entry to the build before it.

[`float-reuse-check.patch`](../bench/float-reuse-check.patch) makes a build also do each layout that the entries skip, and print a line if a box, a margin or the position after it differs. With `FLOAT_ABORT=1` in the environment it aborts too, and it adds a byte to the file in `FLOAT_COUNT` for each equal one. It is not part of the entries. It goes on top of `blocksbesidefloats`.

| Check | Result |
|---|---|
| Check page, two seeds with eight rounds | All 19,296 comparisons are equal for each seed, before and after each entry. |
| Check page in the checking build, three seeds with 30 rounds | 346,913 skipped layouts compared. None differ. |
| `servo_fuzz.py --relayout`, 3,600 pages | The same five fail before and after each entry: `edit-12108`, `svg-12111`, `edit-12337`, `typed-12357` and `mathml-12370`. |
| The same pages in the checking build | 9,540 skipped layouts compared. None differ. |
| `append-children.html` and `block-changes.html` | All pass, before and with all three entries. |
| `moved-overflow.html` | The "vertical" case fails before and with all three entries. |
| Servo's tests for floats | All 15 pass with `blocksbelowfloats`, and all 16 with the three entries. |

An earlier fuzz run at stage 2994 used the same pages. `layout-12271` fails some of the time there, on every build. `edit-12002` failed once with all three entries and not again in 320 runs. It has no floats, and the cause isn't known.

WPT on `css/CSS2`, `css-flexbox`, `css-grid`, `css-tables`, `css-position`, `css-overflow`, `css-contain`, `css-lists`, `cssom-view` and `dom` runs 14,356 pages. Two differ between the series and `blocksbelowfloats`, four between that and `blocksbesidefloats`, and three between that and `floattreeinplace`. These are the six pages in question, run 12 times more on each build:

| Page | Fails before | `blocksbelowfloats` | `blocksbesidefloats` | `floattreeinplace` |
|---|---:|---:|---:|---:|
| `caption-orthogonal-margin-in-table-block-axis.html` | 6 | 9 | 8 | 10 |
| `scroll-marker-in-display-none-column-crash.html` | 4 | 4 | 2 | 3 |
| `moveBefore-range-iframe-crash.html` | 1 | 2 | 2 | 2 |
| `scroll-marker-focus-scroll-crash.html` | 0 | 0 | 0 | 0 |
| `flexbox-align-self-baseline-horiz-001a.xhtml` | 0 | 0 | 0 | 0 |
| `flexbox-align-self-horiz-001-table.xhtml` | 0 | 0 | 0 | 0 |

The first fails more often after here, so it ran 60 more times on the first and last build. It fails 55 times before and 50 times with all three entries. It has no floats, and measures boxes in a web font without waiting for the font. The two `flexbox` pages only failed in a full run on a build with an entry this time, and not in the repeats. Pages of that directory also failed now and then on builds without any of the entries, as `flexbox-align-self-horiz-001-block.xhtml` did in 1 of 20 runs.

### Mistakes that the checks found

- An early version worked out where the next block starts from the size of the box. That is wrong for `height: 0` with contents that overflow. The change that the layout made is now stored.
- A padding of 33,554,431px inside `max-height: 1px` took the position to the limit of layout units and back. Such layouts are not kept.
- The first parked versions could leave a stale layout in two ways. The search for the edges beside the marker of a list item didn't note how far down it looked. And a search that starts before all margins are known was taken to move with the block. The check page has cases for both, and the old builds fail them.
- A stage that landed later drops floats at a column spanner. Without the line that notes it, 16 of 19,296 comparisons fail.
- `blocksbelowfloats` as first parked broke the build of Servo's own tests for floats. Two closures there now say that they are safe to unwind.

## Timings

Medians in ms for 8,000 sections, on a 4-core Linux container over five paired rounds. The interval is for before/after. The [results](../bench/compare/blocksbelowfloats) have every round, for the four builds of the chain.

| Float | Change | Before | After | Ratio (95% interval) |
|---|---|---:|---:|---|
| 20px, at the top | Append a section | 137 | 8.56 | 16.1 (15.2–18.6) |
| 20px, at the top | Change the first text | 133 | 2.13 | 62.6 (48.4–63.9) |
| 20px, at the top | Change the last text | 133 | 2.09 | 63.4 (46.6–64.5) |
| 20px, at the top | Change a padding | 132 | 3.78 | 35 (26.4–36.1) |
| One in each section | Append a section | 207 | 186 | 1.12 (1.1–1.31) |
| One in each section | Change the last text | 201 | 184 | 1.1 (1.06–1.29) |

What costs more:

- With a float beside all of the sections, which this entry doesn't help, a change of the first text takes 134 ms instead of 132 (0.964, 0.954–0.988) and one of a padding 134 instead of 131 (0.976, 0.943–0.984). `blocksbesidefloats` takes both to about 4 ms or less.
- Without floats no change is clearly slower here. In eight rounds at stage 2994, changing the last text takes 1.94 ms with all three entries instead of 1.9 (0.982, 0.975–0.99).
- Peak memory with list items is up to 1.8% higher. With sections it doesn't change clearly, or falls by 1% with a float in each.

These were measured at stage 2994, before the entries were moved to the end of the series:

- **List items.** With a float at the top and only text in each of 8,000 items, a change of text takes 3.42 ms instead of 141. With a paragraph in each item it takes 35.9 ms instead of 142, and an append 41.2 instead of 140. The marker looks for floats before the margin of the paragraph is known, so those items are laid out again.
- **Building all boxes** of 2,000 sections again shows no clear difference, with each kind of float and without.
- **Speedometer 3** over five rounds has a geometric mean of 1.01 for before/after across 32 suites, which range from 0.876 to 1.14.

An early version stored its values in each cached layout. That made changes on pages without floats up to 7% slower, so they are now in a box of their own, which only blocks after a float have.

## Blocks beside floats: `blocksbesidefloats`

A block without floats of its own can also keep its layout beside floats, if what it read of them is the same. The layout notes the range of positions that it read, and keeps the edges of the floats in that range, relative to the block. It is used again if the new position has the same edges in the same places.

| What is read | How a change to it is noticed |
|---|---|
| Where a search for space starts | It is the start of the range, as before. |
| Where the marker of a list item goes | The height that it is placed at is in the range. |
| Whether lines are balanced | They only are if no float is level with them or below. That question reads everything below, so it counts as if the range had no end. |
| Whether a line or box fits at a position | Each height that is compared with the free height is in the range, also if it fits. |
| The free height itself | It is only used to compare. So it doesn't matter where a float ends that reaches the end of the range. |
| Content that fits beside no float and goes below all of them | Laid out again. |
| The edges of the floats | They are relative to the formatting context, so the inline offsets of the containing block are compared too. |
| Floats before the block: added, removed, moved or resized | The edges in the range are compared at each use. |
| `shape-outside`, and floats without inline size | The edges don't tell all about these. The layout is only kept below all floats, as before. |
| Floats inside the block, `clear`, `margin-trim`, `line-clamp` | Laid out again, as before. |
| Positions near the limit of layout units | Laid out again. The end of the range counts too. |
| Many floats | Laid out again if there are more than eight bands of floats in the range. |

### Timings

Medians in ms over five rounds, for 8,000 sections. Before has `blocksbelowfloats`. The interval is for before/after. The rounds are in the [same file](../bench/compare/blocksbelowfloats) as above.

| Float | Change | Before | After | Ratio (95% interval) |
|---|---|---:|---:|---|
| Beside all sections | Append a section | 139 | 7.84 | 17.8 (12.9–19.2) |
| Beside all sections | Change the first text | 134 | 2.41 | 56 (33.9–58.1) |
| Beside all sections | Change the last text | 135 | 2.33 | 57.8 (41.4–61.3) |
| Beside all sections | Change a padding | 134 | 4.02 | 34.6 (25.3–35.5) |
| One in each section | Append a section | 186 | 95.7 | 1.95 (1.91–1.98) |
| One in each section | Change the last text | 184 | 91 | 2.01 (1.99–2.04) |
| One in each section | Change a padding | 184 | 90.6 | 2.04 (1.97–2.07) |

Pages without floats, or with one at the top, show no clear difference. Peak memory with a float in each section is 0.6% higher.

At stage 2994, list items beside a float were timed with all three entries. A change of text takes 2.3 ms instead of 151 with only text in each item, and 39.8 ms instead of 130 with a paragraph in each. Building all boxes again shows no clear difference. Speedometer 3 over five rounds has a geometric mean of 0.996 for before/after across 32 suites, which range from 0.904 to 1.14.

## Blocks with floats inside: `blockswithfloats`

A block that has floats inside was laid out after every change, also if it was the same as before. With a float in each of 8,000 sections, that was 64% of the time of a change once the entries above and the [tree of floats](float-tree-in-place.md) are in place. It now keeps its layout too, together with the floats that it placed. Using the layout again places the same floats at the new position.

| What it depends on | How a change to it is noticed |
|---|---|
| Floats before the block | The layout is only kept if all of them end above anything that it looked at, and only used again if that is still so. None of them can then hold a float of the block back, push it aside or be cleared by it. |
| Where the search for the place of a float starts | It is noted like the other searches, from the position before any earlier float is taken into account. |
| The margins before the block | A float next to margins that collapse is placed from the start of its containing block, also after those margins were added to the position. So the margins at that start are kept, and the float notes them together with those of the contents. The layout is only kept if they are the ones at the start of the block. |
| The inline offsets of the containing block | Compared, since the edges of floats are relative to the formatting context. |
| `shape-outside` in the block or before it | Laid out again. Lines then use other edges than floats do. |
| Floats without inline size in the block | Laid out again. |
| `clear` on a block inside, a column spanner, `margin-trim`, `line-clamp`, absolutely positioned contents | Laid out again, as before. `clear` on a float is fine. |
| Positions near the limit of layout units | Laid out again. The end of each float counts too. |
| Many floats | Laid out again if there are more than eight. |

What comes after the block can depend on its floats, so using a layout again also repeats what they leave behind:

- the space that they take
- the position that content has to be below to clear them
- the position that later floats can't be above
- whether the next margin would move the last of them, which `clear` asks about

## What is left

Blocks with floats inside and those that `clear` are still laid out each time. So are list items whose first child has a margin of its own.
