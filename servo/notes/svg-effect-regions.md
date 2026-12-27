# Masks, filters and patterns whose region doesn't fit in a float

By default `mask`, `filter` and `pattern` give their `x`, `y`, `width` and `height` as a part of the box of the element that uses them. `usvg` multiplies the two with `NonZeroRect::bbox_transform()`, which panics if the result isn't a valid rectangle. That happens if a side is too large for a float, or so small that it rounds to nothing. Filter functions such as `blur()` have a region too, so a huge element with one is enough.

```html
<svg><mask id="m" width="1e38"><rect width="9" height="9"/></mask><rect width="100" height="100" mask="url(#m)"/></svg>
```

The panic is in Servo without our patches. There it ends the browser. With the series, the browser goes on but doesn't draw the whole `<svg>`.

`svgeffectregions` backports [resvg 1330](https://github.com/linebender/resvg/pull/1330) by Laurenz Stampfl, with its test. An effect without a valid region is now treated like one with an invalid size. A mask or filter element then hides the element that uses it, a pattern isn't painted and a filter function is skipped. The rest of the drawing stays.

This isn't what the earlier patch for shapes with huge coordinates fixed. That one is about filling and stroking paths in `tiny-skia`, and this fails before anything is drawn.

## Checks

[svg-effect-region.html](../../crashes/servo/svg-effect-region.html) has one `<svg>` for each case. `?mask`, `?filter`, `?pattern`, `?tiny` or `?blur` shows only that one.

| Case | Unpatched pin | Series through `blankframecanvas` | With `svgeffectregions` |
|---|---|---|---|
| Huge mask, filter or pattern | Browser crashes | Panics, not drawn | Drawn |
| Tiny pattern on a tiny shape | Browser crashes | Panics, not drawn | Drawn |
| `blur()` on a huge shape | Browser crashes | Panics, not drawn | Drawn |

`servo_fuzz.py` found this with `svg` seed 23002: `scripts/servo_fuzz.py --start 23002 --count 1 --kinds svg --relayout`. That page passes with the backport. In 600 more `svg` pages from seed 26000, two panic in the same place without it and none with it. Another one, seed 26195, has a stale layout with and without it.

2,699 WPT pages in `svg`, `css-masking` and `filter-effects` give the same results before and after.

In the tests of `usvg`, `effect_regions_out_of_range`, `mask_with_object_units_multi_use` and `preserve_text_in_mask` fail without the backport and pass with it. The last two only differ in the last digit of a mask's size, and their expected files come with the backport. All 97 tests pass.

## What's left

A mask with a huge region should show the element where the mask is white, as with `maskUnits="userSpaceOnUse"`. The element isn't drawn instead, as upstream.
