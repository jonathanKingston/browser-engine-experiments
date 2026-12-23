# CSS 2: floats, inline layout, tables and generated content

These entries follow `backdroplayout`, the last of the anchor positioning entries, and are one batch. `counterhidden` comes first and `floatnegativemargin` last.

The table shows what each entry gained on all 6,376 pages in `css/CSS2` when it was measured alone, on the older series that ended at `rtcdatachannels`. Those pairs ran on Ubuntu 24.04 x86_64 with its stock fonts, and stay in the [history](https://github.com/jonathanKingston/browser-engine-experiments/tree/1a7ba98c808175bc319c86c347d3c9bc93447285/servo/pending). Since then, only the whole batch was tested again, see [below](#the-whole-stack). No full run includes these entries yet.

| Entry | `css/CSS2` pages gained |
|---|---:|
| `leadingfloat`, `removedspaceoffset` | 0 |
| `linestartspace` | 1 |
| `nbspcollapse` | 2 |
| `adjoiningclear` | 5 |
| `zerowidthfloat` | 3 |
| `floatendmargin` | 2 |
| `quotedepth` | 17 |
| `tablefixedbg` | 6 |
| `bidiboxedges` | 12 |
| `linebottom` | 3 |
| `firstlettertext` | 1 |
| `firstletterbreak` | 1 |
| `markerfloat` | 3 |
| `cellpercent` | 2 |
| `bulletspacing` | 2 |
| `linkcharset` | 4 |
| `firstline` | 20 |
| `firstletterinherit` | 1 |
| `firstletternested` | 2 |
| `linemarginfloat` | 4 |
| `tablebaselinecontent` | 0 |
| `bordercollapsejoint` | 1 |
| `blockabspos` | 1 |
| `inlineblockarea` | 4 |
| `captionorder` | 1 |
| `isolatelevel` | 1 |
| `svgviewportfit` | 1 |
| `positivedescender` | 1 |
| `extracolumns` | 1 |
| `floatnegativemargin` | 2, and 2 lost |

* `css-tables/caption-orthogonal-margin-in-table-block-axis.html` fails about half of the time on every stage that was repeated, before and after `captionorder`.
* `visudet/inline-block-baseline-with-block-in-inline-001.html` races its web font. It failed 3 of 6 runs without these entries, so the table leaves it out.
* `linebottom` loses `selectors/first-line-pseudo-013.xht`, which only passed because the `::first-line` selector was invalid. `firstline` brings it back, so its 20 pages include that one.
* `firstline` also gained 49 page passes outside CSS 2, from a list of 188 pages that use `::first-line`, and lost `css-text-decor/text-decoration-color-selection-pseudo-01.html`. Before, neither the page nor its reference showed the styles it is about.
* `firstline` depends on `layout_css_first_line_enabled`, which is on with experimental features. It styles neither text controls nor a block inside of an inline box, and only looks at the first in-flow child block.
* `zerowidthfloat` changes three unit tests in `components/layout/tests/floats.rs`. They held later floats to the edge of an earlier one without any width, which Chromium 159 doesn't do in the 12 cases compared. That edit came after the measurements, and is the only difference from the trees that were built.
* `cellpercent` swaps an assertion in `css-tables/height-distribution/percentage-sizing-of-table-cell-children.html`. Four failed there before and three do now, but one of these passed before.
* `linestartspace` does more with fonts that have a legacy `kern` table with pairs for the space. The fonts on Ubuntu have none, so many of the pages that fail on macOS already pass here. In a trial with fonts edited to have large pairs of that kind, 2 of 189 target pages passed before the first five fixes and 110 after. That it helps macOS as much is an inference. Nothing here has run on macOS.
* `removedspaceoffset` comes first because `linestartspace` alone broke moving the caret by lines: a test page went from 18 passing assertions to 8 of 24. With both, it passes all 24. On 222 pages about selections, the two lose nothing.
* `leadingfloat` likewise prepares for `linestartspace`. Without it, `css/CSS2/floats-clear/below-float.html` would fail.
* `quotedepth` also gained 33 page passes and lost none on 1,418 pages in `css-content`, `css-contain`, `css-counter-styles` and `css-lists`.
* `inlineblockarea` loses `position-absolute-in-inline-001`, `position-absolute-dynamic-relayout-005` and `-006` in `css-position` without `splitinline`, which comes before it. With it, they pass. These entries once had their own patch for that, and `firstline` now hands the boxes that wait for the last line from the first line to the rest.
* `inlineblockarea` doesn't add the area of the inline box to the scrollable overflow. Chromium 159 does, so a relatively positioned block gives a taller `scrollHeight` inside of a `span` than without it. `css-overflow/scrollable-overflow-relative-positioned-block-in-inline.html` wants the same height.
* `floatnegativemargin` comes last and nothing depends on it. `floats-wrap-bfc-with-margin-001` and `-001a` want a box moved below a float when its negative margin is bigger than the space beside the float. The tentative `-006` and `-007` want such a box to stay beside it. Chromium 159 passes the first two and fails the others. No rule passes all four.
* `positivedescender` only affects fonts loaded through FreeType, on Linux and Android.

## Pages that still fail

| Target page | Cause |
|---|---|
| `linebox/anonymous-inline-inherit-001` | `vertical-align: top` must align the whole subtree of an inline box. Servo aligns each box alone. |
| `text/text-decoration-va-length-002` | An underline belongs at the baseline of the box that declares it. Servo draws it at the baseline of each piece of text. |
| `floats-clear/adjoining-float-nested-forced-clearance-002` | The position of an ancestor depends on whether a formatting context inside it fits beside a float. This needs a second layout pass. |

## Servo bugs seen on the way

These also happen without these entries. Only the first one is fixed here.

* Hiding the only list item or counter on a page left its boxes behind until another change. This came from the landed `counters` patch. `quotedepth` puts quotes through the same pass, so land `counterhidden` before it. Alone, it changes no result in `css/CSS2` or in 1,249 pages about counters, lists, quotes and `display`.
* Later lines of a positioned inline box paint over positioned contents of its earlier lines.
* The scrollable overflow of an absolute is cached with its old position. Narrow a scroll container around a relatively positioned block with a `right: 0` absolute in it, and `scrollWidth` keeps the old width.

## The whole stack

All entries were built together after `backdroplayout` and compared with the same series without them, on Linux. The text fragment entries joined the series after that. A new build with them gave the same results on the first three sets.

| Pages | Before | After |
|---|---:|---:|
| `css/CSS2` (6,376) | 6,128 | 6,230 |
| `css/css-position` (415) | 315 | 317 |
| Anchor positioning, multicol and overflow (2,360) | 1,700 | 1,702 |
| Other modules the changes touch (12,474) | 9,888 | 9,967 |
| More pages on highlights, lists, selections and CSSOM View (145) | 122 | 122 |

The losses are `floats-wrap-bfc-with-margin-006` and `-007`, `text-decoration-color-selection-pseudo-01` and the assertion listed above. Two flexbox pages and an assertion in `abspos-in-inline-containing-block-fragmentation.html` also failed once with the entries. In three repeats, they gave the same result on both builds. The lists of expected pages in the entries leave out ten gains that no single entry had shown before.

## Where these differ from specifications

`zerowidthfloat` and `bulletspacing` have a preference that turns them off, see [the list](specification-differences.md). The others were checked as well:

* `floatnegativemargin` picks one of two placements that CSS 2 allows. It says that a box may go beside a float if there is enough space, and leaves open when.
* `cellpercent` follows [CSS Tables](https://drafts.csswg.org/css-tables/#table-cell-content-relayout), with one gap. When the height of the table is a percentage that can't be resolved, its cells should still be laid out again. Chromium 159 does that. Servo doesn't, with or without this entry.
* `linebottom` keeps the baseline where other browsers do. CSS 2 doesn't define its position in that case.
