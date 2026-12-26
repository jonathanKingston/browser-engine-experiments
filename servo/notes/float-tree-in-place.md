# Changing the tree of float positions in place

`floattreeinplace` is a part of [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139). Servo keeps the edges of floats in a balanced tree of bands, one for each range of positions with the same edges. The tree never changed. Each insertion or change of a range made new nodes from the root down, and a float needs up to three of those. With a float in each of 8,000 sections, this took about 43% of the time of a change once the [other parts](blocks-below-floats.md) are in place.

The same steps now change the nodes in place. `Arc::make_mut` copies a node only if something else still holds it. That is so after a float with `shape-outside`, which starts a second tree for lines from the first, and for copies of the layout state.

No layout is skipped, so there is nothing new to invalidate.

## Checks

- A test that isn't part of the entry ran the old and the new tree next to each other. They had the same nodes and levels after each of 298,894 random changes, and so did the copies made along the way. That was before the entry was moved to the end of the series, which didn't change it.
- Servo's tests for floats pass. A new one checks that a change to a tree doesn't affect its copies.
- The check page, the fuzzer and the WPT pages ran on a chain of builds that ends with this entry. The [note on blocks below floats](blocks-below-floats.md#checks) has the results. The three WPT pages that differ here pass every time or also fail some of the time without it.

## Timings

Medians in ms over five paired rounds, for 8,000 sections with a float in each. Before is the series through `serializedbodytypes` with `blocksbelowfloats` and `blocksbesidefloats`. The [results](../bench/compare/blocksbelowfloats) have every round.

| Change | Before | After | Ratio (95% interval) |
|---|---:|---:|---|
| Append a section | 95.7 | 71.4 | 1.33 (1.09–1.36) |
| Change the first text | 89.3 | 66.8 | 1.35 (1.31–1.37) |
| Change the last text | 91 | 66.2 | 1.37 (1.34–1.41) |
| Change a padding | 90.6 | 66.3 | 1.36 (1.35–1.4) |

With all three entries, such a change takes about a third of the time that it takes without them. Changing the first text goes from 200 ms to 66.8.

Pages without floats or with a single one don't change clearly, and neither does peak memory. At stage 2994, building all boxes of 2,000 sections again shows no clear difference. Speedometer 3 over five rounds has a geometric mean of 1.013 for before/after there, across 32 suites that range from 0.918 to 1.19.

## What is left

The bands of all floats stay in the tree until the end of the formatting context, although most are far above the position of the layout. Blocks with floats inside were laid out each time at this point. [`blockswithfloats`](blocks-below-floats.md) keeps them.
