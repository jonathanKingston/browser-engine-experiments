# Inline SVG sizing, transforms and paint

Blitz passed **27,955 of 68,026 URLs (41.09%)**, a net gain of 368 from [geometry](../geometry/README.md). It gained 348 and lost four of the 45,540 URLs Chrome and Safari both pass, reaching **24,703 (54.24%)**. On URLs passed by at least one of Chrome, Safari or Firefox, it gained 371 and lost five, reaching **27,462 of 61,387 (44.74%)**. [Full history](../progress.md) · [Results by area](../areas.csv)

| Area | URLs | Previous | Blitz | Ladybird |
|---|---:|---:|---:|---:|
| CSS transforms | 938 | 650 (69.30%) | 787 (83.90%) | 901 (96.06%) |
| CSS images | 551 | 364 (66.06%) | 365 (66.24%) | 326 (59.17%) |
| CSS total | 36,487 | 22,459 (61.55%) | 22,724 (62.28%) | 27,884 (76.42%) |
| SVG painting | 223 | 112 (50.22%) | 157 (70.40%) | 167 (74.89%) |
| SVG total | 1,626 | 488 (30.01%) | 589 (36.22%) | 1,010 (62.12%) |

## What the patches cover

The [replay order](stages.csv) gives the test selection and result digests for each of the 24 steps. Use the [individual changes](changes.csv) when removing patches superseded by the pinned dependencies. Some steps depend on the subsequent ones. For example, keeping user units at the correct scale exposes missing percentage and intrinsic sizing in step 4.

* Steps 1–3 and 19 use the [SVG user origin](https://svgwg.org/svg2-draft/styling.html#UAStyleSheet) and resolve CSS matrices against the viewport, fill box or stroke box. The latter work adapts Nico Burns’s [Blitz #1924](https://github.com/DioxusLabs/blitz/pull/1924). Retire the geometry conversion when the renderer accepts these reference boxes directly.
* Steps 4–7, 11–12 and 22 distinguish user units from the laid-out viewport. They adapt the sizing work from Nico Burns’s [#1536](https://github.com/DioxusLabs/blitz/pull/1536), including natural size, missing or empty viewBox, percentage lengths and nested clipping. Reuse the original parsed tree when the target size matches. Source retained for viewport changes is capped at 1 MiB. Only inline SVG can resolve images from the document cache. Keep those limits and the external image tests if upstream replaces the cache.
* Steps 9–10 preserve case for foreign attributes in DOM methods and selectors. Step 24 scopes the hidden presentation hint to HTML, recovering [hidden-2.svg](https://wpt.live/html/editing/the-hidden-attribute/hidden-2.svg) after the first full run. Keep the namespace cases when upstream changes the attribute paths.
* Steps 8, 13–18 and 20–23 carry inherited color, fill, stroke, opacity, display, stops and filter colors through the snapshot. They preserve paint inherited through use instances. These steps adapt Augusto Amaral’s [#1942](https://github.com/DioxusLabs/blitz/pull/1942) and [#1267](https://github.com/DioxusLabs/blitz/pull/1267), and Nico Burns’s [#1586](https://github.com/DioxusLabs/blitz/pull/1586), [#1320](https://github.com/DioxusLabs/blitz/pull/1320) and [#1540](https://github.com/DioxusLabs/blitz/pull/1540). The pinned Stylo already implements the properties. Only its preference is needed here. Remove the serialization changes as upstream passes the computed styles directly into the SVG renderer.

## Individual changes

The 373 newly passing URLs include 48 script tests and 325 [visual comparisons](images.csv). Of those image pairs, 322 are pixel exact. Two meet their declared WPT fuzzy limits (image orientation and CSS skew). The [local textPath reference](https://wpt.live/svg/linking/reftests/url-reference-local-textpath.svg) differs by up to 41 on 100 pixels and passes the existing runner’s default image comparison. No tolerance changed.

There were 825 newly passing named assertions, including 61 newly reported ones, and no previously passing assertion was lost. All five [URL losses](../losses.csv) are visual. Both sides of each pair were pixel identical before the change. The first three previously omitted the distinguishing paint. The last two previously filled the viewport instead of preserving user units.

* [Neutral clip-path keyframe](https://wpt.live/css/css-masking/clip-path/animations/clip-path-animation-neutral-keyframe-svg-smil.html) now paints a red circle and a blue reference. SMIL and animated clipping are incomplete.
* [Font-relative units under zoom](https://wpt.live/css/css-viewport/zoom/svg-font-relative-units.html) now paints the strokes, with different lengths. Chrome and Firefox pass this one. Both Chrome and Safari pass the other four.
* [Non-scaling stroke](https://wpt.live/svg/painting/reftests/non-scaling-stroke-outer-svg-transform.html) now exposes a stroke-width difference under nested transforms.
* [currentScale](https://wpt.live/svg/struct/reftests/currentScale.svg) leaves the test rectangle at 200 × 200 while the reference now correctly draws a 100 × 100 rectangle.
* [Vertical length adjustment](https://wpt.live/svg/text/reftests/lengthAdjust-large-font-vertical.svg) leaves red visible behind the vertical Ahem text.

The full run has 3,249 timeouts, 2,211 skips and zero crashes. Three previous failures now time out in SVG animation tests for beginElement, the missing animateTransform type and a trailing semicolon in keyPoints. The access-key animation test now reaches unsupported testdriver input and skips.

## Checks

An independent clean replay reached the recorded trees. All 39 experiment tests passed. The locked Blitz workspace passed 1,041 tests with three ignored. Formatting, Clippy and rustdoc passed.

The [300 unrelated timing URLs](../canvaspaths/timing.txt.gz) retained their full results in every run. During concurrent builds the median elapsed times across 20 alternating pairs were 4.83 s and 5.28 s. The median within-pair difference was −0.185 s. A second set of 20 pairs measured median elapsed times of 5.275 s and 5.075 s and median process CPU times of 22.225 s and 22.021 s across the worker threads. The median paired changes were −0.120 s elapsed and −0.174 s of CPU.

On 80 scripted documents per process, 20 alternating pairs measured 50.21 ms and 60.32 ms per document, with a median paired change of −0.49 ms. The control ranged from 35.74 ms to 111.24 ms per document. There is substantial scheduling noise. The paired measurements show no consistent slowdown on these controls. They do not establish the cost for SVG-heavy pages.

## Reproduce

Use the [coverage caches](../../coverage/README.md) and a fresh output directory.

```sh
python3 scripts/replay_parity.py --out .runs/vector --through vector --focused --full
python3 scripts/parity.py --check
python3 -m unittest discover -s tests
```
