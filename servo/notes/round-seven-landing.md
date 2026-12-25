# Landing round seven

Stages 2031 to 2977, `accentcolor` to `initialbodycolor`, landed together on 25 December 2026. The first 931 were pending entries from many pull requests. The last 16, from `highlightroots` on, fix what the combination broke.

## Comparisons

171 of the 278 batches had no saved comparison when they landed. Their entries only listed the pages that they fix. A build of each batch alone would have taken days, so all of WPT ran once before the round and once after it, on [six Linux runners](https://github.com/jonathanKingston/browser-engine-experiments/actions/runs/51804825731).

123 of these batches now have the listed pages of their entries cut out of that run, with `recorded_sources` naming the two builds: `firstletterfloat` and `navigationcanceling`. So such a comparison says that the pages changed in the round. It doesn't show that this batch changed them. The other 48, with 104 stages, listed no page and joined the batch after them. `navigationcanceling` has every page that changed in the round, so no loss is left out.

The 16 fixes were compared on their own, before and after: 1,576 pages, of which 1,359 passed before and 1,396 after, with no loss. `svg/painting/svg-with-outline.html` was left out. It draws text before its font has loaded now and then, on both builds.

## Results on Linux

| | Before | After |
| --- | --- | --- |
| Pages that pass, of 128,648 | 109,355 | 113,910 |
| Pages that no longer pass | | 129 |
| New crashes | | 15 |

A page only counts as lost if it failed twice. The entries had recorded 54 of the losses before. The rest led to the 16 fixes, which are not in the table. They win back 37 pages, 12 of them crashes.

These runs use the test builds with the `rtc` backend. The scored runs are on macOS with real media, and their totals differ.

## Losses that stay

* An entry already names the loss: `step-timing-functions-syntax`, `mask-image-url-local-mask-shadow-dom`, `filter-function-008`, `svg-relative-urls-001`, two pages of `filter-region-transformed-*`, two of `iframe-cross-origin-svg-filter-*` and two of `prefers-color-scheme-svg-image-*`.
* `clear-site-data/no-cors-fetch-window.https.sub.html`: the header now clears local storage, which has no partitions, so a response in one site clears it everywhere. `no-cors-fetch-iframe` passes in exchange.
* `svg/struct/scripted/autofocus-attribute.svg`: `document.activeElement` is null without a body, as in other browsers.
* `css/css-anchor-position/anchor-scroll-010.html`: a box that follows a sticky anchor adds to the scrollable overflow where it is painted. It should add to it where layout put it.
* `svg/extensibility/foreignObject/foreign-object-scale-scroll.html`: the reference shows scrollbars now. Servo draws a `foreignObject` as an image, which has none.
* `css/css-scroll-snap/snap-after-relayout/layout-follows-focused-targeted-block.html`: fails since scrollbars take space. The steps of the test work in a page of their own, so the cause is still open.
* `row-subgrid-orthogonal-writing-mode-001.html` of `grid-lanes`: a subgrid in an orthogonal subgrid is 12px too high. Both sides were a plain grid before.
* `pointerevents/pointerevent_touch-action-svg-none-test_touch.html`: the touch lands on the new scrollbar.
* `fs/FileSystemBaseHandle-postMessage-insecure-context.https.window.html`: needs the `opener` of a window in another process.
* Tentative tests: `event-dispatch`, `viewport-units-scroll-no-cycles-001`, `slot-element-focusable`, `slot-element-tabbable`, `interestfor-user-select`, `popover-anchor-nested-display`, `html-comment`, `vertical-scroll-disabled-scrollbar` and `caret-around-contenteditable-false`.

Some pages that failed before the round lost subtests: `properties-value-inherit-001` (40, about transition events), `form-controls/resets.html` (19, `overflow` of inputs is `hidden` and should be `clip`) and `fetch/h1-parsing/lone-cr.window.html` (4).
