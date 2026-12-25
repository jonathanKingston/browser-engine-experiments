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
