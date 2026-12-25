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
| Where the next block starts | The change that the full layout made is stored and repeated. With `height: 0` and contents that overflow, this is not the size of the box. |
| `margin-trim` that removes margins next to floats | Laid out again. |
| `line-clamp`, which counts lines across blocks | Laid out again. |
| Absolutely positioned contents | Laid out again, as before. |
| The containing block, trimmed sides, and whether margins collapse with the parent | Compared, as before. |
| Positions near the limit of layout units, where sums are clamped | Laid out again if the position goes beyond a quarter of the limit at any time. It can be back in range at the end. |

[`blocks-below-floats.html`](../bench/blocks-below-floats.html) changes floats and blocks on 56 kinds of page, and compares each layout with one from scratch.

## Checks

Before is the series through `firstletterfloat` with `blockrebuild`, and after adds this entry.

[`float-reuse-check.patch`](../bench/float-reuse-check.patch) makes a build also do each layout that the entry skips, and print a line if a box, a margin or the position after it differs. With `FLOAT_ABORT=1` in the environment it aborts too, and it adds a byte to the file in `FLOAT_COUNT` for each equal one. It is not part of the entry.

- An earlier version worked out where the next block starts from the size of the box. The check page found that wrong for `height: 0` with contents that overflow. The change that the layout made is now stored.
- The next version failed on one of 3,600 fuzz pages in the checking build. A padding of 33,554,431px inside `max-height: 1px` took the position to the limit and back. Such layouts are now not kept, and the check page covers them.
- In the final version, the checking build compared 191,641 layouts on the check page with three seeds, 4,661 on 3,600 pages of `servo_fuzz.py --relayout` and 288 on 14,356 WPT pages. None differ. Few WPT pages change after they load, so those say little about this entry.
- All 17,952 comparisons of the check page, which had 34 kinds of page then, are equal before and after.
- On 3,600 fuzz pages from other seeds, the same two fail before and after. `canvas-4210` hangs and `dom-4357` has a stale layout.
- `layout-2226` had a stale layout once in the checking build. With eight copies at once it fails in 5 of 1,195 runs before and 17 of 1,199 after. It has no floats and does not get to the new code. The cause is an image that finishes decoding between the two layouts that are compared. A page with only that image fails in 78 of 600 runs before and 80 of 600 after. When both pages wait for the image, neither fails in 400 runs on either build.

- WPT on `css/CSS2`, `css-flexbox`, `css-grid`, `css-tables`, `css-position`, `css-overflow`, `css-contain`, `css-lists`, `cssom-view` and `dom` differs on four of 14,356 pages. The counts are from repeated runs, some of the page and some of its whole directory:

| Page | Fails before | Fails after |
|---|---:|---:|
| `flexbox-align-self-baseline-horiz-001b.xhtml` | 3 of 32 | 2 of 32 |
| `flexbox-align-self-horiz-001-block.xhtml` | 1 of 20 | 0 of 20 |
| `iframe-document-preserve.window.html` | 6 of 12 | 5 of 12 |
| `moveBefore-legend-input-crash.html` | 0 of 24 | 0 of 24 |

The last one timed out once in the full run after. It fails whenever the same browser ran a test with a keyboard before, such as `scroll-marker-focus-scroll-crash.html`, on both builds. The test helper gives its devices the names 0, 1 and so on, and the browser refuses a mouse with the name of an earlier keyboard. So it depends on the order of the tests.

An earlier full run had six pages that differ. Two of the four are the same. The others fail some of the time on both builds, except for `scroll-marker-focus-scroll-crash.html`, which timed out once before and never after.

The timings, the fuzz pages and the checking build used `usvg` from before `svgusecycle` on both sides. The WPT runs in the table and in the saved comparison use the one at the end of the series.

## Timings

Medians in ms on a 4-core Linux container, over eight rounds. The interval is for before/after. The [results](../bench/compare/blocksbelowfloats) have every round.

| Sections | Float | Change | Before | After | Ratio (95% interval) |
|---|---|---|---:|---:|---|
| 500 | 20px, at the top | Append a section | 8.46 | 1.13 | 7.37 (7.25–7.73) |
| 500 | 20px, at the top | Change the last text | 7.87 | 0.7 | 11.1 (10.8–11.7) |
| 8,000 | 20px, at the top | Append a section | 154 | 15.9 | 9.72 (9.23–10.8) |
| 8,000 | 20px, at the top | Change the last text | 149 | 9.21 | 16.2 (15.7–16.5) |
| 8,000 | 20px, at the top | Change a padding | 149 | 9.12 | 16.3 (15.4–16.6) |
| 8,000 | Beside all sections | Append a section | 155 | 158 | 0.992 (0.963–1.02) |
| 8,000 | Beside all sections | Change the last text | 150 | 152 | 0.987 (0.966–1) |
| 8,000 | One in each section | Append a section | 237 | 222 | 1.06 (1.05–1.14) |
| 8,000 | One in each section | Change the last text | 230 | 218 | 1.05 (1.01–1.07) |

Peak memory with the float at the top of 8,000 sections falls from 526 to 419 MB, since fewer fragments are built.

On builds that also have the pending `appendinplace`, `plainboxes` and others, with the float at the top of 8,000 sections:

| Change | Before | After | Ratio (95% interval) |
|---|---:|---:|---|
| Append a section | 109 | 6.45 | 16.7 (15.9–17.6) |
| Change the last text | 103 | 2.16 | 47.8 (47.4–48.7) |
| Change a padding | 104 | 2.79 | 37.1 (36.1–37.7) |

What costs more:

- In `inv-listops`, changing the `display` of a sibling takes 6.7 ms instead of 6.56, a ratio of 0.976 (0.868–0.994). The other operations show no clear difference.
- Without floats, changing the last of 2,000 texts has a ratio of 0.987 (0.948–0.996). With 8,000 sections and 24 rounds, the same change is not slower.
- On the builds with other entries, changing the last text with a float beside all of the sections has a ratio of 0.984 (0.87–0.989).
- Peak memory is up to 1.2% higher with 500 to 8,000 plain sections. On the builds with other entries it is 3.4% higher with 8,000, and 4.7% with a float above 500.

An earlier version stored its values in each cached layout. That made changes on pages without floats up to 7% slower, so they are now in a box of their own, which only blocks after a float have.

Building all boxes of 2,000 sections again takes the same time before and after, with each kind of float and without. Speedometer 3 over six rounds has a geometric mean of 0.998 for before/after across 32 suites, which range from 0.941 to 1.05.

## Blocks beside floats: `blocksbesidefloats`

A block without floats of its own can also keep its layout beside floats, if what it read of them is the same. The layout notes the range of positions that it read, and keeps the edges of the floats in that range, relative to the block. It is used again if the new position has the same edges in the same places.

| What is read | How a change to it is noticed |
|---|---|
| Where a search for space starts | It is the start of the range, as before. |
| Whether a line or box fits at a position | Each height that is compared with the free height is in the range, also if it fits. |
| The free height itself | It is only used to compare. So it doesn't matter where a float ends that reaches the end of the range. |
| Content that fits beside no float and goes below all of them | Laid out again. |
| The edges of the floats | They are relative to the formatting context, so the inline offsets of the containing block are compared too. |
| Floats before the block: added, removed, moved or resized | The edges in the range are compared at each use. |
| `shape-outside`, and floats without inline size | The edges don't tell all about these. The layout is only kept below all floats, as before. |
| Floats inside the block, `clear`, `margin-trim`, `line-clamp` | Laid out again, as before. |
| Positions near the limit of layout units | Laid out again. The end of the range counts too. |
| Many floats | Laid out again if there are more than eight bands of floats in the range. |

### Checks

Before is the series through `firstletterfloat` with `blockrebuild` and `blocksbelowfloats`, and after adds this entry.

- The check page has 22 more kinds of page and seven more changes for this. All 15,232 comparisons with `?rounds=8&seed=41` are equal before and after.
- A build with `float-reuse-check.patch` compared 643,861 layouts on this page and its earlier version, 5,014 on 3,600 pages of `servo_fuzz.py --relayout` and 318 on 14,356 WPT pages. None differ.
- On the same 3,600 fuzz pages, three fail before and four after. `mathml-5110` is the one more. In repeated runs it fails 23 of 40 times before and 27 of 40 after, it has no floats, and it also fails without any of the entries for this issue. `layout-5226` and `dom-5363` also fail without those.
- WPT on the directories above differs on five of 14,356 pages:

| Page | Fails before | Fails after |
|---|---:|---:|
| `inline-block-baseline-with-block-in-inline-001.html` | 4 of 12 | 5 of 12 |
| `caption-orthogonal-margin-in-table-block-axis.html` | 7 of 12 | 6 of 12 |
| `iframe-document-preserve.window.html` | 3 of 12 | 5 of 12 |
| `flexbox-align-self-baseline-horiz-001b.xhtml` | 0 of 12 | 0 of 12 |
| `moveBefore-range-iframe-crash.html` | 0 of 12 | 0 of 12 |

The last two each failed once here, and in the runs for `blocksbelowfloats` they failed some of the time both with and without that entry.

### Timings

Medians in ms over eight rounds, for 8,000 sections. The interval is for before/after. The [results](../bench/compare/blocksbesidefloats) have every round.

| Float | Change | Before | After | Ratio (95% interval) |
|---|---|---:|---:|---|
| Beside all sections | Append a section | 154 | 17.1 | 8.97 (8.71–9.19) |
| Beside all sections | Change the last text | 149 | 10.8 | 13.9 (13.1–15.3) |
| Beside all sections | Change a padding | 148 | 10.2 | 14.7 (13.5–15.1) |
| One in each section | Append a section | 227 | 121 | 1.89 (1.86–1.93) |
| One in each section | Change the last text | 224 | 114 | 1.96 (1.95–2) |
| One in each section | Change a padding | 222 | 114 | 1.95 (1.92–1.98) |

Peak memory falls from 515 to 412 MB with the float beside all sections, and from 532 to 468 MB with one in each.

A first set of 24 rounds has appends 4 to 5% slower after, without floats (0.959, 0.935–0.976) and with a small float at the top (0.948, 0.934–0.968). With that float, a change of text or padding was 3% slower. Another 24 rounds also ran a copy of the build before, to see how much the same program differs from itself:

| Float | Change | Copy of before | After |
|---|---|---|---|
| None | Append a section | 1.01 (0.98–1.06) | 0.976 (0.942–1.01) |
| None | Change the last text | 1.02 (1–1.02) | 0.985 (0.968–1.01) |
| 20px, at the top | Append a section | 1.02 (0.982–1.05) | 1.01 (0.959–1.06) |
| 20px, at the top | Change the last text | 0.982 (0.959–1.01) | 0.977 (0.955–0.989) |
| 20px, at the top | Change a padding | 0.978 (0.956–1.01) | 0.977 (0.967–0.991) |

So a cost of 2% or so can't be told from noise here, and a small one is possible. Peak memory is up to 1.4% higher on the other pages.

Building all boxes of 2,000 sections again shows no clear difference. Speedometer 3 over six rounds has a geometric mean of 1.001 for before/after across 32 suites, which range from 0.954 to 1.061.

## What is left

Blocks with floats inside and those that `clear` are still laid out each time.
