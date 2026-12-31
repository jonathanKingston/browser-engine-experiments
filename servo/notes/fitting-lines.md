# Lines of text that still fit

Text that widens a column of a table made Servo lay out the text of every cell in that column again, a third of the time in a table of 4,000 rows. Most of those lines come out the same, because their text fitted before and still does. With the pending entry `fittinglines`, such a box keeps its lines, and only the line boxes get the new width. This is part of [#139](https://github.com/jonathanKingston/skim-engine/issues/139).

## What it depends on

Without floats, the layout of lines only uses the width for a few questions of the kind "does this fit?". Each of them now notes the size that had to fit. If everything fitted at the old width, everything also fits at any width that is at least the largest of those sizes. All answers are then the same, and so is the layout. If anything did not fit, the lines are only kept for the same width, as before.

What else could make a line depend on the width:

| What | What happens | In the test page |
|---|---|---|
| Wrapping, long words, `overflow-wrap`, `word-break`, `white-space` | Notes the size | Yes |
| Hyphens, soft hyphens, `hyphens: auto` | Notes the size with the hyphen | Yes |
| Spaces and punctuation that hang at the end, `text-overflow` | Notes the size of the line. All of them only matter if it doesn't fit. | Yes |
| Tabs, `text-indent` with a length, forced line breaks | Don't depend on the width | Yes |
| `text-indent` with a percentage | Never kept for another width | Yes |
| `text-align` and `text-align-last` other than the left edge, justified last lines | Never kept. Other lines are only justified if they wrap, and then nothing is kept. | Yes |
| Right-to-left text or boxes, vertical writing modes | Never kept | Yes |
| Boxes in the line: inline boxes, images, floats, absolutely positioned boxes, ruby. Their percentages use the width too. | Never kept | Yes |
| Floats beside the box | Only boxes that establish a formatting context keep lines, and floats outside don't reach into them | Fuzzer |
| `text-wrap: balance`, `line-clamp`, columns, `::first-line`, `::first-letter` | Never kept | Yes |
| `align-content` that moves the lines of a block | Never kept. Table cells move their contents later. | Yes |
| MathML, form controls, marquees, legends | Never kept | Fuzzer |
| A scrollbar that appears or goes away | Is another width | Yes |

- **Everything else** that a kept layout depends on is still compared, such as the height that percentages use. Changes to the text, its style or its fonts already mark the layout as out of date, for the same width too.
- **New line boxes:** the lines get new fragments with the new width, and share the text in them with the old ones. The box itself is made anew, so what was kept for it with the old lines is dropped.

## Timings

Medians in ms over 12 rounds on a 4-core Linux container. "Before" has all 60 entries that were pending on 31 December 2026. The [results](../bench/compare/fittinglines) have every round. The pages are those of the [note on line sizes](line-sizes-in-place.md#timings).

| Page | Change | Before | After | Before/after (95% interval) | Before/copy |
|---|---|---:|---:|---|---:|
| 1,000 rows | Number in the last row | 4.12 | 3.94 | 1.05 (1.02–1.09) | 1.03 |
| 1,000 rows | Padding in the middle | 4.12 | 3.88 | 1.06 (1.02–1.12) | 1.02 |
| 1,000 rows | Text that widens a column | 17.4 | 11.8 | 1.45 (1.37–1.54) | 0.988 |
| 1,000 rows | Append a row | 6.5 | 6.38 | 1.02 (1–1.1) | 0.992 |
| 1,000 rows | Build the table again | 56.4 | 56.1 | 1.02 (0.954–1.05) | 0.99 |
| 4,000 rows | Number in the last row | 18.7 | 17.7 | 1.05 (1.01–1.07) | 0.957 |
| 4,000 rows | Padding in the middle | 18.3 | 17.1 | 1.08 (1.02–1.12) | 0.972 |
| 4,000 rows | Text that widens a column | 83.2 | 62.9 | 1.32 (1.31–1.33) | 1.03 |
| 4,000 rows | Append a row | 30.4 | 29.1 | 1.02 (0.994–1.1) | 1.03 |
| 4,000 rows | Build the table again | 313 | 311 | 1.02 (0.98–1.04) | 0.995 |
| 1,000 paragraphs | Another width, plain text | 14.1 | 13.7 | 1.01 (0.961–1.06) | 0.993 |
| 1,000 paragraphs | Another width, every seventh word in a box | 42 | 42.2 | 0.984 (0.963–1.03) | 1.02 |
| 1,000 paragraphs | The same, with boxes aligned to the line | 46 | 45 | 1.05 (0.976–1.07) | 1.03 |
| 2,000 sections | Padding in the middle | 1.04 | 1.06 | 1 (0.925–1.09) | 1.01 |
| 2,000 sections | Append a section | 1.21 | 1.18 | 0.992 (0.942–1.09) | 1.02 |
| 2,000 sections | Text of the first section | 0.8 | 0.78 | 1.05 (0.916–1.08) | 1.03 |
| 2,000 sections | Text of the last section | 0.78 | 0.76 | 1.02 (0.941–1.09) | 1.01 |
| 6,000 inline boxes | Build | 114 | 116 | 0.994 (0.933–1.01) | 0.994 |
| 6,000 inline boxes | Another width | 25.2 | 25 | 1.01 (0.991–1.03) | 1.02 |

- **Text that widens a column** gains the most.
- **A number in the last row** gains a little, because digits are kerned. A column of numbers can then get a slightly different width with each number.
- **Other pages** don't use this. Blocks in the same formatting context as their parent, such as paragraphs, don't keep lines for another width yet.
- Nothing is slower beyond its interval. The lowest is text with inline boxes at another width, at 0.984 (0.963–1.03).

## Checks

| Check | Before | After |
|---|---|---|
| [`fitting-lines.html`](../bench/fitting-lines.html): 22 texts with 40 styles in 8 kinds of boxes, at 15 widths and with 9 other changes in between. Each is compared with a fresh layout: boxes, pieces of text, and hit testing. | 3 of 133,608 differ | The same 3 |
| The checksums of all results | | The same for each kind of box |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 40000 | All fine | All fine |
| The same from seed 42000. On the build before, only the page that fails. | `edit-42128` fails | `edit-42128` fails |
| WPT on the usual 14,356 pages, with separate processes and in one process | | None changes for good in 12 more runs |

- The three cases have a scrollbar, and two stable layouts with and without it, as the [note on row boxes](kept-row-boxes.md#checks) says.
- `edit-42128` panics in an editing command, in 3 of 3 runs on both builds. That has nothing to do with layout, and gets an entry of its own.
- The page leaves out a float after the last line of `line-clamp`. It keeps its old fragments when it goes away, on both builds.

[Every WPT result](../pending/fittinglines/focused.json.gz) is with separate processes. These pages differ:

| Page | Mode | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---|---:|---:|
| `inline-block-baseline-with-block-in-inline-001.html` | separate | passes | fails | 12 | 12 |
| `counter-reset-reversed-siblings-003.html` | separate | passes | fails | 0 | 0 |
| `scroll-marker-in-display-none-column-crash.html` | separate | fails | passes | 0 | 0 |
| `caption-orthogonal-margin-in-table-block-axis.html` | separate | fails | passes | 9 | 7 |
| `event-listener-not-fully-active-navigated.html` | separate | fails | passes | 4 | 4 |
| `moveBefore-iframe-crash.html` | separate | passes | fails | 0 | 0 |
| `moveBefore-range-iframe-crash.html` | separate | passes | fails | 12 | 12 |
| `flexbox-align-self-baseline-horiz-001b.xhtml` | one | passes | fails | 0 | 0 |
| `scroll-marker-focus-scroll-crash.html` | one | passes | fails | 0 | 0 |
| `moveBefore-range-iframe-crash.html` | one | passes | fails | 12 | 12 |

`counter-reset-reversed-siblings-003.html` failed because the WebDriver server panicked before the page loaded. It unwraps an error if a window is gone (`NoSuchWindow`). The others also vary between runs of older builds, as the [note on row boxes](kept-row-boxes.md#checks) and the ones before it show.

Speedometer 3 is level: over 32 suites and five rounds, the geometric mean of before/after is 1.001, and 1.007 for a build against a copy of itself.

Servo's main branch, read on 31 December 2026, also keeps a layout only for the same width.
