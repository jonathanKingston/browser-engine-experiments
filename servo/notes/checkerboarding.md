# Checkerboarding: blank areas during a scroll

Checkerboarding is a part of the page that is still blank when a scroll shows it. We looked for it in stage 3,177 after a report of blank areas while scrolling a long article with a trackpad.

## Why no test saw it

A screenshot waits until the page is up to date: images loaded, script idle and the last display list painted. WPT's reftests and WebDriver both take their pictures that way, so neither can show a blank frame. [`contentvisibilitymargin`](../pending/contentvisibilitymargin/note.md) adds `components/servo/tests/checkerboarding.rs`, which sends wheel events and reads the pixels of every frame that Servo paints. The pages have a magenta background that their contents cover, so magenta is blank.

It reports what [Firefox records](https://github.com/mozilla-firefox/firefox/blob/main/gfx/layers/apz/src/CheckerboardEvent.cpp) for a checkerboard event: how long, the peak, and the severity, which is the blank area summed over time. Firefox counts CSS pixels and takes a square root. Here severity is in milliseconds of a wholly blank viewport. Firefox counts what its compositor knows is not painted. Pixels also show contents that the page itself has not filled in.

Three tests pass or fail. In each, script blocks the page for 400 ms after a scroll:

- Ordinary contents are never blank, even 5,000 px further.
- `content-visibility: auto` has no blank part after a scroll by one viewport. This fails without the entry: 40% of the viewport stays blank for 408 ms.
- With no margin, most of the viewport is blank. This checks that the file can see checkerboarding.

Nine more are small pages in the style of [Firefox's own tests](https://github.com/mozilla-firefox/firefox/tree/main/gfx/layers/apz/test/mochitest), listed [below](#small-pages).

`cargo test` would run them in one process. Run each on its own, or use nextest, as `./mach test-unit -p servo` does.

## Small pages

Firefox has about ten tests for this. Each is one small page: a plain tall box, a nested scroller, a wide one that scrolls sideways, a scroller inside a filter, a page zoomed by a pinch, and scrolling with a held scrollbar button. They scroll in steps and ask the compositor after each whether its painted area covers the view. Most guard the rules for how much of a page Firefox paints ahead. Servo has no such area, because WebRender gets the whole page.

We made pages of the same kinds, and added the things articles have: numbered text, sticky and fixed headers, scrollers in a scrolling page, an iframe, rounded clips, tall layers with opacity, filters and 3D transforms, and pages that grow or change color while they scroll. That is 17 pages at 4,800 px/s, idle and with 50 ms of script in every frame. No frame of any of them had a blank pixel, before or after these entries. Nine of the pages are now tests, which also check that the picture moved.

So these kinds of contents do not explain the report. The cases in the next table do go blank.

## What goes blank

120 wheel events at 120 Hz in a 500×500 viewport, two runs each, at 4,800 px/s. “Busy” has 50 ms of script in every frame.

| Contents | Idle page: blank time, peak | Busy page: blank time, peak |
|---|---:|---:|
| Ordinary boxes | 0 | 0 |
| Iframes | 0 | 0 |
| `content-visibility: auto`, margin 50% | 0 | 971 ms, 48–52% |
| `content-visibility: auto`, margin 150% | 0 | 0 |
| Filled in by an `IntersectionObserver` with a 200px margin | 0–62 ms, 0–4% | 1,004 ms, 100% |
| `loading="lazy"` images that take 100 ms to arrive | 832–884 ms, 28–36% | 1,259 ms, 100% |

Layout gives WebRender the whole page, and WebRender draws what is visible before it shows a frame. So a scroll never outruns ordinary contents. What can be blank is what waits for script's next rendering update.

`content-visibility: auto` is the case that is Servo's to improve. Layout skips the contents of these boxes until an update finds them close to the viewport, and since [`skippedauto`](content-visibility-layout.md#content-visibility-auto-skippedauto) they are not painted either. The scroll itself does not wait for that update.

The observer row is the page's own choice of margin. Lazy images start to load 600px before the viewport, the margin Firefox also has. At this speed that is 125 ms, for images that take 100 ms before decoding.

## The margin

The specification suggests a margin of 50% of the viewport. [Firefox uses that](https://github.com/mozilla-firefox/firefox/blob/main/modules/libpref/init/StaticPrefList.yaml) and [Chromium uses 150%](https://github.com/chromium/chromium/blob/main/third_party/blink/renderer/core/display_lock/display_lock_document_state.cc). `contentvisibilitymargin` changes ours to 150%, in the preference `layout_content_visibility_auto_margin`. Set it to 50 for the old behavior.

Blank time and severity for `content-visibility: auto`, the higher of two runs:

| Script in each frame | Speed | 50% | 150% |
|---|---:|---:|---:|
| none | up to 9,600 px/s | 0 | 0 |
| 16 ms | 9,600 px/s | 551 ms, 70 | 0 |
| 50 ms | 2,400 px/s | 0 | 0 |
| 50 ms | 4,800 px/s | 971 ms, 362 | 0 |
| 50 ms | 9,600 px/s | 1,022 ms, 987 | 920 ms, 329 |
| 100 ms | 2,400 px/s | 912 ms, 344 | 0 |
| 100 ms | 4,800 px/s | 1,110 ms, 970 | 916 ms, 301 |
| 100 ms | 9,600 px/s | 1,116 ms, 1,116 | 1,104 ms, 961 |

At 16 ms, one of the two runs at 50% had no blank frame. A wider margin moves the limit and does not remove it: a page that is busy for long enough still goes blank.

It lays out and paints four viewport heights of these boxes instead of two. We did not measure what that costs on pages with heavy contents.

The margin breaks no WPT page. Of 420 pages that use `content-visibility` or `contain-intrinsic-size`, 401 pass at either margin, with every subtest the same, in two runs each.

These are quick builds (`opt-level` 1) on an Apple silicon Mac with a software rendering context, so compare the columns and not the times with a release build.

## What a scroll draws again

The small pages showed something else. WebRender keeps drawn tiles so that a scroll only has to move them, but in Servo every scrolled frame drew the whole view again. A nested scroller kept its tiles. The page did not, because Servo scrolls it with the root scroll node of its pipeline. WebRender stopped its search for a scroll root there without choosing it, and cached the page relative to the screen. [`pagetilecache`](../pending/pagetilecache/note.md) chooses that node for contents that have no other scroll root.

Area drawn in a typical scrolled frame, as a share of the viewport, on an idle page:

| Page | Before | After |
|---|---:|---:|
| Plain box, text, text that changes color, page that grows | 1.02–1.08 | 0 |
| Sticky or fixed header over text | 1.08 | 0 |
| Tall filter, opacity or 3D layer, many small layers, rounded clips | 1.02–1.08 | 0 |
| Nested scrollers | 0 | 0 |
| 40 sticky headers, 60 small scrollers | 1.08 | 1.08 |
| Scroller in a filter, iframe | 1.00–1.05 | 1.00–1.05 |

These are medians. When a new tile comes into view it is still drawn. The last two rows are not fixed.

On 7,887 WPT reftests of drawing, clipping and scrolling, no page stops passing. Three start to pass, in three runs of three: `contain-paint-clip-002.html`, `overflow-clip-rounded-table.html` and `drop-shadow-currentcolor-dynamic-003.html`. A fourth difference, `old-content-captures-clip-path.html`, did not repeat.

A frame that takes too long to draw arrives late, which looks like a stutter. We have not shown that it leaves blank areas, or measured the time saved on a GPU.

## Not checked

- The page of the report. Its site answers automated browsers with a CAPTCHA, so we do not know which of these it uses.
- A window on screen, a real trackpad and a GPU. The tests paint offscreen and cannot see a frame that arrives late or a driver problem.

## Measure again

In a checkout with the entry, `CHECKERBOARD="auto 50 40 50"` is the contents, milliseconds of script in a frame, pixels in an event and the margin:

```sh
CHECKERBOARD="auto 50 40 50" cargo test --release -p servo --test checkerboarding -- --ignored --nocapture measure
```

The first word can be `plain` or the address of a page from [`pages.py`](../bench/checkerboarding/pages.py), which has the images, iframes and observer.
