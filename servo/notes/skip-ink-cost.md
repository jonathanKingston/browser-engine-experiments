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

On the cases and the first 40 seeds, 39 pages are the same in both builds after every change and 2 differ from their fresh load in both builds, the same way. None differ between the builds. The run over 300 seeds and at device pixel ratios of 1.5 and 2 is being repeated on this version of the entry.

A build that leaves the line rectangle and the glyph positions out of the key differs on 36 of 41 pages, so the comparison sees a stale answer.

The WPT comparison and `servo_fuzz.py --relayout` are still running.

## Timings

Release builds with Servo's own settings, headless at 1024×768, on a 4-core Linux x86-64 container that renders in software. "Off" is the `skipink` build with `layout_css_text_decoration_skip_ink_enabled=false`, "on" is the same build with the default that `skipink` gives it, and "cached" adds this entry. Each round runs the three one after the other. Ratios are the median of the per-round ratios with a 95% bootstrap interval. [`paired.py`](../bench/compare/paired.py) prints these from the [saved rounds](../bench/compare/skipinkcache) with [`jobs-skipink.json`](../bench/compare/jobs-skipink.json).

One frame that changes the colour of every link, in ms, over 10 rounds:

| Page | Off | On | Cached | On / off | Cached / off | Cached / on |
|---|---:|---:|---:|---:|---:|---:|
| 4,000 links | 30.2 | 38.0 | 30.6 | 1.25 (1.20–1.30) | 1.01 (1.00–1.03) | 0.82 (0.78–0.84) |
| 4,000 links, no descenders | 30.2 | 32.7 | 30.2 | 1.08 (1.06–1.10) | 1.00 (1.00–1.00) | 0.93 (0.91–0.94) |
| 8,000 links | 51.7 | 70.7 | 57.1 | 1.40 (1.36–1.46) | 1.12 (1.03–1.15) | 0.78 (0.76–0.81) |
| 8,000 links, no descenders | 50.5 | 60.5 | 52.5 | 1.20 (1.13–1.25) | 1.01 (0.98–1.08) | 0.84 (0.81–0.90) |

Frames cannot be shorter than about 30.2 ms on this machine, and the 4,000-link page with the preference off is at that floor. The 8,000-link rows show the whole cost: of the 19 ms that the preference added to a frame of mixed letters, 5.4 ms are left, and of the 10 ms it added without descenders, 2 ms are left, which is inside the interval.

One frame that changes the width of the page, so that every line is broken again, cached against on: 0.92 (0.74–1.47) and 1.03 (0.66–1.50) at 4,000 links, 0.97 (0.81–1.05) and 0.92 (0.81–1.00) at 8,000. Those frames find nothing in the cache, and they are not slower for looking.

Peak memory of the process is 12 to 35 MB above "on" (455 against 420 MB at 4,000 links). The buffers hold about 3 MB there. A copy of the page that waits 9 ms in each frame, which is what the cache saves, peaks where "on" does, so the difference is display lists in flight between threads when frames follow each other faster.
