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

## Anchor positioning

A box that is anchored to a sticky element, or to something in another scroll container, moves when that scrolls. Servo lays these boxes out again to move them. An adjustment for that would scroll further and move them again: in WPT `anchor-scroll-to-sticky-005.html`, a scroll by 100px ended at 500px. Scroll anchoring ignores these extra layouts. They run only because an offset changed.

## Boxes without an area

A box without an area can't be an anchor, because it doesn't show the reader anything. A box whose contents are skipped by `content-visibility` is the exception. Its contents can appear once it is visible, and they should stay visible then. Without this, following a text fragment into such a box scrolled past the text.

## Scrolling by the user

Paint scrolls without waiting for layout. A new position from layout would undo what the user has scrolled in the meantime, so layout sends the distance of each adjustment, and Paint adds it to its own position. In the other direction, Paint sends the epoch of its display list with each position, and layout adds the adjustments that this display list did not have.

## Differences

- A smooth scroll clears the anchors for as long as it runs. A change before the visible content then moves that content.
- Matches of find-in-page are not candidates for the anchor.
- Changes to `translate`, `rotate`, `scale` and the `offset` properties suppress an adjustment, as in Chromium. The specification only lists `transform`. `compat_scroll_anchoring_transforms_enabled` turns this off. Chromium also does this for `zoom`, and Servo doesn't.
- The focused text field stays in place, as the specification says. Chromium moved it in `servo/bench/scroll-anchoring.html`.
- A container that is removed and inserted again before the next layout keeps its position, with or without these stages. Chromium resets it. Three checks in `servo/bench/scroll-anchoring.html` fail because of this. [`hiddenscroll`](hidden-scroll-offsets.md#differences-from-chromium) has the same difference.
