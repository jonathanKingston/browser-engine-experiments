# Fixed boxes that stay behind

`nestedfixedreuse` fixes a `position: fixed` element that keeps its old place when content above it changes size. It needs an absolutely positioned element inside another one, with the fixed element inside both and no insets on it:

```html
<div id="above" style="height: 10px"></div>
<span style="position: absolute"><span style="position: absolute">
  <span style="position: fixed">x</span>
</span></span>
<script>
  document.body.offsetTop;
  document.getElementById("above").style.height = "50px";
</script>
```

The two absolute boxes moved down by 40 pixels and the fixed one didn't, until something else laid it out again.

The [fuzzer](../results/fuzz/README.md) found it as `dom-30`. That page shrank to one deleted rule, `div { content-visibility: hidden }`, above the same three nested boxes in MathML elements.

This is an upstream bug. The page above fails on the unpatched pin as well. The original seed can't show this, because it crashes there in `messageport.rs`. The shrunk page passes there, because it needs `content-visibility`.

## Cause

1. Laying out the outer absolute box collects the absolute boxes inside it. The result is cached with that list, before those boxes are laid out.
2. Laying out the inner absolute box finds the fixed box, which belongs to the viewport, and passes it up through the outer box. The cached list doesn't include it.
3. When content above changes, only the position of the outer box changes. It takes the cached result and keeps its last fragment. It drops the inner box from the list, as that has already been placed inside the fragment.
4. Nothing lays out the inner box, so nothing passes the fixed box up. It keeps the fragment from the previous layout.

A trace of the outer box on the second layout shows the list going from one box to none:

```
abs cached=true static=(8px, 58px) hoisted=1
  reused, kept 0 of 1
```

One absolute box is not enough, because its own list then holds the fixed box. The bug also doesn't show when the outer box is block-level and in block layout. That code replaces the saved fragment with a placeholder first, so it never reuses one.

## Fix

Each absolute box now records whether it passed any descendants up. An outer box that holds one of these doesn't keep its last fragment. It still uses its cached contents, and lays out its absolute children again, as block layout already did. Other absolute boxes keep their fragments as before.

The check can also refuse a fragment that was safe to keep, such as when a transform on the outer box makes it contain the fixed box. That costs time but doesn't change the result.

## Checks

[The test page](../bench/nested-fixed.html) changes the height of a box above 29 arrangements, then compares the result with a fresh layout and with the page loaded in its final state. It covers flex, grid, table and inline-block containers, deeper nesting, insets, transforms, vertical and right-to-left text, and empty, tiny and huge changes. Chromium passes all of them.

| Build | Test page | `dom-30` | Shrunk page |
|---|---:|---|---|
| Unpatched pin | 6 of 29 | crashes | passes |
| Series through `dropwdframepaint` | 6 of 29 | stale in 3 of 3 runs | stale |
| With `nestedfixedreuse` | 29 of 29 | passes in 3 of 3 runs | passes |
| Series through `svgcsstransform` | 6 of 29 | stale in 3 of 3 runs | stale |
| The same with `nestedfixedreuse` | 29 of 29 | passes in 3 of 3 runs | passes |
| Series through `mediarecorder`, in round four | 6 of 29 | not run | not run |
| The same with `nestedfixedreuse` | 29 of 29 | not run | not run |

WPT results are the same before and after on 3,298 pages, with the same result for every assertion. They cover positioning, anchor positioning, dialogs, popovers, `content-visibility`, CSSOM View, absolute boxes in flex and grid containers, and every CSS or HTML test whose source contains `position: fixed`. This pair was measured on Linux x86-64. The saved one repeats it on `mediarecorder`, where the patch lands.
