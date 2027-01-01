# Keeping blocks that are formatting contexts

`inflowcontexts` is another part of [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139). An ordinary block keeps its last layout if nothing in it changed. A block with `display: flow-root`, `overflow: hidden`, `flex` or `grid` only kept its contents. Its own sizes and margins were worked out again after every change on the page, and it got a new fragment. That also drops the overflow and the part of the stacking context tree that were saved for the old fragment. With 8,000 such sections, a small change takes three to six times as long as with ordinary blocks.

The box is now saved next to its contents and used again.

## What it depends on

| Input | How a change to it is noticed |
|---|---|
| The style and contents of the box | The box is saved in the same place as the layout of its contents. Everything that marks that as out of date, or replaces it, does the same to the box. |
| The size and writing mode of the containing block | Compared. |
| `justify-items` and the internal values of `text-align` of the containing block, which `<center>` and `<div align>` set | Compared. |
| Whether the parent is an inline box, which margins count for stretching, and trimmed sides | Compared. |
| `position: relative` | The offset is worked out again. |
| Floats in the parent's formatting context, and `line-clamp` there | Laid out again. |
| Absolutely positioned descendants that belong to a box further up | Laid out again. |
| A writing mode at a right angle to the parent, which can depend on the viewport | Laid out again. |
| Size containment, which can use a remembered size, `content-visibility` and size containers | Laid out again. |
| A fieldset with a legend, and the legend | Laid out again. The legend has a height from its last layout. |
| Replaced elements, tables and subgrids | Laid out again. |
| Changes that keep fragments, such as a new color or transform, and only repair the current ones | A saved box is forgotten before the box is laid out in any other way, for example beside a float. So the saved one is always the current one. |

## Checks

Before is the series through `svgusecustompaint` with `blockswithfloats`.

| Check | Result |
|---|---|
| Check page, three seeds with 30 rounds | 188 or 189 of 20,124 comparisons fail for each seed. The same ones fail before and after. |
| Check page in a build that also lays out each kept box and compares the two, two seeds with 30 rounds | 46,449 kept boxes compared. None differ. |
| Screenshots of the check page after changes | 1,000 pages look the same as when only the last state is painted, on both builds. |
| `servo_fuzz.py --relayout`, 3,600 pages | The same six fail before and after: `layout-18041`, `typed-18061`, `canvas-18086`, `canvas-18212`, `canvas-18322` and `mathml-18394`. |
| The same pages in the build that compares each kept box | 23,698 kept boxes compared. None differ, and the same six pages fail. |
| `blocks-below-floats.html`, `append-children.html` and `block-changes.html` | All pass. |

The 14,356 WPT pages in the directories that #139's other entries used give the same results, apart from four:

- `flexbox-align-self-baseline-horiz-001b.xhtml` and `flexbox-align-self-horiz-001-table.xhtml` in `css-flexbox` failed after, and `scroll-marker-focus-scroll-crash.html` in `css-overflow` timed out after. All three pass in each of 12 more runs on both builds.
- `caption-orthogonal-margin-in-table-block-axis.html` in `css-tables` had different subtest results. It passes only some of the time on both builds: in 4 of 12 more runs before and 3 of 12 after.

The failures on the check page are older. Most have an absolutely positioned box that moves with its container. Its fragment is used again and its saved overflow still includes the old position. The others are with subgrids that were laid out to be measured, which [`measuredlayouts`](measured-layouts.md) fixes.

To see whether the check page would notice a mistake, five rules were left out one at a time. Without the comparison of `text-align`, ten more comparisons fail. The page passes the same comparisons as before without the other four:

- Forgetting a saved box before the box is laid out in another way, also with sequences written for that. The rule comes from reading the code: a change that only repairs fragments would miss the saved box.
- Not keeping fieldsets with a legend, boxes at a right angle to the parent, or boxes with size containment. These only leave out boxes that depend on more than the saved box is compared with.

## Timings

Medians in ms over eight paired rounds, for 8,000 sections with `display: flow-root`. The interval is for before/after. The [results](../bench/compare/inflowcontexts) have every round.

| Change | Before | After | Ratio (95% interval) |
|---|---:|---:|---|
| Append a section | 14.2 | 6.79 | 1.99 (1.79–3.06) |
| Change the last text | 11.8 | 2.96 | 4.1 (3.5–5.26) |
| Change a padding | 13.5 | 5.45 | 2.65 (2.14–3) |

No change on the pages with other sections is clearly slower or faster, but the intervals are wide: several reach 0.65, and changing the last text with a float beside all sections reaches 1.78. Building all boxes again takes about the same time, with and without formatting contexts.

Loading the page for that, which only has an empty element until the timings start, took longer in those rounds. Over 30 more rounds the load event comes at 65.3 ms instead of 62 (0.961, 0.888–1) with formatting contexts and at 64.3 instead of 62.9 (0.983, 0.958–1.01) without. The first frame is slower beyond its interval on both: 69.4 instead of 64.5 (0.932, 0.89–0.99) and 69.7 instead of 65.5 (0.982, 0.913–0.998). That didn't happen again, and looks like the setup rather than this entry. In 30 more rounds, each build also ran against an exact copy of itself, and before against after for both copies:

| Compared | Load event, ratio (95% interval) | First frame, ratio (95% interval) |
|---|---|---|
| Before and its copy, without formatting contexts | 1.04 (1.01–1.07) | 1.04 (0.982–1.14) |
| After and its copy, without | 1.04 (1.01–1.17) | 1.03 (0.996–1.11) |
| Before and after, without | 1.03 (0.988–1.04) | 1.03 (0.977–1.09) |
| The two copies, without | 1.02 (0.98–1.06) | 1.03 (0.978–1.1) |
| Before and its copy, with | 1.01 (0.98–1.06) | 1.04 (0.975–1.1) |
| After and its copy, with | 1.02 (0.974–1.06) | 1.04 (0.98–1.13) |
| Before and after, with | 0.994 (0.955–1.03) | 0.988 (0.95–1.06) |
| The two copies, with | 1.01 (0.951–1.04) | 0.985 (0.95–1.02) |

The same program differs from its copy by up to 4%, beyond the interval for the load event without formatting contexts, and before and after don't differ clearly. Building the boxes takes the same time in these rounds too.

Speedometer 3 over five rounds has a geometric mean of 1.005 for before/after across 32 suites, which range from 0.91 to 1.115. No suite is slower beyond its interval.
