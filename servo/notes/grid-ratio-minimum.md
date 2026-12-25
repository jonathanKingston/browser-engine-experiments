# A grid item whose aspect ratio transfers a size

`gridratiominimum` came out of [issue 605](https://github.com/jonathanKingston/browser-engine-experiments/issues/605). It was built on the series through `hyphensproperty`, on Linux x86-64. The issue's own page was already right. A neighbouring case was not, and that is what the entry fixes.

## The page in the issue

```html
<div style="display:grid;width:420px;height:200px">
  <div id=a style="width:100%;height:100%;aspect-ratio:auto 1600/900">text</div>
</div>
```

The issue expected `a` to be 420 by 200 px and Servo gives 420 by 236.25 px. Nothing was measured in other browsers then.

| | `a` | Row |
|---|---|---|
| Chromium 159.0.8154.112, run here | 420 × 236.25 | 236.25px |
| Servo, the series through `hyphensproperty` | 420 × 236.25 | 236.25px |
| The issue's expectation | 420 × 200 | 200px |

The grid has a definite height, but its row is `auto`, so the grid area is not definite while the row is sized. `height: 100%` then behaves as `auto`. The item's width is definite, the ratio turns it into 236.25 px, and with `min-height: auto` that is the least the row can be ([CSS Grid, automatic minimum size](https://drafts.csswg.org/css-grid-2/#min-size-auto)). Aligning the row can't shrink it. With `grid-template-rows: 200px` or `100%` the area is definite and all three agree on 200 px.

The WPT assertion the issue came from, "An error image with alt text and height:100% fills its definite grid area" in `img-aspect-ratio-alt-text.html`, fails with 236.25 px in Chrome 159 and Firefox 162, and with 420 px in Safari 27.2, in the wpt.fyi runs the reference uses. It expects the `width` and `height` attributes to give no ratio to an image that shows its alt text. No engine does that for a grid item. The series passed it only while a broken image was a replaced element, which is capped differently (see [what is left](#left-alone)). So `imagealttext` loses nothing that another browser has.

Firefox could not be run here. Its numbers are from that WPT run.

## What was wrong

Giving the same item `min-height: 0` should let the row be 200 px. The row's base size starts at the item's minimum contribution, which is now zero, and grows to fill the grid. Chromium gives 200 px. Servo gave 236.25 px.

Taffy's `explicit_minimum_contribution` resolved the item's sizes, filled the missing one from the aspect ratio, and treated the result as a definite preferred size in that axis. Everything after that was skipped: the item's own minimum size, zero for a scroll container, and the automatic minimum with its clamp to a fixed track. The function is the same in the unpatched Taffy 0.17.0, and a build of the unpatched pin has the same 27 of 45 grids wrong on the page below, so this is upstream's.

A transferred size is not a preferred size. The item's preferred size in that axis still behaves as `auto`, and its [minimum contribution](https://drafts.csswg.org/css-grid-2/#minimum-contribution) is then what its used minimum size gives.

## The fix

Only a preferred size in the axis of the track counts as definite. When the ratio could transfer one instead:

- a minimum size in that axis is the minimum contribution;
- a minimum size in the other axis is not transferred here, because it limits the size that is transferred;
- otherwise a scroll container gives zero, and anything else gets the automatic minimum, which measures the transferred size as the item's content and applies the clamps.

Without a definite size in either axis nothing changes, and a minimum size is still transferred as before.

It follows the specification, so there is no preference.

## Checks

[`grid-ratio-minimum.html`](../bench/grid-ratio-minimum.html) has 45 grids, each with the item's box and the grid's tracks that Chromium 159 gives. Before, 27 were wrong. After, none. They cover `min-height` of `0`, a length and a percentage, both box-sizing values with padding, scroll containers, `minmax(auto, 100px)`, `fit-content()`, flexible and spanned rows, the same in the column axis, and widths of ten million pixels and 0.02 px.

| WPT, 2,971 pages under `css/css-grid` and `css/css-sizing/aspect-ratio`, and the alt-text page | Before | After |
|---|---|---|
| Pages passing | 2,755 | 2,756 |
| Assertions passing, of 16,399 | 16,040 | 16,040 |

The one change is `css/css-sizing/aspect-ratio/grid-aspect-ratio-027.html`, "zero intrinsic size for grid items with overflow:auto even with an aspect-ratio", which now passes. Chrome, Firefox and Safari pass it. No page or assertion is lost.

57 pages in the format of `scripts/servo_fuzz.py --relayout` change the grid, a query container around it and the item from script, then compare with a layout from scratch: widths and heights, minimum and maximum sizes, ratios, track lists, `overflow`, padding, `display` and the contents, with zero, 0.01 px, ten million pixels, the largest length, negative and empty values. All 57 agree before and after. So do 448 of 450 seeded pages of the `mathml`, `layout` and `mixed` kinds. The other two, `mixed-26` and `mixed-101`, fail the same way on both builds when replayed, and have no grid.

## Left alone

These differ from Chromium before and after.

| Grid item, in the 420 by 200 px grid | Chromium | Servo |
|---|---|---|
| A loaded 1600 by 900 `<img>` or a `<canvas>` with `width: 100%; height: 100%` | 420 × 236.25 | 420 × 200 |
| `width: 100%; aspect-ratio: 1600/900; max-height: 150px` | 420 × 150 | 266.7 × 150 |
| `width: 100%; height: 100%; aspect-ratio: 1600/900; min-height: min-content` | row 200px | row 236.25px |
| `width: 0; aspect-ratio: 1600/900` around a line of text | 0 × 20 | 0 × 0 |

The first is the rule for [compressible replaced elements](https://drafts.csswg.org/css-sizing-3/#min-content-zero), which caps the minimum by the percentage height resolved against zero. The series follows the specification there and Chromium does not. The unpatched pin gives 236.25 px, as Chromium does. In the second the maximum height is transferred into the width although the width is definite. Ratios of a million to one and the reverse also differ, where each engine stops at its own largest length.
