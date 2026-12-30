# Table rows that keep their fragments

A small change in a large table laid out one cell, and then made new fragments for all rows and cells. The new ones had nothing cached, so their overflow and stacking contexts were built again as well. This is part of [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139). With the pending entry `keptrows`, a row uses its last fragment again if a new one would be the same.

## What it depends on

This was written before the code. Nothing marks a row as changed. Each time a table is laid out, everything that goes into the fragment of a row is compared with what the last one holds:

| A row fragment depends on | How it is checked |
|---|---|
| The box of the row, its style and flags | The fragment comes from that box, with the same style object and flags. |
| The size of the row | Compared |
| The cells that start in it | The same number, and each fragment is the only one of the box of its cell. |
| The contents of a cell | Its layout holds the same child fragments. |
| The place and size of a cell, also with spans and `position: relative` | Compared |
| Padding, borders, collapsed borders | Compared, and it must be the same kind of cell. |
| Vertical alignment and the baseline of the row | The contents are at the same place in the cell. |
| The baselines of a cell | Compared |
| `empty-cells`, and collapsed rows and columns | They are flags of the cell. |
| Backgrounds of the row, group, column and column group | The same shared styles. Their rectangles change with other rows, so they are updated in the kept fragment. |

These rows always get new fragments:
- Rows with absolutely positioned boxes, which have to be laid out again.
- Rows with cells whose writing mode is orthogonal to that of the table.
- Rows with cells that have columns.

**What the old state leaves behind:** nothing, as nothing new is stored. A changed cell clears the fragments of the cell, its row and its group, as before.

**What it needs:** a kept row also keeps its cached overflow. That is only right with [`overflowbetweenboxes`](overflow-between-boxes.md), as a cell has fragments that belong to no node.

When a cell has moved to the side or has another width, a column has changed. The other rows aren't compared then, since most of them can't be kept.

## Timings

Medians over 12 rounds on a 4-core Linux container, with [`inv-table.html`](../bench/compare/pages/inv-table.html). "Before" has all 46 entries that were pending on 30 December 2026, `overflowbetweenboxes` and `trackrepaint`. The [results](../bench/compare/keptrows) have every round.

| Rows | Change | Before | After | Before/after (95% interval) | Before/copy |
|---|---|---:|---:|---|---:|
| 100 | Change a number in the last row | 0.925 ms | 0.555 ms | 1.73 (1.59–1.88) | 1.01 |
| 100 | Change the padding of a cell | 0.8 ms | 0.425 ms | 1.88 (1.72–1.97) | 0.989 |
| 100 | Text that widens a column | 1.78 ms | 1.75 ms | 1.02 (0.931–1.06) | 1.03 |
| 100 | Append a row | 1.5 ms | 1.5 ms | 1 (0.952–1.05) | 1.01 |
| 100 | Build the table again | 5.47 ms | 5.3 ms | 1.02 (0.98–1.07) | 0.994 |
| 1,000 | Change a number in the last row | 8.02 ms | 4.12 ms | 1.88 (1.87–2.14) | 0.999 |
| 1,000 | Change the padding of a cell | 7.53 ms | 4.16 ms | 1.83 (1.77–1.93) | 0.997 |
| 1,000 | Text that widens a column | 17.2 ms | 17.7 ms | 0.958 (0.929–1.04) | 0.99 |
| 1,000 | Append a row | 10.6 ms | 11 ms | 0.96 (0.902–1.05) | 1.03 |
| 1,000 | Build the table again | 55.1 ms | 55 ms | 0.985 (0.956–1.06) | 1 |
| 4,000 | Change a number in the last row | 43.6 ms | 21.1 ms | 2.09 (1.89–2.3) | 0.933 |
| 4,000 | Change the padding of a cell | 41.5 ms | 21.2 ms | 1.92 (1.87–2.04) | 0.971 |
| 4,000 | Text that widens a column | 83.5 ms | 85.7 ms | 0.971 (0.886–1.04) | 0.989 |
| 4,000 | Append a row | 53.9 ms | 57.6 ms | 0.958 (0.89–1.11) | 0.969 |
| 4,000 | Build the table again | 311 ms | 320 ms | 0.945 (0.703–1.05) | 0.966 |
| 1,000, fixed columns | Change a number in the last row | 7.31 ms | 3.4 ms | 2.13 (2.02–2.25) | 1.02 |
| 1,000, fixed columns | Change the padding of a cell | 7.03 ms | 3.25 ms | 2.2 (1.95–2.29) | 1 |
| 1,000, fixed columns | Text that widens a column | 7.08 ms | 3.33 ms | 2.15 (1.92–2.24) | 0.961 |
| 1,000, fixed columns | Append a row | 9.8 ms | 9.56 ms | 1.03 (0.908–1.09) | 1.01 |
| 1,000, fixed columns | Build the table again | 53.2 ms | 54.5 ms | 1.02 (0.928–1.1) | 0.985 |
| 1,000, collapsed borders | Change a number in the last row | 9.47 ms | 5.3 ms | 1.81 (1.73–1.96) | 1.04 |
| 1,000, collapsed borders | Change the padding of a cell | 9.18 ms | 5.26 ms | 1.72 (1.63–1.82) | 1 |
| 1,000, collapsed borders | Text that widens a column | 18.7 ms | 20 ms | 0.99 (0.909–1.05) | 1.01 |
| 1,000, collapsed borders | Append a row | 12.3 ms | 12.7 ms | 1 (0.935–1.05) | 1.04 |
| 1,000, collapsed borders | Build the table again | 57.2 ms | 57.3 ms | 0.996 (0.958–1.01) | 1.02 |

- **An edit that changes the width of a column** lays out all cells of that column, so no row can be kept. With fixed columns, the width stays, and it gains as much as the others.
- **Appending a row** makes new boxes for all rows, which have no last fragment.
- Both look slower by up to 5%, and so does building the largest table again. Most intervals include 1. The first append with 1,000 rows is at 0.923 (0.897–0.975), and doesn't.
- **Memory** of the browser is about 4 MB higher in every case, also with 10 rows, so it doesn't grow with the table.

## Checks

| Check | Result |
|---|---|
| [`table-row-changes.html`](../bench/table-row-changes.html): 26 kinds of tables, each with every change and with a second one on top. Positions, sizes, overflow and hit tests are compared with a fresh layout. | None of 3,016 differs. They include other column widths, spans across kept rows, collapsed borders, baselines, percentage heights, groups that are hidden, collapsed, moved or added, and a table in columns. Printed pages are not tested, as this build can't print. |
| Screenshots of the same tables after 32 of the changes, against a fresh page | All 832 are the same. |
| [`overflow-between-boxes.html`](../bench/overflow-between-boxes.html) | None of 105 differs. |
| WPT on the usual 14,356 pages, with separate processes | None differs from the build with none of the three entries. |
| The same in one process | Four differ. None changes for good in 12 more runs. |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 28000 | The same five fail before and after. |

Failures in 12 repeats with separate processes, for the pages that ever failed. "Before" is the build with none of the three entries:

| Page | Before | After |
|---|---:|---:|
| `inline-block-baseline-with-block-in-inline-001.html` | 11 | 12 |
| `caption-orthogonal-margin-in-table-block-axis.html` | 8 | 10 |
| `event-listener-not-fully-active-navigated.html` | 5 | 4 |
| `grid-container-baseline-first-item-in-grid-order.html` | 0 | 1 |

All of them also fail now and then on older builds. The [note of the first entry](overflow-between-boxes.md#checks) says why the grid page varies. These are the four pages in one process:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `flexbox-align-self-baseline-horiz-001b.xhtml` | fails | passes | 0 | 0 |
| `scroll-marker-focus-scroll-crash.html` | fails | passes | 0 | 0 |
| `flexbox-align-self-horiz-001-block.xhtml` | passes | fails | 0 | 0 |
| `moveBefore-range-iframe-crash.html` | passes | fails | 12 | 12 |

Speedometer 3 is level: over 32 suites and five rounds, the geometric mean of before/after is 1.001. Five suites that were low in one of the comparisons then had 24 more rounds. They are at 0.962 to 1.05. Every interval includes 1, except for `TodoMVC-Lit`, which is faster at 1.05 (1.01–1.11).

Servo's main branch, read on 30 December 2026, makes new fragments for all rows. So there is no upstream change to use instead.
