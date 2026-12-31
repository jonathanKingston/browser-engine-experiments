# Measure the cells of a table once per layout

A table whose width isn't given is measured twice in each layout. Its container asks for its inline content sizes, for which it measures all cells, columns and rows. Laying out the table then did the same again, with the same results. Each cell keeps its own sizes, but a change of one cell still visited every cell of the table twice.

`Table::compute_inline_content_sizes` now leaves the measures on the `Table`, and `TableLayout::layout` takes them.

## What the measures depend on

| Input | What happens when it changes |
|---|---|
| Styles, contents, spans and the grid of cells | They can only change between two layouts of the box tree. Each layout has a number, the measures carry it, and any other layout drops them. This also covers several layouts in one reflow, such as those for container queries, scrollbars and anchors |
| Writing mode that the container passes in | Kept with the measures and compared |
| Collapsed borders | They follow from the table and the writing mode, and are kept with the measures |
| Fixed table layout | Only follows from the style of the table |
| Padding and border of the table, and the size of its container | The measures don't read them |
| Cells with an orthogonal flow | They are laid out to be measured, which replaces their fragments. A table with such a cell is measured again |
| First layout for `orthogonal` container queries | Isn't kept, because it records sizes while it measures |

Each layout takes the measures away. A table that is laid out twice in one layout of the box tree, for example by a flex container, is measured again the second time.

A table that is measured but not laid out keeps its measures until the next time.

## What the size of a cell depends on

Nothing here changes how the size of one cell is measured, or how long it's kept. Each cell already kept its sizes until its style or contents changed. What is new is only how often the sizes of all cells are put together, which is now once in a layout instead of twice.

| Change | Tested in `table-measures-once.html` |
|---|---|
| Text, and adding or removing a cell, a row or an element with a size | Yes |
| Width, height, padding, border, font, writing mode and `display` of the cell | Yes |
| Percentages for width and padding of a cell, and for columns | Yes |
| Spans of columns and rows | Yes |
| `table-layout`, `border-collapse`, `border-spacing`, width, font and writing mode of the table | Yes |
| Width, font and writing mode of the container | Yes |
| Contents that are skipped by `content-visibility: hidden` | Yes |
| A style from a container query | Yes, with `container-type: inline-size` |
| An image that loads after the first layout, or changes to another one | Yes |
| A font that loads after the first layout | Yes |
| `nowrap` in quirks mode | No. Only follows from the document and an attribute of the cell, which rebuilds it |

An image or font that loads later starts a new layout, which has another number.

## Timings

Medians in ms of 12 paired rounds, on the pages `inv-table.html` with 1,000 and 4,000 rows. Above 1 is faster. The interval is 95%.

| Change | 1,000 rows before | After | Before/after | 4,000 rows before | After | Before/after |
|---|---:|---:|---:|---:|---:|---:|
| Text of one number | 4.12 | 3.46 | 1.26 (1.15–1.43) | 19.0 | 16.2 | 1.17 (1.13–1.22) |
| Padding of one cell | 3.99 | 3.29 | 1.25 (1.13–1.34) | 19.9 | 16.0 | 1.24 (1.19–1.29) |
| One more row | 7.13 | 6.42 | 1.19 (1.13–1.25) | 32.7 | 29.2 | 1.09 (1.07–1.17) |
| A wider cell | 14.1 | 13.2 | 1.08 (1.01–1.14) | 68.1 | 62.7 | 1.08 (1.06–1.11) |
| The whole table again | 60.2 | 59.4 | 1.04 (0.996–1.14) | 321 | 320 | 1.01 (0.952–1.09) |

An identical copy of the build before gives 0.965 to 1.02 in these rows. Paragraphs with changing widths, small changes in 2,000 sections and 6,000 inline boxes don't differ beyond that noise.

Speedometer 3, before/after over 32 tests in five rounds, is 0.994. An identical copy of the build before gives 0.999. Four tests looked slowest there, and ran 20 more rounds:

| Test | Five rounds | 20 rounds | Identical copy, 20 rounds |
|---|---:|---:|---:|
| `TodoMVC-WebComponents-Complex-DOM` | 0.893 | 0.992 (0.968–1.01) | 1.00 (0.954–1.02) |
| `TodoMVC-Angular` | 0.933 | 1.00 (0.971–1.02) | 0.994 (0.988–1.01) |
| `Editor-CodeMirror` | 0.940 | 0.980 (0.944–1.03) | 1.00 (0.976–1.02) |
| `React-Stockcharts-SVG` | 0.947 | 1.01 (0.996–1.03) | 0.999 (0.991–1.03) |

None differs beyond noise.

## Tests

| Test | Before | After |
|---|---|---|
| `table-measures-once.html`: 29 changes, each followed by a change of text, and late images and fonts, in 11 tables and 12 containers | 8,052 checked, none differs from a new copy | The same, with the same boxes |
| `servo_fuzz.py --relayout`, 400 pages of each of 9 kinds from seed 48000 | None fails | None fails |
| The same, 300 pages of each kind from seed 42000 | None fails | None fails |
| WPT, 1,453 pages of `editing`, `selection`, `input-events` and `html/editing` | | None changes |
| WPT on the usual 14,356 pages, with separate processes | | None changes for good in 12 more runs |

These are the WPT pages that differ in the run of all pages:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `flexbox-align-self-baseline-horiz-001a.xhtml` | fails | passes | 0 | 0 |
| `scroll-marker-focus-scroll-crash.html` | passes | fails | 0 | 0 |
| `event-listener-not-fully-active-navigated.html` | fails | passes | 3 | 4 |

The measured build has the new field of `LayoutContext` two fields higher than the patch, which avoids a conflict with another entry.

## Upstream

Servo's main branch, read on 31 December 2026, also measures the table in both places. Drop this entry when that keeps the measures itself.
