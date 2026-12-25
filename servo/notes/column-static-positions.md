# Static positions lost in columns

`columnstatic` fixes an absolutely positioned box that jumps out of its column when something else on the page changes. It needs a box without insets, after a column break, inside an element whose layout is cached:

```html
<div style="columns: 2; height: 40px; column-fill: auto; width: 400px">
  <div style="height: 40px"></div>
  <div style="display: flow-root">
    <div style="height: 20px"></div>
    <div style="position: absolute; width: 10px; height: 10px"></div>
  </div>
  <div id="last"></div>
</div>
<script>
  document.body.offsetTop;
  document.getElementById("last").style.height = "3px";
</script>
```

The box starts at 208,20 in the second column. After the change it was at 0,60, where it would be without columns. A layout from scratch put it back. Chromium keeps it at 208,20.

This is our bug. The unpatched pin has no column layout, so the box never moves to another column. `columnbreaks` added the check that fails.

## Cause

1. The content of a multicol container is laid out as one tall column and then broken. A positioned box that isn't laid out yet has its static position moved to the right column.
2. The code took a placeholder without a fragment to mean that the box isn't laid out yet.
3. On the next layout, the inner element is reused from the cache. Its placeholder is the same object and still holds the fragment from the previous layout, so the box looked as if it had been placed.

The same check chose the edge that `align-items: end` and `center` follow. Both now ask the positioning context whether it still holds the box. This doesn't clear the old fragment, because absolute boxes reuse it when only their position changes.

## Checks

[The test page](../bench/column-static-position.html) makes 32 changes and compares each result with a fresh layout and with the page loaded in its final state. It covers nested columns, flex, grid and table containers, spanners, vertical and right-to-left text, and tiny and huge changes.

| Build | Test page | 600 fuzz pages |
|---|---:|---:|
| Chromium | 32 of 32 | not run |
| Unpatched pin, no columns | 32 of 32 | not run |
| Series through `svgcsstransform` | 6 of 32 | 11 stale |
| With `columnstatic` | 32 of 32 | none stale |

The fuzz pages are layout seeds 0 to 599 of `scripts/servo_fuzz.py`, with the 14 properties it favors replaced by column, position and height properties.

All 2,478 WPT pages in `css/css-multicol`, `css/css-break` and `css/css-position` have the same page status before and after, on Linux x86-64. One assertion went from pass to fail, the first in `abspos-in-inline-containing-block-fragmentation`. The patch does not cause this: in three more runs of each build, both passed it once and failed it twice. The page uses a web font without waiting for it.

Finding a box in the positioning context takes a linear search, as moving it already did. A column container with 2,000 such boxes takes about 12 ms to lay out again instead of 9 to 10, and one with 8,000 about 76 ms instead of 40 to 61. Part of that is the work that was skipped by mistake.

## The same bug in MathML

The [fuzzer](../results/fuzz/README.md) reported a stale layout at `topanchormode` as `mixed-26`, where a fixed `<mtd>` inside a `<munder>` moved by one column. It is this bug and needs no MathML. An inline block that holds a fixed box does the same after a line break:

```html
<div style="column-width: 40px; height: 1px; width: 400px">
  x <span style="display: inline-block; width: 60px; height: 20px"><span style="position: fixed">y</span></span>
  <b id="last" style="display: inline-block"></b>
</div>
```

Removing `#last` moved the fixed box from 67,8 back to 8,27. Chromium keeps it at 67,8. The [reduced MathML page](../results/fuzz/ours-column-static.html), and seven small pages with fixed and absolute boxes in `munder`, `mrow`, `mfrac`, `mpadded`, a right-to-left `msup` and the inline block above, all give the same answer on each build:

| Build | Reduced page, three runs | Seven small pages |
|---|---|---|
| Unpatched pin, no columns | passes | none stale |
| `formorder` | passes, with the box in the first column | none stale |
| `columnbreaks` | stale | all stale |
| `topanchormode` | stale | all stale |
| `svgcsstransform` | stale | all stale |
| `columnstatic` | passes | none stale |
| `hyphensproperty` | passes | none stale |

All 742 WPT pages with `mathml` in their path have the same result for every assertion on `svgcsstransform` and `columnstatic`, on Linux x86-64. On 850 fuzz pages, `columnstatic` fixes the `<mtd>` in `mixed-26` and all of `mathml-97`, and no other page changes.

`mixed-26` still failed then, on another element. Its `ResizeObserver` watches a box in a `hidden=until-found` element, so it was first called while the fuzzer hid the root, and gave an `<svg>` a random width. Chromium calls it at the same point. This is not a stale layout, and the fuzzer now keeps such observers from changing the page during the comparison. With that, `mixed-26` is stale in 8 of 8 runs on `svgcsstransform` and in none of 8 on `columnstatic` and `hyphensproperty`. These runs used the pages that the fuzzer made before its word lists grew. The seed gives another page now.
