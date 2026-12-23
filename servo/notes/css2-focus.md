# CSS 2: floats, spaces, quotes and fixed table backgrounds

Each entry from `leadingfloat` to `tablefixedbg` was measured against the entry before it, on all 6,376 pages in `css/CSS2`. The pairs ran on Ubuntu 24.04 x86_64 with its stock fonts. Together they gained 36 page passes and lost none. No full run includes these entries yet.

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

* `linestartspace` does more with fonts that have a legacy `kern` table with pairs for the space. The fonts on Ubuntu have none, so many of the pages that fail on macOS already pass here. In a trial with fonts edited to have large pairs of that kind, 2 of 189 target pages passed before the first five fixes and 110 after. That it helps macOS as much is an inference. Nothing here has run on macOS.
* `removedspaceoffset` comes first because `linestartspace` alone broke moving the caret by lines: a test page went from 18 passing assertions to 8 of 24. With both, it passes all 24. On 222 pages about selections, the two lose nothing.
* `leadingfloat` likewise prepares for `linestartspace`. Without it, `css/CSS2/floats-clear/below-float.html` would fail.
* `quotedepth` also gained 33 page passes and lost none on 1,418 pages in `css-content`, `css-contain`, `css-counter-styles` and `css-lists`.
