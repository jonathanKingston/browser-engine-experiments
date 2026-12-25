# Changing the tree of float positions in place

`floattreeinplace` is a part of [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139). Servo keeps the edges of floats in a balanced tree of bands, one for each range of positions with the same edges. The tree never changed. Each insertion or change of a range made new nodes from the root down, and a float needs up to three of those. With a float in each of 8,000 sections, this took about 43% of the time of a change once the [other parts](blocks-below-floats.md) are in place.

The same steps now change the nodes in place. `Arc::make_mut` copies a node only if something else still holds it. That is so after a float with `shape-outside`, which starts a second tree for lines from the first, and for copies of the layout state.

No layout is skipped, so there is nothing new to invalidate.

## Checks

- A test that isn't part of the entry ran the old and the new tree next to each other. They had the same nodes and levels after each of 298,894 random changes, and so did the copies made along the way.
- Servo's tests for floats pass. A new one checks that a change to a tree doesn't affect its copies.
- [`blocks-below-floats.html`](../bench/blocks-below-floats.html) with `?rounds=8&seed=61` compares changed layouts with fresh ones. All 15,232 are equal before and after.
- `servo_fuzz.py --relayout` fails on the same three of 3,600 pages before and after: `idb-9016`, `canvas-9063` and `dom-9211`.
- WPT on `css/CSS2`, `css-flexbox`, `css-grid`, `css-tables`, `css-position`, `css-overflow`, `css-contain`, `css-lists`, `cssom-view` and `dom` differs on three of 14,356 pages. Over 12 repeats, `iframe-document-preserve.window.html` fails 7 times on both builds, and the other two pass every time on both. `moveBefore-iframe-crash.html` timed out once before. `flexbox-align-self-baseline-horiz-001a.xhtml` failed once after. It has no floats, and it also failed once on an older build without this entry.

## Timings

Medians in ms over eight paired rounds, for 8,000 sections with a float in each. The [results](../bench/compare/floattreeinplace) have every round.

| Build | Change | Before | After | Ratio (95% interval) |
|---|---|---:|---:|---|
| Series through `firstletterfloat` | Append a section | 223 | 193 | 1.13 (1.11–1.19) |
| | Change the first text | 223 | 188 | 1.16 (1.1–1.19) |
| | Change the last text | 223 | 192 | 1.14 (1.1–1.21) |
| | Change a padding | 218 | 189 | 1.17 (1.11–1.21) |
| With the five pending entries for #139 | Append a section | 106 | 72.7 | 1.47 (1.4–1.52) |
| | Change the first text | 99.4 | 67.4 | 1.49 (1.44–1.54) |
| | Change the last text | 99.2 | 68.1 | 1.49 (1.41–1.57) |
| | Change a padding | 101 | 69.4 | 1.46 (1.42–1.54) |

The five are `blockrebuild`, `plainboxes`, `appendinplace`, `blocksbelowfloats` and `blocksbesidefloats`.

Building all boxes of 2,000 such sections again takes 152 ms instead of 158 ms, a ratio of 1.05 (1.04–1.09). Pages without floats or with a single one don't change clearly. The lowest ratio there is 0.943 (0.921–1.04), for a padding without floats. Peak memory doesn't change clearly either.

Speedometer 3 over six rounds has a geometric mean of 1.007 for before/after across 32 suites, which range from 0.946 to 1.05.

## What is left

The bands of all floats stay in the tree until the end of the formatting context, although most are far above the position of the layout. Blocks with floats inside are laid out each time.
