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

## Searching the children: `hittestindex`

After `hittestcull` a hit test still asked about every child of a box that it entered. `hittestindex` gives a box with 16 or more children two numbers per child, kept for one stacking context tree with the bounds: the lowest bottom edge among the child and the ones before it, and the highest top edge among the child and the ones after it. Both only grow along the list, whatever order the children are placed in, so two binary searches give the range of children that can reach the point. `PaintTraversalHandler` gains `children_to_visit` for this, and the traversal visits only that range.

- Children that are placed out of order, as with `flex-direction: column-reverse` or negative margins, make the range wider and never wrong.
- Only the vertical axis is searched. A box whose children follow each other sideways visits all of them, as before.
- A table wrapper paints its grid before its captions, so it visits all of its children.
- A child that a hit test cannot find, such as the placeholder of a positioned box, takes no room in the range.
- The range has the same allowance for `f32` rounding as the bounds, and nothing is left out under an origin beyond half of the `Au` limit.

It is stale in the same way as the bounds and guarded the same way: it carries the number of the stacking context tree and the number of children, and a hit test that finds another number visits everything.

### Rebase

Both entries were measured again on the series through `timerclear`, after the seven `sticky…` stages changed how sticky boxes get their spatial nodes. `hittestcull` needed no change beyond its context lines.

### Refit to stage 1756

The view transition stages changed the lines around both entries, but the entries needed no other change. They now follow the `svghit` entries and `svgserializelate`, and were checked together with them:

- The double-run build on 270 fuzzer pages (seeds 500 to 529 of each kind): 1,053,064 hit tests agree, none differ.
- [`hit-test-transitions.html`](../bench/hit-test-transitions.html) hit tests before, during and after four view transitions, with SVG shapes drawn outside their box: 47,128 agree, none differ. `hit-test-edges.html` (6,724) and `hit-test-sticky.html` (11,858) also agree everywhere.
- WPT, the 1,054 pages above and all of `css/css-view-transitions`, 1,607 in all: 1,089 pass before, 1,088 with `hittestcull` and 1,088 with `hittestindex`. The two pages that changed, `new-content-is-inline.html` and `old-content-captures-clip-path.html`, also vary in 8 repeats without these entries.

The timings below were not repeated.

### Checks

- The double-run build on 540 fuzzer pages, on the series through `columnflexswitch`: 2,106,164 hit tests agree, none differ. The same with the search on for every box with 2 or more children: 2,106,164 agree, none differ.
- The double-run build on the series through `timerclear`, 269 fuzzer pages: 1,061,247 agree, none differ. One page (`canvas`, seed 120) is killed for lack of memory with and without these entries, before any hit test.
- [`hit-test-sticky.html`](../bench/hit-test-sticky.html) has sticky paragraphs, inline boxes, table rows, row groups and cells, flex and grid items, inside scroll containers, a transform and a fixed box, scrolled to six positions and changed from script: 11,858 agree, none differ. [`hit-test-edges.html`](../bench/hit-test-edges.html): 6,724 agree, none differ.
- WPT, the same 1,054 pages as above: 657 pass on the series, with `hittestcull` and with `hittestindex`. One subtest of `pointerevent_pointercapture_in_frame.html?touch` passes in the run with `hittestcull` and fails in the run before; it does both on either build in 6 repeats.

### Timings

The series through `timerclear`, 8 paired rounds, ms per call on [`inv-hit.html`](../bench/compare/pages/inv-hit.html). The page's timer resolves 0.01 ms, which is where the last column ends up. The rounds are in [`hittestindex/inv.jsonl.gz`](../bench/compare/hittestindex/inv.jsonl.gz).

| Page | Metric | Series | `hittestcull` | `hittestindex` | `hittestcull` / `hittestindex` (95% interval) |
|---|---|---:|---:|---:|---:|
| 1,000 `<p>` | `elementFromPoint` | 1.56 | 0.11 | 0.01 | 11 (11–12) |
| 5,000 `<p>` | `elementFromPoint` | 7.89 | 0.56 | 0.01 | 56 (55–58) |
| 20,000 `<p>` | `elementFromPoint` | 40.8 | 2.24 | 0.01 | 224 (220–227) |
| 20,000 `<p>` | `elementsFromPoint` | | 2.22 | 0.01 | 222 (218–227) |
| 20,000 `<p>`, scrolled | `elementFromPoint` | | 2.21 | 0.01 | 221 (219–222) |
| 5,000 nested `<div>` | `elementFromPoint` | 10.2 | 0.56 | 0.01 | 56 (55–57) |

One run each with a finer timer, 2,000 calls on 20,000 paragraphs, µs per call:

| Page | `hittestcull` | `hittestindex` | `getBoundingClientRect` for scale |
|---|---:|---:|---:|
| plain paragraphs | 2,180 | 2.9 | 1.3 |
| a `position: relative` `<span>` in each | 3,850 | 1,140 | 1.4 |
| `position: relative` paragraphs with a `position: absolute` `<span>` in each | 5,530 | 3,210 | 2.1 |

The 100 hit tests of the page probe, 4 paired rounds ([`hittestindex/pages.jsonl.gz`](../bench/compare/hittestindex/pages.jsonl.gz)):

| Page | `hittestcull` | `hittestindex` | Ratio (95% interval) |
|---|---:|---:|---:|
| ECMA-262 | 0.725 | 0.595 | 1.20 (1.14–1.62) |
| HTML Standard | 70.0 | 49.4 | 1.42 (1.40–1.44) |

## Still open in #133

- **Positioned boxes are asked one at a time.** The traversal finds them in the stacking context tree, not through their parents, so neither entry narrows them down. With 20,000 of them a hit test takes 1.1 to 3.2 ms, about 60 ns for each, and this is what is left on the HTML Standard (0.49 ms a hit test), where each heading and definition has a positioned link. A search like the one for children needs the positioned boxes of a stacking context grouped by spatial node first.
- **The walk is still back to front.** With plain content a hit test now costs about 3 µs against 1.3 µs for any layout query, so stopping at the first hit could save under 2 µs. With many positioned boxes the cost is in asking each of them whether the point is inside, which a walk from the front still does until it finds a hit. Not done.
- **Nothing caches the last result.** It would save the same 2 µs on plain content, and the 1 to 3 ms above only when the same point is asked again with no change in between. Not done.
