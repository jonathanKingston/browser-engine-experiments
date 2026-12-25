# Layout work that grew with the page

Three issues measured layout costs that grow faster than the content, or with content that did not change. Each section says what was changed, what was measured and what is left.

Timings are from release builds with Servo's own settings, headless at 1024×768, on a 4-core Linux x86-64 container. `head` is the series through `hyphensproperty` and `base` is the unpatched pin `158dd1a988`. Each round runs the builds one after the other. The ratio is the median of the per-round ratios, with a 95% bootstrap interval. [`paired.py`](../bench/compare/paired.py) prints these tables from the saved rounds.

## Inline boxes in one formatting context (`inlineboxpath`)

[#147](https://github.com/jonathanKingston/browser-engine-experiments/issues/147): line layout asks `InlineBoxes::get_path` which inline boxes to end and start when it moves to an item in another inline box. At the start of a line it asks from the root. The answer came from a scan over the start and end of every inline box between the two positions, so a formatting context with N inline boxes on about N lines took N² steps. Upstream Servo does the same.

Each inline box now records its parent when it starts. The path follows the ancestors of the two boxes to where they meet, so it costs their nesting depth. The list of start and end tokens is gone, and each box keeps the position it had in that list, which orders a box after its ancestors.

[`inv-inline.html`](../bench/compare/pages/inv-inline.html) has N sibling spans of three words in one 700 px block, and changes the width between 650 and 700 px. Times in ms over 7 paired rounds, in [`inv.jsonl.gz`](../bench/compare/inlineboxpath/inv.jsonl.gz).

| Page | Metric | base | head | inlineboxpath | inlineboxpath / head (95% interval) |
|---|---|---:|---:|---:|---:|
| 1,500 spans | relayout | 6.27 | 7.17 | 4.32 | 0.623 (0.543–0.633) |
| 6,000 spans | relayout | 62 | 67.7 | 17.9 | 0.263 (0.26–0.273) |
| 24,000 spans | relayout | 731 | 781 | 79.5 | 0.103 (0.102–0.114) |
| 24,000 spans | build | | 1,150 | 454 | 0.397 (0.383–0.399) |
| 24,000 spans, ten to a `<p>` | relayout | 57 | 67.9 | 67.3 | 1.02 (0.887–1.02) |
| 24,000 spans in a `<pre>`, six to a line | relayout | 650 | 686 | 64.9 | 0.0944 (0.0938–0.0982) |
| 6,000 spans nested four deep | relayout | 255 | 273 | 47.9 | 0.174 (0.172–0.183) |

Relayout now grows with the number of spans: 4.2 times from 1,500 to 6,000 and 4.4 times from 6,000 to 24,000. Peak memory is unchanged, within 1%. The issue measured Chrome at 32 ms for the 24,000 spans on another machine, where the series took 618 ms.

Checks:

- The old scan and the new walk give the same path for every pair of boxes in 2,000 random trees of up to 40 boxes, 1.1 million pairs.
- [`inline-box-path.html`](../bench/inline-box-path.html) builds 28 random inline trees of up to 3,000 items with nested boxes, blocks inside inlines, ruby, bidirectional text, `::first-line`, floats and positioned boxes, lays each out at four widths from 1 px to 100,000 px, and adds one chain 300 boxes deep. It prints a digest of every client rectangle. `head` and `inlineboxpath` print the same 113 digests.
- `scripts/servo_fuzz.py --relayout` on 600 layout and mixed pages, seeds 147000 to 147299: 600 pass on `head`, 599 on `inlineboxpath`. The one page, `layout-147167`, has a root that is 443 or 448 px tall from run to run. In 12 more runs each it differed 3 times on `head` and twice on `inlineboxpath`.
- 6,997 WPT pages in `css/css-inline`, `css-ruby`, `css-pseudo`, `css-text`, `css-text-decor`, `css-writing-modes`, `css-position`, `cssom-view` and the CSS2 `linebox`, `bidi-text`, `text` and `normal-flow` directories: 5,836 pass before and 5,837 after, with no lost pass or assertion. The one change is `css-text/white-space/trailing-space-before-block-in-inline-001.html`. In six more runs of each build it failed three times on `head` and once on `inlineboxpath`, so the saved gain is not one.

The WPT runs used the builds with Servo's own release settings, the same ones as the timings.

## One change on a long page (`blockrebuild`)

[#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139): a single change to a page of ordinary blocks costs time in proportion to the page. The issue names three causes: the box tree is built again from the root, the stacking context tree is built from scratch, and layout walks the whole tree. `blockrebuild` is a first step on the first cause. The other two are as they were.

### Where the time goes

[`inv-incr.html`](../bench/compare/pages/inv-incr.html) has N sections of a heading and a 30-word paragraph, changes one thing and forces a layout. On `head`, changing the text of the last paragraph of 8,000 sections spends 3.5 ms on the box tree, 2.1 ms in layout and 11 ms on the stacking context tree.

When boxes change inside a block, layout looks upwards for a box it can build again in place. Only a box with an independent formatting context qualified. A paragraph does not have one, and neither do the blocks around it, so the search ended at the root: the whole box tree was constructed again. Boxes of unchanged elements are kept, but each of them is visited to find that out.

### What changed

A block that shares its parent's formatting context now keeps the one thing its parent passed down when it was built, and its contents are replaced in its own box, the same way as for an independent formatting context. The search then ends at the paragraph.

The box above is still rebuilt, as before, when

- the block is the root, the `<body>` or a `<legend>`, floats, is positioned, or no longer is a block of this kind;
- the block has a `::first-line` or `::first-letter` style, or an ancestor in the same formatting context has one. The existing code already starts from the outermost such ancestor;
- whether the block contains floats changes, because each block up to the formatting context root records that;
- eight blocks have already been rebuilt in place in this layout. A box that is built again builds its damaged children in parallel, and a block rebuilt in place is built on its own. Without the limit, inserting at the start of a 3,000-item list, which damages every item, took 1.2 times as long (1.19–1.26). With it the ratio is 1.02 (0.977–1.05).

### Timings

Times in ms over 7 paired rounds, in [`incr.jsonl.gz`](../bench/compare/blockrebuild/incr.jsonl.gz).

| Sections | Change | base | head | blockrebuild | blockrebuild / head (95% interval) |
|---:|---|---:|---:|---:|---:|
| 500 | text of the first paragraph | 0.76 | 0.97 | 0.72 | 0.742 (0.657–0.827) |
| 500 | text of the last paragraph | 0.78 | 1.03 | 0.69 | 0.67 (0.616–0.806) |
| 500 | append a section | 0.91 | 1.19 | 1.18 | 0.991 (0.893–1.11) |
| 500 | padding of one section | 0.48 | 0.66 | 0.72 | 1.09 (1.03–1.29) |
| 2,000 | text of the first paragraph | 2.33 | 3.3 | 2.5 | 0.758 (0.73–0.831) |
| 2,000 | text of the last paragraph | 2.44 | 3.26 | 2.5 | 0.72 (0.684–0.772) |
| 2,000 | append a section | 2.78 | 3.76 | 3.75 | 0.986 (0.947–1.03) |
| 2,000 | padding of one section | 1.73 | 2.34 | 2.48 | 1.07 (1–1.09) |
| 8,000 | text of the first paragraph | 9.05 | 16.4 | 11.4 | 0.725 (0.574–0.864) |
| 8,000 | text of the last paragraph | 8.88 | 16 | 10.3 | 0.62 (0.58–0.886) |
| 8,000 | append a section | 11.4 | 17.8 | 17.6 | 1.05 (0.978–1.07) |
| 8,000 | padding of one section | 6.29 | 10.5 | 10.4 | 0.972 (0.899–1.1) |
| 8,000, sections are `flow-root` | text of the last paragraph | 12.1 | 20 | 19.2 | 1.03 (0.96–1.07) |
| 3,000 list items | insert at the start | 3.76 | 108 | 110 | 1.02 (0.977–1.05) |
| 6,000 spans | change the width | 62.6 | 69.3 | 66.5 | 0.959 (0.949–1.08) |

A text change takes about 0.7 times as long at every size. Appending a section and changing padding are unchanged: the first rebuilds the block that holds all the sections, which visits each of them as the root did, and the second never built boxes.

The `head` build above was built from a clean tree and `blockrebuild` on top of an earlier build. The same `head` sources built that second way (`head2`) use 2 to 3% more memory and measure up to 7% slower than the clean build in the same rounds, which is where the padding rows above 1 come from. Against `head2`, in [`incr-same-build.jsonl.gz`](../bench/compare/blockrebuild/incr-same-build.jsonl.gz):

| Sections | Change | head2 | blockrebuild | blockrebuild / head2 (95% interval) |
|---:|---|---:|---:|---:|
| 500 | text of the last paragraph | 1.04 | 0.71 | 0.74 (0.6–0.791) |
| 500 | padding of one section | 0.72 | 0.69 | 1 (0.861–1.1) |
| 2,000 | text of the last paragraph | 3.47 | 2.36 | 0.677 (0.647–0.721) |
| 2,000 | padding of one section | 2.43 | 2.49 | 1.03 (0.954–1.1) |
| 8,000 | text of the last paragraph | 16.3 | 10 | 0.643 (0.596–0.692) |
| 8,000 | append a section | 18.8 | 18.1 | 0.942 (0.93–1.06) |
| 8,000 | padding of one section | 11.9 | 9.36 | 0.82 (0.784–0.936) |
| 8,000 | peak memory, MB | 416 | 418 | 1 (0.998–1) |

In a profile of 400 text changes at 8,000 sections, box construction falls from 10.5% of the samples to 0.5%. The stacking context tree is then 47% of them.

### The series is slower here than the unpatched pin

The issue measured the same cost on the series and on unpatched Servo, at stage 566. That is no longer so. At 8,000 sections the pin `158dd1a988` changes the last paragraph in 8.88 ms and `head` in 16 ms, and the gap grows with the page: 0.75 at 500 sections, 0.72 at 2,000, 0.55 at 8,000. Both builds make the same fragment tree for a section. In profiles of 400 text changes, the functions that build the stacking context tree take about 1,760 samples on the pin and 3,840 on `head`, of 7,000 and 9,670. Peak memory is 9% higher, which does not explain a walk that takes twice as long. I did not find which stages did this.

### Checks

- [`block-changes.html`](../bench/block-changes.html) has 71 cases. Each builds some markup, lays it out, changes it and lays it out again: text that grows, shrinks or empties, blocks added and removed, the first and the last float in a block, blocks that start or stop floating, being positioned, establishing a formatting context, or being inline, hidden, `contents`, flex or a list item, `::first-line` and `::first-letter` on the block and on ancestors, legends, list items, counters, blocks inside inline boxes, columns, tables, flex, grid, margins that collapse, 20 and 40 siblings changed at once, and 40,000 characters of text. The page then hides and shows the root, which builds every box again, and compares the rectangles of every element and of the text. All 71 are equal on `base`, `head` and `blockrebuild`.
- `scripts/servo_fuzz.py --relayout` on 800 layout and mixed pages, seeds 139000 to 139399: 799 pass. `mixed-139126` reports a `div` that is 300 px wide after its changes and 0 px in the layout from scratch. It does the same on `head` in three runs of three, so the change did not cause it. Reduced, the page is a `ResizeObserver` that sets a random width on a `div` in a `<body>` with `content-visibility: hidden`, so the two layouts need not agree. The pin panics on the page for another reason.
- 13,209 WPT pages: the 7,138 used for `markerrebuild` (lists, generated content, `css-display`, `css-contain`, `css-multicol`, `css-break`, `css-position`, `css-inline`, `cssom-view`, CSS2 `normal-flow` and others) and 6,071 more in `css-flexbox`, `css-tables`, `css-sizing`, `css-overflow`, `css-box`, `css-text/white-space` and the CSS2 `floats`, `floats-clear`, `margin-padding-clear`, `box-display` and `positioning` directories. 11,304 pass on `head` and 11,305 with `blockrebuild`. Three pages differ, and none of them differs when run again:
  - `css-overflow/scroll-markers/scroll-marker-focus-scroll-crash.html` timed out in the `blockrebuild` run. Alone, it passes six times out of six on both builds.
  - `css-tables/caption-orthogonal-margin-in-table-block-axis.html` passed one more assertion in the `blockrebuild` run. Alone, that assertion fails six times out of six on both builds.
  - `css-inline/text-box-trim/text-box-trim-initial-letter-start-001.html` failed in the saved `head` run. It passes six times out of six on both builds, as found for `markerrebuild`.

### What is left

- The stacking context tree is built from scratch after every layout. With the box tree out of the way it is the largest part of a single change, 47% of the samples.
- Layout still starts at the root, with a cache hit for each unchanged block.
- A change to the children of a block with many children visits all of them, as in “append a section”.
- More than eight damaged blocks in one layout fall back to the old path. Letting the box above them rebuild in place, which builds them in parallel, would be faster than both.
- The series is slower than the pin on this page. In the profile of `head`, 58% of the samples in `Fragment::build_stacking_context_tree` are on the first read of a line's `PositioningFragment`, the test of `IS_COLUMN_FRAGMENT`, about 1,060 samples. On the pin the first read of the same fragments, inside `PositioningFragment::build_stacking_context_tree`, is within a function that takes 130 samples in all. So the line fragments are slower to reach on `head`, not more numerous.
