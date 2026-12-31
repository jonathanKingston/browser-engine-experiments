# Table rows that keep their boxes

Appending a row to a large table took twice as long as it had to. The pending entry [`keptrows`](kept-table-rows.md) keeps the fragments of rows that didn't change, but a new row makes the table build its boxes again, and rows without a last fragment have nothing to keep. With the pending entry `keptrowboxes`, the rows keep their boxes as well. This is part of [#139](https://github.com/jonathanKingston/skim-engine/issues/139).

## What it depends on

This was written before the code. When the box tree of a table is built again, for example after a row is appended, cells, columns and captions already keep their boxes, but rows get new ones. A new box has no last fragment, so `keptrows` can't keep it. A row can keep its box as follows:

| The box of a row holds | How it stays right |
|---|---|
| The place in its group and in the document | Set again each time |
| The style, also for the backgrounds that cells paint | The box is only kept if it has the same style object. |
| The flags | Compared |
| The last fragment | Every layout of the table compares it with everything that goes into a new one, as in `keptrows`. |
| Its cells | Not stored in the row. The contents of the row are still visited, and each cell takes its own box. |

A changed child of the row, or another `display`, already forgets the box of the row before this.

Row groups and column groups still get new boxes, with a new container for the style of their backgrounds. A kept cell has the old one, and would miss later changes. So it is given the current containers each time, as it already was for the rectangles of the backgrounds. The styles don't have to be the same, as they are only read to build the display list, which always happens after a layout.

Without the last part, no row is kept in a table with row groups. The HTML parser always makes one. The first build of this entry showed that: it was correct, but not faster.

## Timings

Medians in ms over 12 rounds on a 4-core Linux container, with [`inv-incr.html`](../bench/compare/pages/inv-incr.html) and [`inv-table.html`](../bench/compare/pages/inv-table.html). "Before" has all 58 entries that were pending on 31 December 2026. The [results](../bench/compare/keptrowboxes) have every round.

| Page | Change | Before | After | Before/after (95% interval) | Before/copy |
|---|---|---:|---:|---|---:|
| 500 sections | Append a section | 0.46 | 0.375 | 1.18 (1.05–1.46) | 0.893 |
| 500 sections | Text of the first section | 0.25 | 0.215 | 1.17 (0.955–1.43) | 0.858 |
| 500 sections | Text of the last section | 0.2 | 0.19 | 1.08 (0.904–1.39) | 0.913 |
| 500 sections | Padding in the middle | 0.335 | 0.285 | 1.15 (0.962–1.54) | 0.951 |
| 2,000 sections | Append a section | 1.23 | 1.23 | 1.02 (0.9–1.05) | 0.99 |
| 2,000 sections | Text of the first section | 0.795 | 0.8 | 1 (0.909–1.08) | 0.974 |
| 2,000 sections | Text of the last section | 0.78 | 0.8 | 0.944 (0.801–1.05) | 0.96 |
| 2,000 sections | Padding in the middle | 1.06 | 1.06 | 1.01 (0.944–1.04) | 0.986 |
| 8,000 sections | Append a section | 4.88 | 4.94 | 0.988 (0.904–1.09) | 1.01 |
| 8,000 sections | Text of the first section | 2.63 | 2.67 | 0.991 (0.865–1.12) | 0.955 |
| 8,000 sections | Text of the last section | 2.61 | 2.68 | 0.96 (0.885–1.08) | 0.977 |
| 8,000 sections | Padding in the middle | 3.8 | 3.98 | 0.982 (0.883–1.08) | 0.951 |
| 1,000 rows | Number in the last row | 4 | 3.98 | 0.992 (0.915–1.09) | 0.948 |
| 1,000 rows | Padding in the middle | 3.88 | 3.81 | 0.995 (0.951–1.1) | 0.99 |
| 1,000 rows | Text that widens a column | 18.2 | 18.7 | 0.975 (0.939–1.04) | 0.984 |
| 1,000 rows | Append a row | 11.8 | 6.52 | 1.81 (1.56–1.95) | 1.02 |
| 1,000 rows | Build the table again | 59.2 | 58.5 | 1.02 (0.883–1.05) | 0.986 |
| 4,000 rows | Number in the last row | 20.5 | 20.9 | 0.967 (0.887–1.08) | 0.999 |
| 4,000 rows | Padding in the middle | 20.4 | 21.6 | 0.928 (0.81–0.973) | 1.01 |
| 4,000 rows | Text that widens a column | 89.9 | 89.9 | 0.99 (0.878–1.02) | 1 |
| 4,000 rows | Append a row | 63.3 | 32.6 | 1.92 (1.84–2.02) | 1.03 |
| 4,000 rows | Build the table again | 328 | 326 | 0.991 (0.917–1.02) | 1 |

- **Other changes** gain nothing. A padding in the table of 4,000 rows is at 0.928 here, and its interval leaves out 1. In 24 more rounds it is at 0.986 (0.949–1.04), and appending a row at 1.9 (1.87–1.99).
- **Sections** have no tables. Appending one to 500 sections is at 1.18 here, but the copy is at 0.893, so that is noise.
- **An appended row** still takes longer than a changed number, 6.52 ms against 3.98 with 1,000 rows, as the table still visits every cell to build its boxes.

## Checks

| Check | Before | After |
|---|---|---|
| [`table-row-changes.html`](../bench/table-row-changes.html): 26 kinds of tables, each with every change and with a second one on top, against a fresh layout. 11 changes are new. They append rows and then change colors, spans or widths, or move rows to another group or table. | None of 3,588 differs | None differs |
| Screenshots of the same tables after 21 changes that add, move or color rows, against a fresh page | | All 546 are the same |
| [`shifted-overflow.html`](../bench/shifted-overflow.html), [`overflow-between-boxes.html`](../bench/overflow-between-boxes.html), [`unvisited-boxes.html`](../bench/unvisited-boxes.html), [`append-children.html`](../bench/append-children.html) and [`block-changes.html`](../bench/block-changes.html) | | None differs from a fresh layout |
| `servo_fuzz.py --relayout`, 2,700 pages each from seeds 34000 and 36000 | `mixed-36236` fails | The same one fails |
| WPT on the usual 14,356 pages, with separate processes and in one process | | None changes for good in 12 more runs |

`mixed-36236` also fails on builds without the last two entries. It has two stable layouts, one with a scrollbar and one without, as the scrollbar makes the text wrap onto more lines. It passes with `scrollbar-width: none`.

[Every WPT result](../pending/keptrowboxes/focused.json.gz) is with separate processes. These pages differ:

| Page | Mode | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---|---:|---:|
| `inline-block-baseline-with-block-in-inline-001.html` | separate | passes | fails | 12 | 12 |
| `flexbox-align-self-baseline-horiz-001b.xhtml` | separate | passes | fails | 0 | 0 |
| `flexbox-align-self-horiz-001-block.xhtml` | separate | fails | passes | 0 | 0 |
| `scroll-marker-in-display-none-column-crash.html` | separate | passes | fails | 0 | 0 |
| `event-listener-not-fully-active-navigated.html` | separate | fails | fails | 7 | 6 |
| `moveBefore-legend-input-crash.html` | separate | fails | passes | 0 | 0 |
| `moveBefore-range-iframe-crash.html` | separate | passes | fails | 12 | 12 |
| `inline-block-baseline-with-block-in-inline-001.html` | one | passes | fails | 10 | 11 |
| `caption-orthogonal-margin-in-table-block-axis.html` | one | fails | passes | 11 | 6 |

All of them also vary between runs of older builds, as the notes on [table rows](kept-table-rows.md#checks), [their backgrounds](changed-track-backgrounds.md#checks) and [overflow](shifted-overflow.md#checks) show. `event-listener-not-fully-active-navigated.html` fails two subtests in the full run before, and one in the one after.

Speedometer 3 is level: over 32 suites and five rounds, the geometric mean of before/after is 0.995, and 1.014 for a build against a copy of itself. Five suites, the low ones among them, then had 24 more rounds. Four are at 0.981 to 1.02, and their intervals include 1. `Editor-CodeMirror` was at 0.937 (0.918–0.975). It has no tables, so it had 40 more rounds with two copies of the new build. They are at 0.976 (0.942–1.01) and 0.99 (0.955–1.03), so nothing points to a real difference.

Servo's main branch, read on 31 December 2026, makes a new box for every row. So there is no upstream change to use instead.
