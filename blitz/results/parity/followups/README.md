# Fixes to earlier patches

These patches correct earlier ones in this series. Apply them after the [vertical](../vertical/README.md) batch in [manifest order](stages.csv). They have focused results only, so the [run list](../runs.csv) and the overall score do not include them.

## What changed

Each patch cites the specification text it follows. Tests marked with a file name are in `tests/blitz-tests/tests/` or beside the changed code.

| Patches | Change | Checked by |
|---|---|---|
| [Taffy 13](../../../../taffy/patches/0013-fit-tolerance.patch) | Allow for rounding when a positioned box exactly fits | Unit test |
| 1–2 | Increment counters before setting them. Keep the author’s prefix and suffix on a fallback counter | Unit test, 3 WPT pages |
| 3–4 | Close unrelated auto and hint popovers. Drop the layout children of hidden boxes first, which this exposes | Unit test, 3 WPT pages |
| 5 | Follow links and submit forms from `click()`. Respect disabled fieldsets | Unit test, 1 WPT page |
| 6 | Scroll the page to a focused element | 3 WPT pages |
| 7 | Send events on a backdrop to its dialog | Unit test |
| 8 | Compare anchor order only between boxes with the same containing block | 2 WPT pages |
| 9 | Ignore `position: sticky` on columns | Unit test |
| 10 | Write SVG paint that overrides an attribute with the parent’s value | Unit test |
| 11 | Place boxes and lines in vertical text by the same central baseline | Unit test, 7 WPT pages |
| 12 | Apply the containment that `content-visibility` adds | 9 WPT pages |
| 13 | Start no transitions while a new query container gets its size | Unit test |
| 14 | Size an embedded SVG without dimensions as 300 by 150 | Unit test |
| 15–16 | Invalidate `:has()` for each new sibling and at each state change | Unit tests, 1 WPT page |
| 17 | Add whole virtual clock jumps to `Date` | Unit test |
| 18 | Style every nested `::first-letter` | Unit test, 1 WPT page |
| 19 | Leave `:modal` and `:popover-open` off a clone | Unit test |
| 20 | Close a `method=dialog` form’s dialog from a click inside its button, a real click or Enter | Unit test |
| 21 | Fire a cancelable `beforetoggle` when a `popovertarget` button changes a popover | Unit test, 1 WPT page |
| 22 | Keep canvas clips as shared paths, with a mask for only the eight nearest states | Unit tests |
| 23 | Serialize a canvas colour’s alpha with two decimals when they round-trip | Unit test, 1 WPT page |
| 24 | Accept a line dash list of any length | Unit test |
| 25 | Let a custom widget size a `<canvas>` that has no size attributes | Unit tests |
| 26–27 | Finish a frame’s load when its document fails. Report an error for a request the provider drops | Unit tests |
| 28 | Load an `<object>` or `<embed>` when its `type` changes | Unit test |
| 29 | Load again when script sets `srcset` to the same value | Unit test, 4 WPT assertions |
| 30 | Fire `load` for an `<embed>` with any `about:` or `data:` document | Unit test, 1 WPT assertion |
| 31 | Report `currentSrc` while a lazy image waits | Unit test |
| 32 | Wait for `load` before a reftest screenshot, within the same time budget | Unit test |
| 33 | Carry the forced palette into frames | Unit test, 1 WPT page |
| 34 | Make boxes with layout or paint containment stacking contexts, so `content-visibility: hidden` also hides descendants with a `z-index` | Unit tests, 4 WPT pages |
| 35 | Stop hit testing at a box that skips its contents | Unit test |
| 36 | Paint a positioned `::before` below the later positioned children of its parent | Unit tests |
| 37 | Let a single-line text control without a percentage size shrink in a flex or grid row | Unit test |
| 38 | Stretch a root element that is a size query container | Unit test |
| 39 | Pass `perspective` through anonymous boxes to the element’s children | Unit test, 1 WPT page |
| 40 | Rebuild a list item’s box only when the item itself is restyled, not for every change below it | Unit tests |
| 41 | Walk the document for counters only when `counter()` or `counters()` text reads one, not for every list | Unit test |
| 42 | Give `counter(list-item)` the list numbering, including `start`, `reversed` and `value` | Unit tests |
| 43 | Move the cells when a row or section transform changes after first layout | Unit test |
| 44 | Move row and section backgrounds with the transform of the row or section | Unit tests |
| 45 | Drop a collapsed table’s stored border widths when it is rebuilt with no contents | Unit tests |
| 46 | Send no second `animationend` when a finished CSS animation is seeked to another time past its end | Unit test |

Drop a patch when the one it corrects is dropped or upstream handles the same case.

## Results

Each step ran on the same [9,531 URLs](../focus/followups.txt.gz). Passes went from 5,769 to 5,797. Thirty URLs gained a pass and two lost one. Thirty-six assertions gained a pass and none lost one. There were no new timeouts or crashes. These ran on Linux x86-64, so compare them only with each other.

The final build also ran 20,007 URLs from the other CSS directories. It gained three pages and lost none, and no assertion changed. An earlier version of patch 11 lost three pages and 28 assertions here, because lines still exported their alphabetic baseline.

Patches 19 to 21 ran on another Linux x86-64 machine with four Rayon threads. The tree before them passes 5,799 of the same URLs there, with 45 timeouts and 516 skips, so compare these rows only with each other. Patch 21 gained `html/semantics/popovers/popover-invoker-reset.html` and one assertion in `popover-toggle-source.html`. Nothing else changed.

Patches 22 to 25 ran on the [1,729 URLs](../focus/fcanvas.txt.gz) of `html/canvas/element`, on the same machine as patches 19 to 21. The tree before them passes 1,080 there, with 17 timeouts and one skip. Patch 23 gained `fill-and-stroke-styles/2d.fillStyle.get.halftransparent.html`. Nothing else changed.

Patch 22 bounds memory, not time. On a 2048 by 2048 canvas, 200 `save()` and `clip()` pairs peaked at 855 MB before it and 87 MB after. Restoring through more than eight clipped states rasterizes their paths again, which took about two and a half times as long for 200 states.

Patches 26 to 31 ran on the [972 URLs](../focus/fembed.txt.gz) of `html/semantics/embedded-content` and `loading`, on the same machine. The tree before them passes 148 there, with 221 timeouts and ten skips, and no step changed those counts. Patch 29 gained four assertions in `the-img-element/current-pixel-density/pixel-density-lifecycle.html`. Patch 30 gained “data: allowed in embed” in `the-embed-element/embed-allowed-schemas.sub.window.html`. In each file the timeout moved to a later assertion that had failed. The final tree also matched the earlier results on the follow-up and canvas URLs.

Patch 32 changes the WPT runner, so it ran on all four lists from this machine: the follow-up, canvas and embedded-content URLs above and the [68 URLs](../focus/fforced.txt.gz) of `forced-colors-mode`, 12,300 in all. No result changed. Its row records the follow-up list. Patch 33 ran on the forced-colors list, where 30 passed before it, and gained `forced-colors-mode-06.html`, which shows a frame.

Patches 34 onward ran on that machine against a wider list of [15,404 URLs](../focus/review.txt.gz). It adds the transform, flexbox, animation, container query, sizing, display, UI and HTML rendering directories to the first list. The tree before them passes 10,265 of these, with 56 timeouts and 570 skips. Passes went from 10,265 to 10,279. Patch 34 gained four pages in `css/css-contain/` and patch 39 gained `css/css-transforms/transform-table-011.html`. Patch 42 gained eight pages in `css/css-lists/` and `css/css-contain/contain-style-ol-ordinal-pseudo.html`. Nothing else changed.

Patch 14 loses `replaced-intrinsic-001.xht` and `replaced-intrinsic-002.xht` in `css/CSS2/normal-flow/`. They expect an SVG without dimensions to fill its container. CSS 2 gives it 300 by 150. Chromium does the same, and none of the four [pinned browser lists](../README.md#scope) pass either test.

## Still open

* Cells with different heights in an anonymous table row do not share the row’s height. Stretching every cell lost three `css/css-tables/` pages that all four browsers pass.
* `document.getAnimations()` returns snapshots without the rest of the [Animation interface](https://drafts.csswg.org/web-animations-1/#the-animation-interface).
* Modal dialogs and light dismiss leave popovers open.
* A click that a label forwards to a `popovertarget` control changes the popover without `beforetoggle`.
* Each `clip()` without a `restore()` adds one path to the canvas state, with no limit.
* An `<embed>` with an ordinary page fires no `load`, because embeds do not navigate.
* `@media (forced-colors: active)` does not match while colours are forced. Stylo’s Servo atoms have no `forced-colors` name, and they are outside the patched crate. See the [coverage notes](../../coverage/README.md).
* `content-visibility` does not clip overflow until `overflow-clip-margin` applies.

## Reproduce

Replay the series through `vertical`, then apply the patches in manifest order. `apply_step` in the replay script checks the Blitz, Stylo and Taffy trees of each step.

```sh
python3 scripts/replay_parity.py --out .runs/followups --through vertical
python3 - <<'EOF'
import csv, sys
from pathlib import Path
sys.path.insert(0, "scripts")
from replay_parity import RESULTS, apply_step
for step in csv.DictReader((RESULTS / "followups/stages.csv").open()):
    apply_step(Path(".runs/followups/blitz").resolve(), step)
EOF
```
