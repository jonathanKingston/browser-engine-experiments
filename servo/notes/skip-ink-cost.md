# What skip-ink costs per frame

`skipink` makes underlines and overlines leave gaps around the ink of glyphs. Its stress page, 4,000 underlined links of 20 letters that change colour on each frame, went from 27 to 38 ms per frame. `skipinkcache` takes back the part of that which was spent finding the gaps.

## Where the time went

[`mb-skipink.html`](../bench/compare/pages/mb-skipink.html) is that page. A colour change moves nothing, but Servo builds the whole display list again, and with `skipink` each underline asked for the outline of every glyph above it on every paint.

A profile of 300 colour frames, 4,000 links, on the `skipink` build with the preference off and on:

| Thread | Extra time per frame with the preference on |
|---|---:|
| Layout (display list building) | 11.4 ms |
| Main thread | 4.5 ms |
| WebRender render backend | 3.6 ms |
| WebRender scene builder | 1.2 ms |

About 8.5 ms of the layout thread's share was in `GlyphOutline::extent_in_band`, `Font::glyph_outline`, `transform_rect_bbox` and the loop around them in `TextFragment::parts_between_ink`. The threads do not add up to the frame time, because they overlap.

The rest is the lines themselves. A link on this page has about 4.5 parts of an underline where it had one line, and each part is a line item with its own clip rectangle that is built, sent and rendered. This machine renders in software, which makes that share larger than it would be with a GPU.

## What changed

The layout thread keeps a `SkipInkCache` for its document. It holds the lines that the last paint asked about, in the order it asked, each with its glyphs and the parts that were found. A paint asks about the same lines in the same order as the one before unless text or layout changed, so each line is looked up where the last one was found, and at most eight entries further on. That is two flat buffers and no hashing.

An answer is only used again when all of this is the same, compared as bits:

- the font, which carries its size, variations and synthetic styles
- the id and position of each glyph
- the rectangle and the thickness of the line
- the orientation of the text and of the line
- the device pixel ratio

That is everything `parts_between_ink` reads, so there is nothing to invalidate from outside: a change to the text, the font, the size, the offset or thickness of the line, the writing mode, zoom or the position of the fragment changes one of these, and the gaps are computed as before. A transform on an ancestor changes none of them, and it does not change the gaps either, which are found in the coordinates of the fragment. The cache holds a reference to each font until the paint after next, so a font that is gone cannot be mistaken for a new one at the same address.

A line that is not found costs one comparison of its key with up to eight others. After a paint, the buffers of a larger earlier paint are given back down to twice what the paint used.

## What is left

- The first paint and every paint after text moved compute the gaps as `skipink` did.
- The extra line items are still built and rendered. Joining the parts of a line into one item would need a different picture from WebRender, either a mask or a new kind of line, and the pictures would no longer be the same pixel for pixel.
- When the page changes width on each frame, the time is in line breaking, where `InlineBoxes::get_path` takes more than half of the layout thread at 8,000 links. That is the same with the preference off.

## Checks

[`skip-ink-changes.py`](../bench/skip-ink-changes.py) loads [`skip-ink-changes.html`](../bench/skip-ink-changes.html) in the `skipink` build and in the build with this entry. The page has sixteen kinds of decorated text: underlines and overlines, double, wavy and dotted lines, nested decorations, vertical text, columns, justified text, shadows, transforms, Chinese and Japanese text, a custom highlight, links, an ellipsis and soft hyphens. A seed picks forty changes from script: fonts, sizes, text, `text-underline-offset`, `text-decoration-thickness`, writing modes, `zoom`, transforms, colours and scrolling, with huge, tiny, negative and empty values. The page paints three times after each change, so that an answer from the cache is painted too. Each seed is also loaded with all changes made before the first paint.

Pages that are the same in both builds after every change, pages that differ from their fresh load in both builds in the same way, and pages that differ between the builds:

| Device pixel ratio | Pages | Same | Stale in both | Different |
|---|---:|---:|---:|---:|
| 1 | 301 | 276 | 25 | 0 |
| 1.5 | 101 | 92 | 9 | 0 |
| 2 | 101 | 92 | 9 | 0 |

The 25 stale pages are the same 25 with the preference off, so they are not about skip-ink. They have not been reduced.

A build that leaves the line rectangle and the glyph positions out of the key differs on 36 of 41 pages, so the comparison sees a stale answer. That build was made on the series before round five, where the patch differs by one import line.

`servo_fuzz.py --relayout` now also sets `text-decoration-line`, `-style`, `-thickness`, `text-decoration-skip-ink` and `text-underline-offset`. 150 seeds each of its `layout` and `mixed` pages pass in both builds.

The saved comparison ran the 18,934 WPT pages that `skipink` was measured on, which include `css/css-text-decor`. Both builds pass 16,522, and no assertion changed.

## Timings

Release builds with Servo's own settings, headless at 1024×768, on a 4-core Linux x86-64 container that renders in software. Both builds are the series through `hyphensproperty` with `skipink` after it. "Off" is that build with `layout_css_text_decoration_skip_ink_enabled=false`, "on" is the same build with the default that `skipink` gives it, and "cached" adds this entry. Each round runs the three one after the other. Ratios are the median of the per-round ratios with a 95% bootstrap interval. [`paired.py`](../bench/compare/paired.py) prints these from the [saved rounds](../bench/compare/skipinkcache) of [`jobs-skipink.json`](../bench/compare/jobs-skipink.json) and [`jobs-skipink-width.json`](../bench/compare/jobs-skipink-width.json).

One frame that changes the colour of every link, in ms, over 10 rounds:

| Page | Off | On | Cached | On / off | Cached / off | Cached / on |
|---|---:|---:|---:|---:|---:|---:|
| 4,000 links | 32.3 | 43.9 | 33.3 | 1.37 (1.27–1.40) | 1.02 (1.00–1.07) | 0.77 (0.74–0.79) |
| 4,000 links, no descenders | 34.5 | 39.9 | 33.6 | 1.16 (1.15–1.19) | 0.99 (0.96–1.00) | 0.84 (0.83–0.85) |
| 8,000 links | 60.6 | 83.7 | 65.1 | 1.40 (1.35–1.44) | 1.10 (1.04–1.15) | 0.77 (0.74–0.83) |
| 8,000 links, no descenders | 57.1 | 67.1 | 57.1 | 1.18 (1.14–1.24) | 1.01 (0.97–1.03) | 0.83 (0.80–0.88) |

Frames cannot be shorter than about 30 ms on this machine, and the 4,000-link page with the preference off is close to that floor, so the 8,000-link rows show the cost better. Of the 23 ms that the preference added to a frame of mixed letters, 4.5 ms are left. Without descenders nothing measurable is left.

One frame that changes the width of the page, so that every line is broken again and nothing is found in the cache, cached against on, median of 200 frames over 8 rounds at 4,000 links: 1.04 (0.97–1.08) with mixed letters and 1.00 (0.82–1.03) without descenders. The 30 such frames at the end of each run above are noisier: 1.08 (1.02–1.31) and 1.14 (1.03–1.26) at 4,000 links, 0.98 (0.84–1.06) and 0.91 (0.63–1.09) at 8,000.

Peak memory of the process is up to 30 MB above "on" (460 against 430 MB at 4,000 links). The buffers hold about 3 MB there. On the builds before round five, a copy of the page that waits 9 ms in each frame, which is what the cache saved there, peaked where "on" did, so the difference is display lists in flight between threads when frames follow each other faster.
