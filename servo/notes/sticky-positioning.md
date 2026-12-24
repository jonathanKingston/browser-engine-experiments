# Sticky positioning

The entries from `stickyinline` to `stickypadding` make `position: sticky` follow [CSS Positioned Layout](https://drafts.csswg.org/css-position/#stickypos-insets) in more places. Together, they pass 23 more WPT pages. Safari passes all of them, and Firefox all but four.

## How it works

Layout gives each sticky box a frame in the scroll tree, and WebRender moves it while the page scrolls. A frame has fixed bounds, so layout has to know them all in advance. `display_list/sticky.rs` collects the frames and finishes them after it has seen every box.

- **Containing block.** It passes unchanged through line boxes, inline boxes, anonymous boxes, rows, row groups and the table grid.
- **Inline boxes.** All fragments of an inline box share a frame. Its area is the union of the fragments.
- **Nested boxes.** An inner sticky box can have the same containing block as an outer one, like a cell in a header. The outer box moves it, but both have to stop at the same edge. For each side, layout works out which box moves first. The inner one gets an extra frame that moves it with the outer box only as far as needed.
- **Fixed boxes.** Nothing scrolls them, and WebRender doesn't know the viewport there. Layout calculates the offset itself and allows only that one.

## Known differences

- `css-position/sticky/position-sticky-input-box-gets-focused-after-scroll` gets worse. It passed only because the sticky box in it never moved. Focus should [scroll to the position without the sticky offset](https://drafts.csswg.org/css-position/#stickypos-scroll). Firefox and Safari fail it too.
- In our random pages, Chromium can move a box that is already in view, if an outer sticky box with another containing block holds it there and an inline box is in between. We leave it in place.

## Checks

- The [saved results](../results/focused.md) cover 1,081 pages of `css-position`, `css-tables` and `cssom` for each entry. A run of 24,401 pages for all entries lost no other page.
- With `compat_sticky_scroll_padding_enabled` off, those 1,081 pages give the results of `stickycontentbox`.
- Three pages with 313 cases compare positions with Chromium 159 at several scroll offsets. Twenty-one differ, by up to 4 px where an inline box has another height, or by a table row height that Servo already got wrong.
- Of 900 random trees, 568 have the same layout in Chromium without sticky boxes. With them, 57 differ. All but three do so by less than 5 px, mostly from text heights. One of the three comes from the row heights of a stretched table, which these patches don't change. The others are the Chromium case above. Before, 138 of 194 trees differed.
- The same pages made random script changes, and compared each with a fresh layout. The mismatches are the same as without these patches: the scroll range stays too long after an element is removed.
