# Backgrounds of rows and columns that change

A script or `:hover` changes the background of a table row, row group, column or column group, and nothing changes on screen. The pending entry `trackrepaint` fixes this. It came up while working on [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139).

```html
<table><tr id=r><td>a<td>b</table>
<script>
onload = () => requestAnimationFrame(() => requestAnimationFrame(() => {
  r.style.background = "orange"; // The row stayed white.
}));
</script>
```

Cells paint the backgrounds of their row and column. They share a container with the style for that, so that one update reaches all cells. But when only painting changes, the box of the row made a new container with the new style. The cells kept the old one until the next layout of the table. The new style now goes into the shared container.

## What it depends on

| Who holds the container | What happens |
|---|---|
| Cells from the last layout | They paint the new style, as the display list is built again after such a change. |
| Cells that are laid out later | They get the same container, with the current style. |
| A layout that changes more than painting | The boxes of the table are made again, with new containers, as before. |

## Checks

"Before" is a build with all 46 entries that were pending on 30 December 2026, and `overflowbetweenboxes`.

| Check | Before | After |
|---|---|---|
| [`table-row-changes.html`](../bench/table-row-changes.html), screenshots of 24 of its 26 kinds of tables after a changed row color, against a fresh page | All 24 differ | All are the same |
| The same with 23 other changes, 576 screenshots in all | One of 456 in the first run differs, the color of a row group | All are the same |
| The same page, 3,016 layouts against fresh ones | The same | The same |
| WPT on the usual 14,356 pages, with separate processes | | Five differ from the build with neither of the two entries. None changes for good in 12 more runs. |
| `servo_fuzz.py --relayout`, 2,700 pages from seed 28000 | Five fail | The same five fail |

These are the five WPT pages. "Before" has neither of the two entries:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `caption-orthogonal-margin-in-table-block-axis.html` | fails | passes | 8 | 7 |
| `flexbox-align-self-horiz-001-table.xhtml` | fails | passes | 0 | 0 |
| `event-listener-not-fully-active-navigated.html` | passes | fails | 5 | 4 |
| `scroll-marker-in-display-none-column-crash.html` | passes | fails | 0 | 0 |
| `moveBefore-range-iframe-crash.html` | passes | fails | 0 | 0 |

Speedometer 3 has a geometric mean of 0.991 before/after over 32 suites and five rounds, against 1.004 for an earlier build and a copy of itself. Five suites that were low then had 24 more rounds. They are at 0.961 to 1.03, and every interval includes 1.

Servo's main branch, read on 30 December 2026, makes a new container as the pin (`158dd1a9`) does. So there is no upstream change to use instead.
