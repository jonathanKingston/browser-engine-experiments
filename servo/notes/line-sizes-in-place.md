# Sizes of lines that are updated in place

Text that widens a column of a large table is laid out again in every row. A profile of that showed one tiny function with 9% of the time. It takes the larger of two line sizes, runs several times for each word, and made a new value each time. The patch `alignedsubtrees` had added a list to these sizes, which is almost always empty, but was made anew as well. With the pending entry `linesizes`, the size is updated in place. This is part of [#139](https://github.com/jonathanKingston/skim-engine/issues/139).

## What it depends on

Nothing new, so no change needs to trigger layout that didn't before. The result is the same for every pair of sizes:
- the largest height, bottom-aligned size and content area
- the layout bounds of either side if the other has none, else the largest of both
- the aligned subtrees of the left side, merged with those of the right side in the same order

## Timings

Medians in ms over 12 rounds on a 4-core Linux container, with [`inv-textwidth.html`](../bench/compare/pages/inv-textwidth.html), [`inv-table.html`](../bench/compare/pages/inv-table.html), [`inv-incr.html`](../bench/compare/pages/inv-incr.html) and [`inv-inline.html`](../bench/compare/pages/inv-inline.html). "Before" has all 59 entries that were pending on 31 December 2026. The [results](../bench/compare/linesizes) have every round.

| Page | Change | Before | After | Before/after (95% interval) | Before/copy |
|---|---|---:|---:|---|---:|
| 1,000 paragraphs | Another width, plain text | 14.5 | 13.2 | 1.11 (1.08–1.13) | 1 |
| 1,000 paragraphs | Another width, every seventh word in a box | 41.5 | 39.7 | 1.06 (0.998–1.1) | 1.01 |
| 1,000 paragraphs | The same, with boxes aligned to the line | 44 | 42.4 | 1.04 (1.02–1.07) | 0.998 |
| 1,000 rows | Number in the last row | 4.04 | 3.98 | 1.02 (0.996–1.07) | 1.02 |
| 1,000 rows | Padding in the middle | 4.13 | 4.07 | 1.02 (0.993–1.11) | 1.02 |
| 1,000 rows | Text that widens a column | 17.7 | 16.8 | 1.05 (0.981–1.11) | 0.971 |
| 1,000 rows | Append a row | 6.36 | 6.3 | 0.998 (0.949–1.09) | 0.99 |
| 1,000 rows | Build the table again | 56 | 55.4 | 1.01 (0.965–1.06) | 0.987 |
| 4,000 rows | Number in the last row | 18.7 | 18.8 | 0.983 (0.93–1.12) | 0.988 |
| 4,000 rows | Padding in the middle | 19.1 | 19 | 1 (0.971–1.08) | 1.05 |
| 4,000 rows | Text that widens a column | 85.4 | 79.4 | 1.06 (1.02–1.12) | 0.993 |
| 4,000 rows | Append a row | 30.3 | 30.9 | 1.01 (0.948–1.07) | 1.04 |
| 4,000 rows | Build the table again | 319 | 314 | 1.02 (0.998–1.07) | 1.01 |
| 2,000 sections | Append a section | 1.28 | 1.19 | 1.09 (1.03–1.13) | 1.07 |
| 2,000 sections | Text of the first section | 0.81 | 0.785 | 1.04 (0.97–1.11) | 1.02 |
| 2,000 sections | Text of the last section | 0.8 | 0.775 | 1.05 (0.987–1.1) | 1.04 |
| 2,000 sections | Padding in the middle | 1.07 | 1.03 | 1.04 (1.02–1.08) | 1.04 |
| 6,000 inline boxes | Build | 116 | 112 | 1.05 (1.02–1.08) | 1.03 |
| 6,000 inline boxes | Another width | 25.5 | 23.1 | 1.1 (1.06–1.13) | 1.03 |

- **Text at another width** gains the most, and so does text that widens a column of a large table.
- **Sections** look faster too, but the copy does nearly as much, so that is mostly noise.
- Nothing is slower beyond its interval. The lowest is a number in 4,000 rows, at 0.983.

## Checks

| Check | Before | After |
|---|---|---|
| [`line-sizes.html`](../bench/line-sizes.html): lines with all pairs of 12 alignments and 13 other styles, next to and inside of each other, at three widths. Each is compared with a fresh layout. | None of 5,616 differs | None differs |
| The checksum of its 314,496 positions and sizes | 2045353398 | The same |
| Both again in quirks mode, with `?quirks` | None differs, 1346820625 | The same |
| `servo_fuzz.py --relayout`, 2,700 pages each from seeds 36000 and 38000 | `mixed-36236` fails, `edit-38190` hangs | `mixed-36236` fails |
| WPT on the usual 14,356 pages, with separate processes and in one process | | None changes for good in 12 more runs |

- `mixed-36236` has two stable layouts, with and without a scrollbar, as the [note on row boxes](kept-row-boxes.md#checks) says.
- `edit-38190` isn't a hang, but slow drawing. Every element has a shadow of 100 million px and a blur of a million px. It takes 0.4 s or 10 to 42 s in 40 runs of the new build, depending on whether a state in between is drawn, and always ends. The fuzzer waits for 15 s. Mesa's software renderer takes that time, not layout.

[Every WPT result](../pending/linesizes/focused.json.gz) is with separate processes. These pages differ:

| Page | Mode | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---|---:|---:|
| `inline-block-baseline-with-block-in-inline-001.html` | separate | fails | passes | 11 | 11 |
| `flexbox-align-self-baseline-horiz-001b.xhtml` | separate | fails | passes | 0 | 0 |
| `caption-orthogonal-margin-in-table-block-axis.html` | separate | passes | fails | 9 | 9 |
| `event-listener-not-fully-active-navigated.html` | separate | fails | fails | 1 | 1 |
| `moveBefore-range-iframe-crash.html` | separate | fails | passes | 0 | 0 |
| `inline-block-baseline-with-block-in-inline-001.html` | one | fails | passes | 8 | 11 |
| `moveBefore-range-iframe-crash.html` | one | fails | passes | 0 | 0 |

All of them also vary between runs of older builds, as the [note on row boxes](kept-row-boxes.md#checks) and the ones before it show. `event-listener-not-fully-active-navigated.html` fails one subtest in both full runs, but not the same one.

Speedometer 3 is level: over 32 suites and five rounds, the geometric mean of before/after is 0.995, and 1.001 for a build against a copy of itself. The three lowest suites and `Editor-CodeMirror` then had 24 more rounds. They are at 0.978 to 1.02, and every interval includes 1.

Servo's main branch, read on 31 December 2026, also makes a new value each time, but its sizes have no list. So this belongs to `alignedsubtrees`, and can become a part of it.
