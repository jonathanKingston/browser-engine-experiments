# Scroll anchoring

Seven stages keep what the reader sees in place when content before it changes size, as [CSS Scroll Anchoring](https://drafts.csswg.org/css-scroll-anchoring/) says. `movedoverflow` and `absoluteoverflow` first correct the size of the scrollable area, which limits every adjustment.

`layout_css_scroll_anchoring_enabled` turns on the rest. It is off by default and on with `--enable-experimental-web-platform-features`.

## How it works

1. Before a layout, every container that is scrolled selects an anchor, unless it still has one. The anchor is the first box or text in tree order that is fully visible, or the deepest one that is partly visible. Any scroll by the user or by script clears the anchors.
2. After the layout, the container scrolls by the distance that its anchor moved in the direction in which blocks follow each other. Scroll snapping comes after that.
3. A layout that script forces adjusts too, before script reads the result, as the specification asks. Script gets one `scroll` event at the next rendering update, and none if the changes have cancelled each other out by then.

A container that is still at its start is never adjusted, so new content there stays visible.

## Scrollable overflow

A box caches its scrollable overflow relative to its parent. Two cases kept an old value, and the unpatched pin has the same code:

- Layout reuses the fragments of an unchanged box when only its position changes. The cached value kept the old position (`movedoverflow`).
- A change in an absolutely positioned box can lay out only that box. The boxes around it kept their values (`absoluteoverflow`).

`servo/bench/moved-overflow.html` compares the `scrollHeight` after 24 changes with the expected value and with a fresh layout. Chromium passes all of them.

### Absolutely positioned boxes that move: `movedabsolutes`

Neither of these covered an absolutely positioned box whose container changes. If its contents and size stay the same, layout uses its fragment again and only sets a new position. The saved overflow kept the old one. It is now cleared when the position changes, both where the containing block lays out the box and where the box is laid out alone.

It depends on two things. Every caller that moves such a fragment has to go through the new function, and there are two. The boxes around it have to be up to date as well. A new layout of the containing block makes new fragments for them, and `absoluteoverflow` clears them if only the box is laid out.

[`moved-absolute-overflow.html`](../bench/moved-absolute-overflow.html) changes the container or the box in 144 ways and compares the scroll size of all boxes with a fresh layout. The series through `svgusecustompaint` fails 11, for a box in a float at the end, in a flex item at the end, below text that needs fewer lines, and at the bottom of such a container. With this entry all pass. The results are the same on the series through `popupopener`, stage 3192. An earlier version with 72 of the changes fails the same 11 with and without `movedoverflow` and `absoluteoverflow`.

The bug is upstream's: the unpatched pin fails 61 of the 144. Thirteen are changes of the container, among them the same 11. The other 48 move the box itself, which `absoluteoverflow` fixed in the series.

| Check, with this entry on the series through `svgusecustompaint` | Result |
|---|---|
| The check page for [formatting contexts](in-flow-formatting-contexts.md), one seed with 30 rounds | 5 of 14,620 comparisons fail instead of 134. All five are with subgrids. |
| `moved-overflow.html` | The "vertical" case fails, as before. |
| `append-children.html`, `block-changes.html` and `blocks-below-floats.html` | All pass. |
| `servo_fuzz.py --relayout`, 3,600 pages | `mathml-19006`, `idb-19170` and `edit-19274` fail before and after. `edit-19179` failed only before. An image in it had no width yet the first time. |

Of 14,356 WPT pages for layout and the DOM, four differ. Two more subtests of `cssom-view/scrollIntoView-fixed.html` pass, in each of 12 more runs. `flexbox-align-self-horiz-001-block.xhtml`, `flexbox-align-self-horiz-001-table.xhtml` and `scroll-marker-focus-scroll-crash.html` each failed once on one of the builds, and pass on both in each of 12 more runs.

Changing one of 8,000 ordinary sections takes the same time as before. The [results](../bench/compare/movedabsolutes) have every round. With `flow-root` sections the changes measured 9 to 12% faster, but nothing in this entry explains that. Speedometer 3 over five rounds has a geometric mean of 1.001 for before/after across 32 suites. `TodoMVC-JavaScript-ES6-Webpack` (0.983, 0.826–0.997) and `Editor-TipTap` (0.972, 0.918–0.995) were slower beyond their intervals. Over 24 pairs they are not: 1.01 (0.949–1.04) and 0.982 (0.941–1.06).

## Anchor positioning

A box that is anchored to a sticky element, or to something in another scroll container, moves when that scrolls. Servo lays these boxes out again to move them. An adjustment for that would scroll further and move them again: in WPT `anchor-scroll-to-sticky-005.html`, a scroll by 100px ended at 500px. Scroll anchoring ignores these extra layouts. They run only because an offset changed.

## Boxes without an area

A box without an area can't be an anchor, because it doesn't show the reader anything. A box whose contents are skipped by `content-visibility` is the exception. Its contents can appear once it is visible, and they should stay visible then. Without this, following a text fragment into such a box scrolled past the text.

## Scrolling by the user

Paint scrolls without waiting for layout. A new position from layout would undo what the user has scrolled in the meantime, so layout sends the distance of each adjustment, and Paint adds it to its own position. In the other direction, Paint sends the epoch of its display list with each position, and layout adds the adjustments that this display list did not have.

## Results

The two saved comparisons have the same 6,624 pages: those that scroll, those that use the affected features, and every other page with a script that mentions scrolling or overflow.

| Stages | Passing pages | `css-scroll-anchoring` pages |
| --- | --- | --- |
| `hiddenscroll` | 4,689 | 30 of 86 |
| `movedoverflow` and `absoluteoverflow` | 4,689 | 29 |
| `overflowanchor` |  | 32 |
| `scrollanchor` |  | 74 |
| `anchorsuppress` |  | 83 |
| `anchorpriority` |  | 84 |
| `anchorscrolling` | 4,746 | 84 |

`after-scrollable-range-shrinkage-003.html` passed before `movedoverflow` because the old scroll height kept the position from being limited. It fails with the right height alone, and passes again with scroll anchoring.

Two `css-scroll-anchoring` pages still fail, as before. `history-restore-anchors.html` needs the scroll position to be restored after a reload. `contenteditable-insert-line-at-top.tentative.html` times out, and the cause was not looked into.

Three gains outside `css-scroll-anchoring` were repeated 12 times. They failed every time before and passed every time after: `instant-resnap-to-target.tentative.html`, `after-transition-reload.html` and `manual-scroll-reload.html`.

### Results that vary

These pages were lost in the saved comparisons, or varied in earlier ones. The table counts the passes of the assertion that varied most in 12 runs of each build:

| Page | Before | After |
| --- | --- | --- |
| `iframe-document-preserve.window.html` | 9 | 6 |
| `moveBefore-range-iframe-crash.html` | 9 | 11 |
| `navigation-unload-same-origin-fragment.html` | 5 | 4 |
| `history-interface/001.html` | 6 | 6 |
| `pointerevent_pointercapture_in_frame.html?touch` | 10 | 10 |
| `scroll-marker-in-display-none-column-crash.html` | 9 | 6 |

The last page timed out in some of these runs, and in none of 40 more runs of each build with less running beside it.

`embedded-svg-document-fragment-does-not-scroll-parent.tentative.html` fails for a reason that was there before. Servo scrolls the parent document to an embedded SVG document that has a fragment. A page that watches `scrollY` saw this in all three runs of both builds, for `object`, `embed` and `iframe`. The test then loads an HTML document that also scrolls the parent, and only notices the first scroll if a frame comes in between. In 40 runs, its three assertions passed this often:

| Element | Before | Overflow fixes | All stages |
| --- | --- | --- | --- |
| `object` | 38 of 40 | 36 of 39 | 37 of 40 |
| `embed` | 36 of 40 | 33 of 39 | 27 of 40 |
| `iframe` | 29 of 40 | 33 of 39 | 30 of 40 |

So `embed` fails more often with scroll anchoring. The extra scroll is the same on both builds, but what changes the timing was not found.

Two more pages went wrong once in the saved comparisons, and were run 12 more times on each build. `moveBefore-iframe-crash.html` passed every time. `animated-opacity.html` ended in an error 6 times before and 8 times after.

### Scrolling with the wheel

WebDriver sent wheel input while a script inserted 24 to 32 blocks of 100px above. In three runs of each build, the text on screen ended 2,400px to 2,800px away from where the wheel alone would put it before these stages, and exactly there after.

### Content processes

With `--multiprocess`, the 86 `css-scroll-anchoring` pages give the same totals: 30 before, 84 after, and no panics.

### Layout cost

`servo/bench/scroll-anchoring-cost.html` changes the height of the first block above 5,000 others and forces a layout. These are milliseconds from 60 interleaved runs of each optimized build. The machine switched between a fast and a slow state, so the table has the lower quartile. The differences between the medians agree with these to within 0.3ms.

| Page | Before | Overflow fixes | All stages, preference off | All stages |
| --- | --- | --- | --- | --- |
| Never scrolled | 4.63 | 5.00 | 4.92 | 4.93 |
| Scrolled once | 4.72 | 5.03 | 4.96 | 4.97 |
| Scrolled before each change | 4.88 | 5.19 | 5.10 | 6.48 |
| 200 scrolled boxes as well | 4.92 | 5.31 | 5.25 | 5.37 |

The overflow fixes add about 0.3ms (6–8%), because every block that moved has its overflow worked out again. Scroll anchoring adds next to nothing to that until the page scrolls. The next layout then has to look for a new anchor, which takes about 1.4ms here.

### Relayout

`scripts/servo_fuzz.py --relayout` ran 1,200 pages of the kinds `layout`, `mixed` and `dom` on each build. Scroll anchoring makes a scroll position depend on earlier changes, which a fresh layout can't repeat. The script scrolls everything back to its start before it compares, and anchoring does nothing there, so the comparison stays valid. It covers the positions of boxes, not scroll positions. `servo/bench/scroll-anchoring.html` checks those after each kind of change.

`dom-54` and `dom-397` differ from a fresh layout on both builds. `dom-159` does so in some runs, with and without these stages.

## Differences

- A smooth scroll clears the anchors for as long as it runs. A change before the visible content then moves that content.
- Matches of find-in-page are not candidates for the anchor.
- Changes to `translate`, `rotate`, `scale` and the `offset` properties suppress an adjustment, as in Chromium. The specification only lists `transform`. `compat_scroll_anchoring_transforms_enabled` turns this off. Chromium also does this for `zoom`, and Servo doesn't.
- The focused text field stays in place, as the specification says. Chromium moved it in `servo/bench/scroll-anchoring.html`.
- A container that is removed and inserted again before the next layout keeps its position, with or without these stages. Chromium resets it. Three checks in `servo/bench/scroll-anchoring.html` fail because of this. [`hiddenscroll`](hidden-scroll-offsets.md#differences-from-chromium) has the same difference.
