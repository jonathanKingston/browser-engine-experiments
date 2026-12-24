# Hit tests that skip boxes

`hittestcull` is the first part of [#133](https://github.com/jonathanKingston/browser-engine-experiments/issues/133). Before it, `HitTest::run` visited every fragment of the document for each `elementFromPoint` call and each mouse event. The unpatched pin does the same.

## What changed

`PaintTraversalHandler` has a new method, `skips_box`. The paint traversal asks it before it visits a box in any pass, and leaves the box and its contents out when the answer is yes. The display list builder keeps the default, which is no.

The hit test answers from bounds that it keeps on each box fragment: the border box, joined with the bounds of everything the traversal reaches through the box. That covers floats, line boxes, text and the contents of atomic inlines. It does not need to cover stacking contexts and positioned boxes, because the traversal finds those in the stacking context tree and asks about each of them separately.

The bounds are not the scrollable overflow rectangle. That one leaves out content before the scroll origin and trailing spaces that hang, and a hit test finds both.

## When nothing is skipped

- The root element is hit anywhere in the viewport, so it is always visited.
- A replaced box with `overflow: visible` has no bounds, and neither has any box around it. The shapes of an inline SVG can then be hit outside its box, which the `svghit` entries rely on.
- The contents of a scroll container move with its scroll offset. Their bounds are in the coordinates they scroll in, and the container's own bounds only need its border box, because its clip keeps the contents inside. A box that got a spatial node without a clip would have no bounds. Nothing creates one today.
- `Au` sums are clamped at about 17.9 million pixels, so near that limit the result depends on the order of the terms. The traversal adds from the root down and the bounds from the leaves up. A box whose bounds reach a quarter of the limit has none, and nothing is skipped under an origin beyond half of it.
- The comparison allows a pixel, and more for large coordinates, because each fragment's own test rounds its rectangle to `f32`.

## Stale bounds

The bounds are stored with the number of the stacking context tree that they were computed for. Each tree gets a new number, so a rebuilt tree never reads old bounds, whatever happened to the fragments in between. Layout marks the tree as due for a rebuild before it changes any fragment. While that mark is set, a hit test visits everything.

The first hit test after a rebuild computes the bounds of the whole tree in one pass. That pass is cheaper than the three that the hit test made before, but a page that changes its layout on every frame still pays it on every hit test.

## Checks

[`hit-test-check.patch`](../bench/hit-test-check.patch) makes a build run each hit test twice, with and without skipping, and print whether the results agree. It is not part of the entry.

- [`hit-test-check.py`](../bench/hit-test-check.py) loads fuzzer pages in that build and probes a grid of points, before and after it scrolls the page and its scroll containers and changes margins, transforms, overflow, position and `pointer-events` from script. On 360 pages (40 seeds of each of the nine kinds) all 1,411,449 hit tests agreed. One page was killed with both results still equal. It was not saved, so it has not been run on the build without the patch.
- [`hit-test-edges.html`](../bench/hit-test-edges.html) has boxes at 17.9 and 33.5 million pixels, negative margins, an empty box with overflowing contents, scroll containers, floats, transforms, columns, a table, vertical text and replaced boxes with visible overflow. It scrolls to each of them and to the ends of the page, changes them, and ends by emptying and removing the document. All 6,724 hit tests agreed.
- The saved comparison ran 1,054 WPT pages: `css/cssom-view`, `pointerevents`, `uievents`, `svg/interact`, `inert`, popovers, image maps and every page that calls `elementFromPoint`, `elementsFromPoint` or a caret-from-point method. Both builds pass 655. One assertion of `pointerevent_pointercapture_in_frame.html?touch` changed. It passes four of six repeats before and three of six after, and two earlier comparisons recorded it changing as well.

## Timings

Release builds with Servo's own settings, headless at 1024×768, on a 4-core Linux x86-64 container. `head` is the series through `columnflexswitch`. Each round runs both builds one after the other. The ratio is the median of the per-round ratios, with a 95% bootstrap interval. [`paired.py`](../bench/compare/paired.py) prints these tables from the [saved rounds](../bench/compare/hittestcull).

One call on [`inv-hit.html`](../bench/compare/pages/inv-hit.html), in ms, over 10 rounds:

| Document | Operation | head | hittestcull | Ratio (95% interval) |
|---|---|---:|---:|---:|
| 1,000 `<p>` | `elementFromPoint` | 1.51 | 0.11 | 13.8 (13.7–14.5) |
| 5,000 `<p>` | `elementFromPoint` | 7.39 | 0.54 | 13.8 (13.4–14.3) |
| 20,000 `<p>` | `elementFromPoint` | 38.1 | 2.12 | 18.3 (17.8–19.0) |
| 20,000 `<p>` | `elementsFromPoint` | 37.7 | 2.12 | 18.1 (17.0–19.1) |
| 20,000 `<p>`, scrolled to the end | `elementFromPoint` | 40.0 | 2.15 | 19.2 (18.6–19.7) |
| 5,000 `<p>`, each in two `<div>`s | `elementFromPoint` | 9.12 | 0.49 | 18.6 (18.2–19.4) |

The page probe, 100 calls on a grid over the viewport, in ms, over 3 rounds:

| Page | head | hittestcull | Ratio (95% interval) |
|---|---:|---:|---:|
| ECMA-262 specification | 8,100 | 0.74 | 10,300 (9,480–11,400) |
| WHATWG HTML specification | 23,000 | 67.7 | 346 (325–357) |

The cost still grows with the number of children of the boxes that contain the point, because each child is asked in turn. `inv-hit.html` puts every paragraph in one box, which is why it gains less than the specifications do.

The unpatched pin has the same full walk, so no stage in between fixed this. Paired with `head` the same way (pin first in each round), one call on 20,000 `<p>` takes 28.1 ms on the pin and 36.3 ms on `head` (ratio 0.80, interval 0.76–0.82, 6 rounds), and the probe on the ECMA-262 page 6,670 ms against 7,920 ms (0.84, 0.82–0.86, 3 rounds). The second build of a round runs slower here whichever it is, so part of that gap is the order. The rounds are in `base-inv.jsonl.gz` and `base-pages.jsonl.gz`.

In those three rounds the other probes on the ECMA-262 page looked 4% to 9% slower. The second build of each round ran slower, whichever it was: with the order reversed, over 6 rounds, relayout is 483 ms against 489 ms (ratio 0.99, interval 0.97–1.01), the font restyle 1,310 against 1,290 (1.00, 0.99–1.04) and `querySelectorAll` 1.39 against 1.34 (1.03, 1.01–1.05).

Each box fragment grows by 24 bytes. Peak memory on the ECMA-262 page went from 906 MB to 913 MB (ratio 0.99, interval 0.97–1.00).

## Still open in #133

- A box with many children still asks each of them.
- The walk is still back to front. For `elementFromPoint` it could stop at the first hit if it ran front to back.
- Nothing caches the last result.
