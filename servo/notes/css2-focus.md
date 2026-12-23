# CSS 2: floats, inline layout, tables and generated content

Each entry below was measured against the entry before it, on all 6,376 pages in `css/CSS2`. The pairs ran on Ubuntu 24.04 x86_64 with its stock fonts. Together they gain 93 page passes and lose none that stay lost. No full run includes these entries yet.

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

* `visudet/inline-block-baseline-with-block-in-inline-001.html` races its web font. It failed 3 of 6 runs without these entries, so the table leaves it out.
* `linebottom` loses `selectors/first-line-pseudo-013.xht`, which only passed because the `::first-line` selector was invalid. `firstline` brings it back, so its 20 pages include that one.
* `firstline` also gained 49 page passes outside CSS 2, from a list of 188 pages that use `::first-line`, and lost `css-text-decor/text-decoration-color-selection-pseudo-01.html`. Before, neither the page nor its reference showed the styles it is about.
* `firstline` depends on `layout_css_first_line_enabled`, which is on with experimental features. It styles neither text controls nor a block inside of an inline box, and only looks at the first in-flow child block.
* `cellpercent` swaps an assertion in `css-tables/height-distribution/percentage-sizing-of-table-cell-children.html`. Four failed there before and three do now, but one of these passed before.
* `linestartspace` does more with fonts that have a legacy `kern` table with pairs for the space. The fonts on Ubuntu have none, so many of the pages that fail on macOS already pass here. In a trial with fonts edited to have large pairs of that kind, 2 of 189 target pages passed before the first five fixes and 110 after. That it helps macOS as much is an inference. Nothing here has run on macOS.
* `removedspaceoffset` comes first because `linestartspace` alone broke moving the caret by lines: a test page went from 18 passing assertions to 8 of 24. With both, it passes all 24. On 222 pages about selections, the two lose nothing.
* `leadingfloat` likewise prepares for `linestartspace`. Without it, `css/CSS2/floats-clear/below-float.html` would fail.
* `quotedepth` also gained 33 page passes and lost none on 1,418 pages in `css-content`, `css-contain`, `css-counter-styles` and `css-lists`.
