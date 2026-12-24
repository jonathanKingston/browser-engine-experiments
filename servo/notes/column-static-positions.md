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
