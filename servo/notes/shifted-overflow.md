# Overflow of boxes that only move

Changing the padding of one section near the top of a long page moves all sections below it. Each of them forgot the cached size of its contents, and it was calculated again, although only the position had changed. With 8,000 sections, that was 39% of the time. With the pending entry `shiftedoverflow`, the cached rectangle is shifted instead. This is part of [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139).

## What it depends on

This was written before the code. The cached scrollable overflow of a fragment is in the coordinates of its parent. If the fragment gets another position and nothing else changes, it can be shifted by the same distance:

| It is made of | When only the position changes |
|---|---|
| The padding box, less hanging white space | Moves with the box |
| The overflow of each child, which is stored relative to this box | Moves with the box |
| Transforms and `offset-path` of children | They use the size, padding, border and radii of this box, not its position. |
| What a scroll container can reach, and `overflow-clip-margin` | Edges of the same padding box |
| Padding around the contents, grid tracks, margins | Relative to the box |
| The transform and the sticky shift of the box itself | Not part of the cached value |

It is calculated again, as before, if:
- the size changes
- the value was already cleared, as something inside changed
- it is empty. Collapsed table cells and lines without contents give an empty rectangle at zero, wherever they are.
- it is, or the move is, longer than a quarter of the largest length (about 4.5 million px). Coordinates are cut off at the largest length, and that doesn't move.

A test build without the last two exceptions gets 6 of the 6,721 comparisons below wrong. All of them have lengths near the limit, so that exception is needed. No case needs the one for empty rectangles. It is a precaution and costs little, as an empty rectangle mostly has few contents.

## Timings

Medians in ms over 12 rounds on a 4-core Linux container, with [`inv-incr.html`](../bench/compare/pages/inv-incr.html) and [`inv-table.html`](../bench/compare/pages/inv-table.html). "Before" has all 57 entries that were pending on 31 December 2026. The [results](../bench/compare/shiftedoverflow) have every round.

| Page | Change | Before | After | Before/after (95% interval) | Before/copy |
|---|---|---:|---:|---|---:|
| 500 sections | Append a section | 0.395 | 0.4 | 1.02 (0.951–1.07) | 0.964 |
| 500 sections | Text of the first section | 0.21 | 0.21 | 1 (0.915–1.11) | 1.05 |
| 500 sections | Text of the last section | 0.195 | 0.2 | 1 (0.95–1.06) | 1 |
| 500 sections | Padding in the middle | 0.37 | 0.29 | 1.28 (1.17–1.34) | 1 |
| 2,000 sections | Append a section | 1.12 | 1.21 | 0.956 (0.918–1.03) | 0.955 |
| 2,000 sections | Text of the first section | 0.75 | 0.785 | 0.98 (0.905–1.03) | 0.976 |
| 2,000 sections | Text of the last section | 0.74 | 0.785 | 0.961 (0.9–1.03) | 0.988 |
| 2,000 sections | Padding in the middle | 1.24 | 1.06 | 1.18 (1.14–1.33) | 1.02 |
| 8,000 sections | Append a section | 4.55 | 4.27 | 1.07 (0.953–1.13) | 1.06 |
| 8,000 sections | Text of the first section | 2.8 | 2.6 | 1.03 (0.963–1.12) | 1.01 |
| 8,000 sections | Text of the last section | 2.8 | 2.6 | 1 (0.969–1.11) | 1 |
| 8,000 sections | Padding in the middle | 4.96 | 3.76 | 1.27 (1.19–1.4) | 1.01 |
| 1,000 rows | Number in the last row | 3.88 | 3.92 | 0.959 (0.934–1.04) | 0.975 |
| 1,000 rows | Padding in the middle | 4.21 | 4.05 | 1.01 (0.96–1.06) | 0.992 |
| 1,000 rows | Text that widens a column | 17.1 | 17.5 | 0.982 (0.962–1) | 1 |
| 1,000 rows | Append a row | 11 | 11 | 0.969 (0.939–1.06) | 0.992 |
| 1,000 rows | Build the table again | 55 | 55.8 | 0.97 (0.944–1.01) | 0.996 |
| 4,000 rows | Number in the last row | 19.8 | 19.5 | 1.01 (0.936–1.11) | 1.01 |
| 4,000 rows | Padding in the middle | 20.4 | 19.8 | 1.06 (0.97–1.14) | 1.02 |
| 4,000 rows | Text that widens a column | 87.3 | 88 | 0.991 (0.966–1.02) | 0.997 |
| 4,000 rows | Append a row | 60.7 | 61.6 | 0.978 (0.955–1.03) | 1.03 |
| 4,000 rows | Build the table again | 323 | 321 | 0.989 (0.944–1.02) | 0.99 |

- **Text and appends** don't move other sections, and nothing changes for them.
- **Tables** gain little or nothing. After a change of padding, the 4,000 rows are at 1.06, but the interval includes 1.
- The slowest is an append to 2,000 sections, at 0.956. Its interval includes 1, like all others that are below 1.

## Checks

| Check | Before | After |
|---|---|---|
| [`shifted-overflow.html`](../bench/shifted-overflow.html): 47 kinds of contents move in 11 kinds of containers, in 13 steps. Some steps also change the contents, or move them up to 30 million px. Each step is compared with a fresh layout. | None of 6,721 differs | None differs |
| [`overflow-between-boxes.html`](../bench/overflow-between-boxes.html), [`unvisited-boxes.html`](../bench/unvisited-boxes.html), [`table-row-changes.html`](../bench/table-row-changes.html), [`append-children.html`](../bench/append-children.html), [`block-changes.html`](../bench/block-changes.html) and [`moved-absolute-overflow.html`](../bench/moved-absolute-overflow.html) | | None differs from a fresh layout |
| [`moved-overflow.html`](../bench/moved-overflow.html) | One of 24 has another number than the page expects. A fresh layout has the same number. | The same |
| `servo_fuzz.py --relayout`, 2,700 pages each from seeds 30000 and 34000 | None fails | None fails |
| WPT on the usual 14,356 pages, with separate processes and in one process | | None changes for good in 12 more runs |

[Every WPT result](../pending/shiftedoverflow/focused.json.gz) is with separate processes. These pages differ:

| Page | Mode | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---|---:|---:|
| `inline-block-baseline-with-block-in-inline-001.html` | separate | fails | passes | 8 | 12 |
| `flexbox-align-self-horiz-001-block.xhtml` | separate | passes | fails | 0 | 0 |
| `event-listener-not-fully-active-navigated.html` | separate | fails | fails | 5 | 3 |
| `moveBefore-legend-input-crash.html` | separate | passes | fails | 0 | 0 |
| `caption-orthogonal-margin-in-table-block-axis.html` | one | passes | fails | 9 | 9 |

All of them also vary between runs of older builds, as the [note on table rows](kept-table-rows.md#checks) and the ones before it show. `event-listener-not-fully-active-navigated.html` fails one subtest in the full run before, and two in the one after.

Speedometer 3 is level: over 32 suites and five rounds, the geometric mean of before/after is 1.001, and 0.997 for a build against a copy of itself. The lowest suites are `TodoMVC-Preact-Complex-DOM` at 0.902 and `Editor-CodeMirror` at 0.928. The copy has them at 0.945 and 0.939.
