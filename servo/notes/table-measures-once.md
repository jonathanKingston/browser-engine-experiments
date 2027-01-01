# Measure the cells of a table once per layout

A table whose width isn't given is measured twice in each layout. Its container asks for its inline content sizes, for which it measures all cells, columns and rows. Laying out the table then did the same again, with the same results. Each cell keeps its own sizes, but a change of one cell still visited every cell of the table twice.

`Table::compute_inline_content_sizes` now leaves the measures on the `Table`, and `TableLayout::layout` takes them.

## What the measures depend on

| Input | What happens when it changes |
|---|---|
| Styles, contents, spans and the grid of cells | They can only change between two layouts. Each layout has a number, the measures carry it, and any other layout drops them. This also covers several layouts in one reflow, such as those for container queries, scrollbars and anchors. A layout of only the absolutely positioned boxes that changed (`LayoutRoot::try_layout`) doesn't start at the box tree, and gets a number of its own |
| Writing mode that the container passes in | Kept with the measures and compared |
| Collapsed borders | They follow from the table and the writing mode, and are kept with the measures |
| Fixed table layout | Only follows from the style of the table |
| Padding and border of the table, and the size of its container | The measures don't read them |
| Cells with an orthogonal flow | They are laid out to be measured, which replaces their fragments. A table with such a cell is measured again |
| First layout for `orthogonal` container queries | Isn't kept, because it records sizes while it measures |

Each layout takes the measures away. A table that is laid out twice in one layout, for example by a flex container, is measured again the second time.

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
| Width of a container query that restyles the cells, alone and with a change of text | Yes |
| Only the cells of a table that is absolutely positioned, or in an absolutely positioned block, flex container or grid, with and without a container query | Yes |
| Contents that are skipped by `content-visibility: hidden` | Yes |
| A style from a container query | Yes, with `container-type: inline-size` |
| An image that loads after the first layout, or changes to another one | Yes |
| A font that loads after the first layout | Yes |
| `nowrap` in quirks mode | No. Only follows from the document and an attribute of the cell, which rebuilds it |

An image or font that loads later starts a new layout, which has another number.

## Timings

Medians in ms of 12 paired rounds, on `inv-table.html`. Above 1 is faster. The interval is 95%.

| Table | Change | 1,000 rows before | After | Before/after | 4,000 rows before | After | Before/after |
|---|---|---:|---:|---:|---:|---:|---:|
| In the flow | Text of one number | 4.24 | 3.66 | 1.14 (1.06–1.18) | 20.7 | 18.3 | 1.12 (1.10–1.18) |
| | Padding of one cell | 4.13 | 3.50 | 1.18 (1.14–1.21) | 22.2 | 19.5 | 1.15 (1.06–1.21) |
| | One more row | 7.51 | 6.80 | 1.11 (1.04–1.17) | 35.3 | 32.8 | 1.07 (1.06–1.09) |
| | A wider cell | 15.1 | 14.9 | 1.01 (0.942–1.07) | 70.7 | 69.9 | 1.01 (0.983–1.02) |
| | The whole table again | 59.2 | 59.4 | 1.02 (0.962–1.04) | 324 | 333 | 0.978 (0.943–1.01) |
| Absolutely positioned | Text of one number | 4.92 | 4.36 | 1.10 (1.07–1.17) | 25.6 | 22.1 | 1.16 (1.06–1.18) |
| | Padding of one cell | 4.78 | 4.00 | 1.22 (1.12–1.30) | 25.7 | 22.7 | 1.14 (1.08–1.19) |
| | One more row | 7.85 | 6.96 | 1.12 (1.10–1.19) | 34.6 | 30.4 | 1.12 (1.05–1.16) |
| | A wider cell | 15.6 | 15.1 | 1.04 (0.978–1.09) | 75.7 | 71.7 | 1.03 (1.00–1.07) |
| Collapsed borders | Text of one number | 5.46 | 4.63 | 1.15 (1.11–1.30) | 27.7 | 23.5 | 1.17 (1.12–1.25) |
| | Padding of one cell | 5.27 | 4.46 | 1.21 (1.11–1.31) | 27.9 | 24.2 | 1.18 (1.13–1.25) |
| | One more row | 8.41 | 7.61 | 1.13 (1.03–1.24) | 40.1 | 35.4 | 1.12 (1.10–1.17) |
| | A wider cell | 16.8 | 16.4 | 1.06 (0.915–1.07) | 80.1 | 78.3 | 1.02 (0.993–1.07) |

The same binary against itself gives 0.948 to 1.05 in these rows. The first version gave 1.17 to 1.26 for one number or padding in a table in the flow, and 1.08 for a wider cell. These rounds don't confirm the gain for the wider cell.

These other results are from the first version, which had no new number for layouts of only absolutely positioned boxes: Speedometer, the usual 14,356 WPT pages, the 1,453 editing pages, and paragraphs, sections and inline boxes, whose timings don't change beyond noise.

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
| `table-measures-once.html`: 32 changes, each followed by a change of text, and late images and fonts, in 13 tables and 20 containers | 17,420 checked, none differs from a new copy | The same, with the same boxes |
| `servo_fuzz.py --relayout`, 400 pages of each of 9 kinds from seed 48000 | None fails | None fails |
| The same, 300 pages of each kind from seed 42000 | None fails | None fails |
| WPT, 1,885 pages of `css-tables`, `css-contain`, `css-conditional` and `css-position`, with separate processes | | One differs in the full run, and varies on both builds. See below |
| WPT, 1,453 pages of `editing`, `selection`, `input-events` and `html/editing`, first version | | None changes |
| WPT on the usual 14,356 pages, with separate processes, first version | | None changes for good in 12 more runs |

These are the WPT pages that differ in the run of all pages:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `flexbox-align-self-baseline-horiz-001a.xhtml` | fails | passes | 0 | 0 |
| `scroll-marker-focus-scroll-crash.html` | passes | fails | 0 | 0 |
| `event-listener-not-fully-active-navigated.html` | fails | passes | 3 | 4 |

`caption-orthogonal-margin-in-table-block-axis.html` also varies. It failed once in the run of `css-tables` on the new build, and in 2 of 71 repeats before and 5 of 71 after. The width of one caption is then that of the fallback font, and that of the next one is from Ahem. This isn't from keeping measures, which leave captions out. A font that arrives during a layout is used at once, so this layout has boxes with both fonts. A page with 1,500 such tables shows it on both builds, and the layout that follows is right for all of them. This is left for another entry.

## Upstream

Servo's main branch, read on 31 December 2026, also measures the table in both places. Drop this entry when that keeps the measures itself.
