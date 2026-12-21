# Image loading, orientation and intrinsic sizing

Blitz passed **26,513 of 68,026** reported URLs. The [full comparison](../progress.md) gained 158 URLs and lost 17. Chrome and Safari both pass 122 gains and none of the losses. The broader target gained 153 and lost nine. Named checks gained 1,027 passes, including six newly reported checks, and lost none.

## Image scores

Each area includes all the reported URL variants in that WPT directory. The stable-browser rows are overlapping subsets.

| Area | URLs | Before | After | Ladybird |
|---|---:|---:|---:|---:|
| HTML `the-img-element` | 157 | 24 (15.29%) | 55 (35.03%) | 127 (80.89%) |
| Chrome and Safari | 111 | 21 (18.92%) | 44 (39.64%) | 98 (88.29%) |
| All three stable browsers | 100 | 21 (21.00%) | 44 (44.00%) | 90 (90.00%) |
| Any stable browser | 149 | 24 (16.11%) | 54 (36.24%) | 126 (84.56%) |
| CSS `css-images` | 551 | 334 (60.62%) | 357 (64.79%) | 326 (59.17%) |
| Chrome and Safari | 362 | 214 (59.12%) | 242 (66.85%) | 286 (79.01%) |
| All three stable browsers | 354 | 212 (59.89%) | 239 (67.51%) | 280 (79.10%) |
| Any stable browser | 523 | 332 (63.48%) | 355 (67.88%) | 324 (61.95%) |

Blitz leads Ladybird by 31 in CSS Images overall, but still trails by 44 on the Chrome and Safari overlap there. Ladybird passes 72 CSS Images tests that Blitz misses, including 66 on that overlap.

## Why keep these patches

The [manifest](stages.csv) orders the [Blitz changes](../../../patches/loading/) and the [Stylo property](../../../../stylo/patches/0005-image-orientation.patch). [Individual changes](changes.csv) include temporary losses. Drop each change when the upstream version handles its corresponding cases on the same controls.

* Patch 1 adapts [Nico Burns’s TestRendered change](https://github.com/DioxusLabs/blitz/pull/1550) to the pinned clock and event APIs. Delivering this event after the initial frames lets waiting reftests run their mutations.
* Patches 2–7 implement detached image construction, source selection, load and error events and density-corrected natural sizes. Reuse the existing image loader and its request tracking. A failed fixture lookup must reach its handler to let the request finish.
* Patches 8–12 add an opt-in clock for synchronous scripts using Date with virtual timers, image completion and decode promises. Track source changes for active decodes and coalesce selections for detached pictures. Keep these until the engine handles script-created images and source replacements throughout their lifecycle.
* Patches 13–15 and the Stylo property apply EXIF orientation and support [image-orientation](https://drafts.csswg.org/css-images-3/#the-image-orientation) in layout and canvas drawing. The raster decoder retains allocation checks. When an original orientation is required, readable raster images can retain a second bitmap. Layout can swap dimensions without constructing that copy. Existing origin checks still apply.
* Patches 16–18 process pending events before screenshots and wait for eager images before window load. The local WPT provider models a single whole-body delay in a trickle pipe on the virtual clock. Parser loads before that clock starts remain eager. Streaming and general server-side pipes remain unsupported.
* Patches 19–20 use [paired dimensions](https://html.spec.whatwg.org/multipage/rendering.html#attributes-for-embedded-content-and-images) as an automatic fallback ratio and constrain definite sizes independently.
* Patches 21–25 distinguish an SVG image’s declared dimensions from its content bounds. Preserve zero natural dimensions for layout and backgrounds. When an image lacks a viewBox and a natural ratio, [SVG viewport units](https://www.w3.org/TR/SVG2/coords.html#InitialCoordinateSystem) follow CSS pixels. For percentages, retain at most 1 MiB of source per image and cache the latest viewport per use. The resize path reuses the restricted SVG resource resolver. Larger sources keep the original tree, so percentage geometry can remain inaccurate.

## Changes to check

The first full run through patch 20 exposed six Grid regressions when script-assigned images began to render. The original images and references had matched without drawing the SVGs. After the SVG fixes, the next full run gained 24 URLs and 193 named checks from that intermediate build without losing a pass.

Of the final gains, 63 are harness tests and 95 are [visual matches](images.csv). Of those, 84 are pixel-identical, nine meet the test’s declared tolerance and two object-position PNG cases differ by one channel level on six and 20 pixels under the runner’s existing comparison. The two fully white matches explicitly reference `about:blank`. The test inventory, expected results and thresholds are unchanged.

One assertion that passed temporarily in patch 2 still fails. In `img-aspect-ratio.html`, an immediate style read after assigning the source sees a loaded image height of 79.6993px where the test expects zero. The check also failed on the previous merged build.

All 17 lost matches were previously pixel-identical. Eight Chrome-only object-view-box tests now show different images on both sides. Four of these previously matched white pages. Eight offscreen canvas layer and filter cases plus one JPEG XL case changed only on the reference side. The layer cases have no stable-browser pass. The JPEG XL test exercises multiple drawing and decoding paths including WebGL. Keep those gaps visible instead of restoring the previous early screenshots.

The run had 3,113 timeouts, 2,119 skips and no crashes. Eleven timeouts became passes and 24 became failures. Three failures became timeouts, in a remote-image redirect, offscreen bitmap origin cleanliness and a delayed preload. The preload fixture delay reaches the runner’s timeout budget.

## Checks and timing

The locked Rust workspace passed 999 tests with three ignored. Formatting, Clippy and rustdoc checks passed. The [same 300 unrelated URLs](../canvaspaths/timing.txt.gz) kept identical results. Ten alternating pairs after warm-up gave median times of 3.395 seconds before and 3.255 seconds after. Their ranges overlapped at 3.12–3.80 and 3.11–4.61 seconds. A single-threaded document startup check with 40 documents per sample measured 25.34 vs 26.30 ms per document. A repeat with 75 documents per sample and reversed starting order measured 23.98 vs 23.80 ms. These checks can miss a small regression. They do not quantify the extra work of decoding, reorienting or resizing images.

## Reproduce

Use the [coverage caches](../../coverage/README.md) and a fresh output directory. The replay runs the same focused selection before and after each step and the full selection for the batch.

```sh
python3 scripts/replay_parity.py --out .runs/loading --through loading --focused --full
python3 scripts/parity.py --check
python3 -m unittest discover -s tests
```
