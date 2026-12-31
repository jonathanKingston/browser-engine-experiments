# The scrollable overflow of boxes that no node has

A page moves a box with a transform, and `scrollWidth` and `scrollHeight` of the scroll container keep their old values. This happens when a box that belongs to no node is between the two, such as a line, an anonymous block or the grid of a table. The pending entry `overflowbetweenboxes` clears those as well. This came up while working on [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139).

```html
<div style="overflow: auto; width: 200px">
  <table><tr><td><div id=m style="transform: translate(5px)">x</div></table>
</div>
<script>
onload = () => {
  const box = m.closest("table").parentNode;
  box.scrollWidth;
  m.style.transform = "translate(500px)";
  console.log(box.scrollWidth); // 200 before, about 510 now
};
</script>
```

## Why

Each fragment caches the overflow of its contents. When a style only changes the overflow, layout doesn't run again. Damage then goes up from the changed node, and each node with that damage clears the cache of its own fragments. Fragments without a node were never cleared, except directly in multicol containers. The container was asked again, but it added up the old values of what is inside.

## What it depends on

The fix clears more, and stores nothing new. For each box that gets this damage, it now goes down through the fragments up to the boxes of its child nodes:

| Fragment | How it is recognized |
|---|---|
| Lines, and the wrapper that aligns the contents of a block | They are positioning fragments. |
| Anonymous blocks, tables, rows and cells, flex and grid items | They have no tag. |
| The grid of a table, inside the wrapper with its captions | It has the same tag as the box that is cleared. |
| Pieces of boxes that are split into columns | They have a flag, which was already used. This now also covers containers inside the multicol container. |

It stops at boxes of other nodes. Those have their own damage if something in them changed.

## Checks

"Before" is a build with all 46 entries that were pending on 30 December 2026.

| Check | Before | After |
|---|---:|---:|
| [`overflow-between-boxes.html`](../bench/overflow-between-boxes.html), 105 changes compared with a fresh layout, that differ | 48 | 0 |
| WPT on the usual 14,356 pages, with separate processes, that differ from before | | 7 |
| The same pages in 12 more runs on each build, that change for good | | 0 |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 28000, that fail | 5 | The same 5 |

[Every WPT result](../pending/overflowbetweenboxes/focused.json.gz) is with the entry. These are the seven pages:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `inline-block-baseline-with-block-in-inline-001.html` | fails | passes | 11 | 10 |
| `caption-orthogonal-margin-in-table-block-axis.html` | fails | passes | 8 | 9 |
| `flexbox-align-self-horiz-001-table.xhtml` | fails | passes | 0 | 0 |
| `flexbox-align-self-baseline-horiz-001a.xhtml` | passes | fails | 0 | 0 |
| `flexbox-align-self-horiz-001-block.xhtml` | passes | fails | 0 | 0 |
| `grid-container-baseline-first-item-in-grid-order.html` | passes | fails | 0 | 0 |
| `scroll-marker-in-display-none-column-crash.html` | passes | fails | 0 | 0 |

The grid page also failed on two builds from before this entry, with the same message: "expected 24 but got 25". It uses the font Ahem and doesn't wait for it. If the items already use Ahem and the text next to them doesn't, the positions are 24 and 25 on the build before and after. If all text uses the same font, they are equal.

The five generated pages are older faults that are still open. In `layout-28031`, `mathml-28032`, `mathml-28086` and `idb-28285`, the changed page differs from a fresh one. `idb-28080` is killed or hangs.

Speedometer 3 is level: over 32 suites and five rounds, the geometric mean of before/after is 1.006, and 1.004 for the build before against a copy of itself. Five suites that were low in one of the comparisons then had 24 more rounds. They are at 0.974 to 1.04, and every interval includes 1.

## Timings

Medians over 12 rounds on a 4-core Linux container with [`inv-transform.html`](../bench/compare/pages/inv-transform.html). The page has 4,000 small boxes in a scroll container, changes the transform of one or all of them, and reads `scrollWidth`. The [results](../bench/compare/overflowbetweenboxes) have every round. In those of Speedometer, `over` is this entry, and `paint` and `after` are later ones.

| Boxes are in | Change | Before | After | Before/after (95% interval) | Before/copy |
|---|---|---:|---:|---|---:|
| Blocks | One | 4.8 ms | 4.7 ms | 1.02 (0.913–1.12) | 1 |
| Blocks | All | 32.7 ms | 37 ms | 0.892 (0.86–0.95) | 1.01 |
| Lines of one paragraph | One | 4 ms | 5.2 ms | 0.776 (0.709–0.806) | 0.985 |
| Lines of one paragraph | All | 28.1 ms | 31.9 ms | 0.889 (0.847–0.914) | 0.973 |
| Anonymous blocks | One | 7.3 ms | 8.6 ms | 0.859 (0.696–0.906) | 0.989 |
| Anonymous blocks | All | 32.9 ms | 35.5 ms | 0.963 (0.898–0.979) | 0.977 |
| Table cells | One | 5.9 ms | 6.6 ms | 0.912 (0.879–1.13) | 1.03 |
| Table cells | All | 36.9 ms | 44.1 ms | 0.84 (0.793–0.882) | 1.02 |

So it is slower, by about 0.3 µs for each line or anonymous block of a changed container. That is the work that was missing. With 100 boxes there is no clear difference for one change.

The first change that makes the container scroll sideways takes much longer than before, with 4,000 lines 32 ms instead of 4. The page needs another layout for the scrollbar, whose height is taken from the contents. The old value was wrong, so that layout was missing. With scrollbars that take no space, which is the default, the first change takes as long as the next ones.

## Upstream

The pin (`158dd1a9`) and Servo's main branch, read on 30 December 2026, only clear the fragments of nodes. The exception for multicol containers is from this series. So there is no upstream change to use instead.
