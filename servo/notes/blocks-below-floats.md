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

[`blocks-below-floats.html`](../bench/blocks-below-floats.html) changes floats and blocks on 132 kinds of page, and compares each layout with one from scratch. `?only=` picks some of them. The first three entries were checked with the 67 kinds that it had then. `?show=PAGE&steps=CHANGE@INDEX` paints the changes one after the other for a screenshot, and `&fresh=1` paints only the last one.

## Checks

Before is the series through `serializedbodytypes`. The three entries of this note and the [tree of floats](float-tree-in-place.md) were tested as one chain: each build adds one entry to the build before it.

[`float-reuse-check.patch`](../bench/float-reuse-check.patch) makes a build also do each layout that the entries skip, and print a line if a box, a margin or the position after it differs. With `FLOAT_ABORT=1` in the environment it aborts too, and it adds a byte to the file in `FLOAT_COUNT` for each equal one. It is not part of the entries. It went on top of `blocksbesidefloats` for these checks, and now goes on top of `blockswithfloats`.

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

### Checks

Before is the series through `serializedbodytypes` with the three entries before this one.

| Check | Result |
|---|---|
| Check page, two seeds with eight rounds | All 31,008 comparisons are equal for each seed with this entry, and for the one seed run before it. |
| Check page in the checking build, three seeds with 30 rounds | 684,288 skipped layouts compared, also with the floats that they leave behind. None differ. |
| Screenshots of the check page after one to four changes | 2,200 pages look the same as when only the last state is painted. |
| `servo_fuzz.py --relayout`, 3,600 pages | The same four fail before and after: `canvas-15249`, `mixed-15288`, `svg-15303` and `layout-15380`. |
| The same pages in the checking build | 10,510 skipped layouts compared. None differ. |
| `append-children.html` and `block-changes.html` | All pass. |
| `moved-overflow.html` | The "vertical" case fails, as before. |
| Servo's tests for floats | All 16 pass. |

`mixed-15081` failed once in the checking build. It fails some of the time on every build: in 12 of 60 runs without any of the entries, 8 with the three before this one and 12 with this one. An image in it is measured before it has loaded.

The same 14,356 WPT pages as above give the same results, apart from four in `css-flexbox`: `flexbox-align-self-baseline-horiz-001a.xhtml`, `flexbox-align-self-baseline-horiz-001b.xhtml`, `flexbox-align-self-horiz-001-block.xhtml` and `flexbox-align-self-horiz-001-table.xhtml`. Two failed only before and two only after. All four pass in each of 12 more runs on both builds.

To see whether the check page would notice a mistake, four rules were left out one at a time. Three of these builds fail it: without the comparison with the floats before the block, without the rule for `shape-outside`, and without repeating that the next margin moves the last float. No page is known that needs the margins that a float notes. That rule stays, since similar mistakes with margins were real for lines.

The runs with 30 rounds had one failure in 133,416 comparisons, which is not from these entries. The page first had a box with an automatic position in a float at the inline end. Making the container narrower can leave the scroll width of its ancestors too large, also without any of these entries. That is another bug, and the page now gives the box a position. The seed that failed passes with it.

### Timings

Medians in ms over eight paired rounds, for 8,000 sections with a float in each. The interval is for before/after. The [results](../bench/compare/blockswithfloats) have every round.

| Change | Before | After | Ratio (95% interval) |
|---|---:|---:|---|
| Append a section | 69.7 | 12.5 | 5.54 (5.21–5.89) |
| Change the first text | 64.4 | 6.33 | 10.2 (9.85–10.5) |
| Change the last text | 64.1 | 6.28 | 10.2 (9.72–10.7) |
| Change a padding | 63.7 | 9.81 | 6.67 (6.09–7.16) |

Without floats, with one at the top, with one beside all sections and with sections that are formatting contexts, no change is clearly slower or faster, apart from one: appending to the last kind takes 11.2 ms instead of 11.7 (1.03, 1.01–1.13).

What costs more:

- Building all boxes of 2,000 sections again takes 2 to 4% longer with floats: 73.9 ms instead of 72.4 with one at the top (0.974, 0.958–0.991), 80 instead of 79.1 beside all sections (0.966, 0.946–0.99) and 110 instead of 107 with one in each (0.965, 0.94–0.998). Without floats there is no clear difference.
- Peak memory was 1 to 2% higher on all pages. That is more of the program file being resident, which an empty page shows too. The memory that a page of 8,000 sections without floats allocates doesn't change clearly.
- Speedometer 3 over five rounds has a geometric mean of 1.002 for before/after across 32 suites, which range from 0.869 to 1.12. In those, `React-Stockcharts-SVG` was slower beyond its interval (0.935, 0.86–0.98) and `TodoMVC-WebComponents-Complex-DOM` had the lowest ratio.
- Both ran again in 24 pairs, with this entry on top of the series through `svgusecustompaint`. `React-Stockcharts-SVG` takes 288 ms instead of 286 (0.981, 0.952–1.01), which is no clear difference. Its first paint may be later: 164 ms instead of 143 (0.877, 0.795–1). `TodoMVC-WebComponents-Complex-DOM` takes 106 ms on both (1.03, 1.01–1.06).

## Blocks that clear floats: `clearedblocks`

A block with `clear`, or with one inside, was laid out after every change. Such a block asks how far down the lowest float ends, which could be any float before it. But if all earlier floats end above it, only floats inside it can answer that. Its layout is now kept in that case.

| What it depends on | How a change to it is noticed |
|---|---|
| The position that the block would have without clearance | It is noted as the start of a search, like the others. The margins that it assumes are noted too, so the layout is only kept if they are the ones at the start of the block. |
| The end of the lowest float | Every float that ends below that position can matter, so the search has no end. The layout is only kept, and only used again, if all earlier floats end above it. That also leaves out floats on the side that isn't cleared. |
| An earlier float that the same margins would move | The block is then cleared although the float isn't below it. Such a layout is not kept. A layout that was kept without one is not used again if there now is one. It remembers that it clears before any margin is final. |
| A layout that is used again inside a block | It passes all of this on to the layout of that block. |
| `clear` itself, and the direction that it follows | The block is laid out again for the first, and the writing mode of the container is compared, as before. |

### Checks

Before is the series through `popupopener` with `blockswithfloats` and `inflowcontexts`.

The check page has 30 more kinds of page. It also makes several changes in a row now, and only compares after the last one. A comparison builds all boxes again, so before this no layout was tested that several changes had led to.

| Check | Result |
|---|---|
| Check page | All 41,185 comparisons are equal, before and after. Six rounds of one seed. |
| Check page in the checking build | Three seeds with six rounds: 728,353 skipped layouts compared. None differ, and the page passes. Longer runs compared another 1,180,521 before they ran out of time, and none of those differ. |
| `servo_fuzz.py --relayout`, 3,600 pages | The same six fail before and after: `typed-21007`, `canvas-21024`, `edit-21054`, `idb-21150`, `mixed-21224` and `canvas-21397`. |
| The same pages in the checking build | 9,408 skipped layouts compared. None differ, and the same six pages fail. |
| Other pages that compare layouts | `append-children.html` and `block-changes.html` pass. In `moved-overflow.html` the "vertical" case fails before and after. |

Of the 14,356 WPT pages above, five differ. These are their failures in 12 more runs on each build:

| Page | Before | After |
|---|---:|---:|
| `caption-orthogonal-margin-in-table-block-axis.html` | 8 | 7 |
| `moveBefore-range-iframe-crash.html` | 7 | 4 |
| `inline-block-baseline-with-block-in-inline-001.html` | 3 | 5 |
| `flexbox-align-self-horiz-001-table.xhtml` | 0 | 0 |
| `scroll-marker-focus-scroll-crash.html` | 0 | 0 |

To see whether the check page would notice a mistake, five rules were left out one at a time, and each of these builds fails it:

- noting the margins
- a search without an end
- not keeping a layout with an earlier float that the margins would move
- not using a layout again when there now is such a float
- passing that on from a layout inside, which only the changes in a row find

### Timings

Medians in ms over eight paired rounds, for 8,000 sections with a float in each. The interval is for before/after. The [results](../bench/compare/clearedblocks) have every round.

| `clear` | Change | Before | After | Ratio (95% interval) |
|---|---|---:|---:|---|
| On each section | Append a section | 41.2 | 16.3 | 2.52 (2.4–2.62) |
| On each section | Change the first text | 35.4 | 8.6 | 4.14 (4.03–4.36) |
| On each section | Change the last text | 35.1 | 8.37 | 4.22 (4.11–4.34) |
| On each section | Change a padding | 35.8 | 12.9 | 2.81 (2.61–2.94) |
| On a block at the end of each | Append a section | 53.7 | 16.6 | 3.28 (3.05–3.39) |
| On a block at the end of each | Change the first text | 48 | 8.25 | 5.91 (5.69–6.69) |
| On a block at the end of each | Change the last text | 48.9 | 8.04 | 6.16 (5.85–7.88) |
| On a block at the end of each | Change a padding | 50.8 | 13.7 | 3.68 (3.53–4.61) |
| On each section, with a float taller than it | Append a section | 39.9 | 39.4 | 1.01 (0.97–1.05) |
| On each section, with a float taller than it | Change the first text | 34.7 | 33.2 | 1.05 (1.02–1.08) |

In the last two rows the float of the section before pushes each section down, so all of them are still laid out again. [`pushedblocks`](#blocks-that-an-earlier-float-pushes-down-pushedblocks) changes that.

No change is clearly slower without `clear`, for the pages without floats, with one at the top, beside all sections or in each, and with sections that are formatting contexts. Peak memory doesn't change clearly. Building all boxes of 2,000 sections again shows no clear difference, apart from sections that clear a float: 107 ms instead of 110 (1.02, 1.01–1.03).

Speedometer 3 over five rounds has a geometric mean of 1.002 for before/after across 32 suites, which range from 0.939 to 1.11. `TodoMVC-JavaScript-ES6-Webpack` was slower beyond its interval (0.968, 0.93–0.98). In 24 more pairs it is not (0.999, 0.994–1.01).

## Blocks that an earlier float pushes down: `pushedblocks`

If a float before a block with `clear` ends below the block's top, the block gets clearance and moves down. `clearedblocks` lays such a block out after every change. But once it is moved, its contents start below everything it clears. So the layout is now looked at in two parts: finding the clearance, and all that comes after.

| What it depends on | How a change to it is noticed |
|---|---|
| The clearance: the margins and position before the block, the floats that it clears and its own top margin | Nothing is assumed. It is calculated again each time with the margin from the last layout, and must come out the same. The blocks around it note what this reads, as in a layout. |
| The margin of its contents at the top, which also counts for the clearance | The layout is only kept if the margin used for the clearance is the one that the block ended up with. |
| Floats next to the contents, for example on the side that isn't cleared | What the contents search for is noted from the end of the clearance on, and compared as for other blocks. |
| Floats inside | As for `blockswithfloats`: only kept if all earlier floats end above the contents. |
| A block with clearance but nothing in it | Not kept, as before. |

### Checks

Before is the series through `blankframecanvas` with `clearedblocks`.

| Check | Result |
|---|---|
| `blocks-below-floats.html`, with 23 more kinds of page | All 47,122 comparisons are equal, before and after. |
| The same page in the checking build, three seeds | 908,392 skipped layouts compared. None differ, and the page passes. |
| `servo_fuzz.py --relayout`, 3,600 pages from seed 24000 | The same four fail before and after: `edit-24116`, `canvas-24270`, `layout-24297` and `canvas-24396`. Two more only failed after. `svg-24241` passes in 12 more runs on each build. `svg-24329` takes about as long as the limit of 15 seconds on every build, also without `clearedblocks`. |
| The same pages in the checking build | 7,213 skipped layouts compared. None differ. |
| Other pages that compare layouts | `append-children.html` and `block-changes.html` pass. In `moved-overflow.html` the "vertical" case fails before and after, and in `in-flow-formatting-contexts.html` the same 11 of 27,864, which `measuredlayouts` fixes. |
| WPT, the 14,356 pages above | Four differ once: `flexbox-align-self-baseline-horiz-001a.xhtml`, `flexbox-align-self-horiz-001-block.xhtml`, `moveBefore-iframe-crash.html` and `moveBefore-legend-input-crash.html`. All pass in 12 more runs on each build. |

Five parts were left out one at a time, to see whether the check page would notice. It fails without comparing the clearance, without comparing the margin, without comparing the floats next to the contents, and if the blocks around don't note what the clearance reads. It still passes if they don't get the margins that were noted before the clearance. From reading the code, leaving that out can't lead to a wrong layout, but no test shows it. It stays, so that what they note is complete.

### Timings

Medians in ms over 12 rounds, for 8,000 sections with a float in each that is taller than the section. The third build is a copy of the first, to show what differs by chance. The [results](../bench/compare/pushedblocks) have every round.

| Change | Before | After | Before/after (95% interval) | Before/copy |
|---|---:|---:|---|---:|
| Append a section | 28.2 | 10.4 | 2.74 (2.62–2.83) | 1.00 |
| Change the first text | 24.3 | 6.03 | 4.04 (3.83–4.16) | 0.99 |
| Change the last text | 24.4 | 5.99 | 4.1 (3.96–4.16) | 1.03 |
| Change a padding | 25.3 | 7.84 | 3.28 (3.14–3.32) | 1.03 |

Some changes to pages without such blocks take a little longer, as every block that can be skipped has more to check:

| Page | Change | Before | After | Before/after (95% interval) | Before/copy |
|---|---|---:|---:|---|---:|
| A float at the top | Change the first text | 1.98 | 2.1 | 0.949 (0.941–0.953) | 0.985 |
| A float at the top | Change a padding | 3.3 | 3.42 | 0.958 (0.953–0.993) | 1.00 |
| A float at the top | Append a section | 5.52 | 5.74 | 0.971 (0.955–0.99) | 0.987 |
| A float beside all sections | Change the first text | 2.16 | 2.29 | 0.952 (0.928–0.96) | 0.982 |
| A float beside all sections | Change a padding | 3.44 | 3.58 | 0.966 (0.953–0.974) | 0.972 |

Pages without floats, and those with floats that end inside their section, differ by up to 4%, about as much as the copy. Building all boxes of 2,000 sections again takes the same time.

Speedometer 3 over five rounds has a geometric mean of 1.003 for before/after across 32 suites. `TodoMVC-Preact-Complex-DOM` (0.923) and `TodoMVC-Lit-Complex-DOM` (0.951) were the lowest. In 24 more rounds they are at 0.954 (0.92–0.998) and 0.984 (0.962–1.01), but the copy of the first build is too: 0.957 (0.912–1) and 0.981 (0.964–1.01).

## Blocks with floats beside earlier floats: `stackedfloats`

A block with floats inside was only kept if all earlier floats end above it. With a float in each section that is taller than the section, the floats stack up beside each other and every section was laid out after every change. Now such a block is also kept if it finds the same floats around it as before.

| What it depends on | How a change to it is noticed |
|---|---|
| The room beside earlier floats, from where the first own float could go down to where the last one fits | The bands of floats in that range are compared. They are the ones from before the block, without its own floats. Those are compared by their positions, as before. |
| The start of earlier floats, as no float may start above an earlier one | The block is only kept if every earlier float starts above the area it searches, both when it was laid out and now. An earlier float that was itself pushed down can start lower. |
| All earlier floats, if an own float has `clear`, or if it fits nowhere | The range then has no end, so the block is only kept if all earlier floats end above it, as before. The same goes for `clear` on a block inside. |
| The width and the edges of the containing block | Compared, as before. |
| `shape-outside` on an earlier float, floats without a width, many bands and huge positions | Not kept, as before. |

What follows the block sees the same floats as after a layout: the own floats are added again at the moved position. The blocks around it note the whole range that it searched.

### Checks

Before is the series through `blankframecanvas` with `clearedblocks` and `pushedblocks`.

| Check | Result |
|---|---|
| `blocks-below-floats.html`, with 29 more kinds of page | All 55,938 comparisons are equal, before and after. |
| The same page in the checking build, three seeds | 1,178,037 skipped layouts compared. None differ, and the page passes. |
| `servo_fuzz.py --relayout`, 3,600 pages from seed 24000 | The same four fail before and after: `edit-24116`, `canvas-24270`, `layout-24297` and `canvas-24396`. `svg-24329` also failed after. It takes about as long as the limit of 15 seconds on every build. |
| The same pages in the checking build | 7,255 skipped layouts compared. None differ. `layout-24282` was killed once while a canvas page beside it used up the memory. It passes three more times on each build. |
| Other pages that compare layouts | `append-children.html` and `block-changes.html` pass. `moved-overflow.html` and `in-flow-formatting-contexts.html` have the same failures before and after as above. |
| WPT, the 14,356 pages above | Two differ once: `scroll-marker-in-display-none-column-crash.html` and `moveBefore-legend-input-crash.html`. Both pass in 12 more runs on each build. |

Five parts were left out one at a time, to see whether the check page would notice. It fails without comparing where earlier floats start, without noting where the search for an own float ends, and if the block's own floats are among the bands that are compared. It still passes if an own float with `clear`, or one that fits nowhere, doesn't make the range endless. From reading the code, neither can lead to a wrong layout, as the bands down to the float's position are compared anyway. They stay as a precaution, and cost little: such blocks are laid out as before.

### Timings

Medians in ms over 12 rounds, for 8,000 sections that each have a float taller than the section, without `clear`. The third build is a copy of the first, to show what differs by chance. The [results](../bench/compare/stackedfloats) have every round. The machine was slower and less steady than for the timings above, so the two can't be compared.

| Change | Before | After | Before/after (95% interval) | Before/copy |
|---|---:|---:|---|---:|
| Append a section | 83.4 | 20.5 | 4.08 (3.96–4.26) | 1.01 |
| Change the first text | 75.7 | 11.5 | 6.64 (6.26–6.91) | 1.03 |
| Change the last text | 76.4 | 11.1 | 7.21 (5.98–8.39) | 1.01 |
| Change a padding | 77.4 | 15.6 | 4.59 (4.44–5.19) | 0.987 |

This page takes about 1% more memory (513 MB instead of 507).

Pages without floats, and one with a float beside all sections, looked up to 9% slower in these rounds, some of them also with the copy. In 24 more rounds they are at 0.96 to 1.07, and the copy at 0.964 to 1.06. The lowest are changes that take 3 to 6 ms on pages without floats:

| Page | Change | Before | After | Before/after (95% interval) | Before/copy |
|---|---|---:|---:|---|---:|
| No floats | Change the first text | 2.81 | 2.99 | 0.967 (0.945–1) | 0.975 |
| No floats | Change a padding | 5.95 | 6.08 | 0.961 (0.922–1.07) | 1.03 |
| No floats, each section with `flow-root` | Change a padding | 5.76 | 6.08 | 0.96 (0.929–0.999) | 1.02 |

A cost of a few percent there can't be ruled out. Pages where floats end inside their section, or that clear them, are no slower. Building all boxes of 2,000 sections again takes the same time, within 4%.

Speedometer 3 over five rounds has a geometric mean of 1.001 for before/after across 32 suites. Four of the lowest ran for 24 more rounds:

| Suite | Five rounds | 24 rounds (95% interval) | Copy, 24 rounds |
|---|---:|---|---|
| `TodoMVC-Svelte` | 0.925 | 0.971 (0.859–1.06) | 0.977 (0.928–1.03) |
| `TodoMVC-JavaScript-ES6-Webpack-Complex-DOM` | 0.946 | 1 (0.959–1.07) | 1.02 (0.957–1.07) |
| `TodoMVC-JavaScript-ES5` | 0.956 | 0.982 (0.956–1.01) | 1.01 (0.976–1.03) |
| `React-Stockcharts-SVG` | 0.966 | 1.01 (0.978–1.04) | 1.03 (1–1.05) |

## What is left

List items whose first child has a margin of its own are still laid out each time.
