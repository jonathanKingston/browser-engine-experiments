# Row spans that are cut to their row group

`rowspanattribute` fixes the second item of [issue 207](https://github.com/jonathanKingston/browser-engine-experiments/issues/207). The issue was traced through the source without a build. This note has what the builds show.

## What was wrong

A cell's row span ends at the last row of its row group, and `rowspan=0` means "to that row". Table construction replaces the span in the cell's box with that count. Two places then read the replaced value as if it were the attribute.

| Fault | Effect | From |
|---|---|---|
| `spans_match` compared the attribute with the cut span | A text change in a cell with `rowspan=0`, or with a span past the end of its row group, rebuilt every box in the table | Stage 327, `cellrebuild` |
| A cell box that is reused when the table is rebuilt kept the cut span | After a row is added, `rowspan=0` and `rowspan=99` stop one row short | The pinned Servo source |

The second fault was hidden by the first for these cells: the next text change rebuilt the table and repaired the span. Fixing only the comparison would have left the short span in place, so the entry fixes both. The box now keeps the attribute's value beside the used span, and a reused cell starts from the attribute's value again.

## The page

[`table-rowspan.html`](../bench/table-rowspan.html) checks itself. It builds tables of one to three rows whose first cell has `rowspan` 0, 1, 2, 3, 99 or 65534. It then adds and removes rows and row groups, changes the cell's text and sets `rowSpan`, in four orders. After each step the cell must be as tall as in a table built from scratch. It also times ten text changes in a cell of a 200-row table.

| Build | Heights that differ, of 450 | `rowspan=1` | `rowspan=200` | `rowspan=0` | `rowspan=201` | `rowspan=65534` |
|---|---:|---:|---:|---:|---:|---:|
| `base`, the pin without patches | 194 | 64 ms | 56 ms | 55 ms | 57 ms | 58 ms |
| `mediarecorder` | 54 | 82 ms | 88 ms | 118 ms | 114 ms | 113 ms |
| `rowspanattribute` | 0 | 81 ms | 81 ms | 81 ms | 82 ms | 83 ms |

The times are the best of five on a Linux x86-64 build with the quick settings, so compare them only with each other. A rebuilt table costs about 40% more here, where each of the other 200 cells holds 150 inline boxes. `rowspan=200` fits the table exactly and was never slow.

On `mediarecorder` all 54 wrong heights follow an added row.

The pin never rebuilds a table for a change inside a cell, so it has no slow case. It also ignores a changed `rowspan` until something else rebuilds the table, which stage 327 fixed and which accounts for most of its 194. Its heights after an added row are wrong in the same way as on `mediarecorder`: with two rows and `rowspan=0`, a third row leaves the cell 40 px tall where a new table gives 60 px.

## WPT

The pair runs 810 pages: `css/css-tables`, `css/CSS2/tables`, `html/semantics/tabular-data` and `html/rendering/non-replaced-elements/tables`. Both builds pass 739, with the same result for every assertion. No page there adds a row under a cut span and then reads a height.

## Changes from script

`scripts/servo_fuzz.py --relayout --kinds layout mixed --count 150` compares each page after its script changes with a layout from scratch. All 300 pages agree on both builds.

## Overlap

`tablespans`, also pending, changes how the DOM parses a span that is too big. It doesn't touch layout, and the two entries apply in either order.
