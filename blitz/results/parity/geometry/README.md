# Sticky positioning, CSSOM geometry and transforms

Blitz passed **27,587 of 68,026 URLs (40.55%)**, a net gain of 175 from [matching](../matching/README.md). It gained 171 and lost none of the 45,540 URLs Chrome and Safari both pass, reaching **24,359 (53.49%)**. On the broader set passed by Chrome, Safari or Firefox it gained 177 and lost one, reaching **27,096 of 61,387 (44.14%)**. [Full history](../progress.md) · [Results by area](../areas.csv)

| Area | URLs | Previous | Blitz | Ladybird |
|---|---:|---:|---:|---:|
| Sticky positioning | 117 | 36 (30.77%) | 100 (85.47%) | 109 (93.16%) |
| CSS transforms | 938 | 563 (60.02%) | 650 (69.30%) | 901 (96.06%) |
| CSSOM View | 256 | 87 (33.98%) | 91 (35.55%) | 179 (69.92%) |
| Tables | 732 | 688 (93.99%) | 689 (94.13%) | 663 (90.57%) |
| CSS total | 36,487 | 22,285 (61.08%) | 22,459 (61.55%) | 27,884 (76.42%) |

## What the patches cover

The [replay order](stages.csv) records each of the 26 steps with the control group and both result digests. Recheck the [individual changes](changes.csv) when reducing the series against newer versions of Blitz.

* Steps 1–6 keep computed sizes on boxless elements and use a single walk to transform client rectangles. A box's own scroll moves its contents. Its border stays in place. Steps 1 and 5 adapt [Blitz #1804](https://github.com/DioxusLabs/blitz/pull/1804) and [#1798](https://github.com/DioxusLabs/blitz/pull/1798) by zhangzhaohong-dev. Retire them once upstream handles these cases, including inline fragments and scroll offsets.
* Steps 7–17 constrain sticky boxes after layout and group them by scrollport. A scroll updates only the affected group. This keeps the original positions available for reverse scrolling without invalidating Taffy's layout cache. The later patches handle inset resolution, writing modes, fixed ancestors, anchors and the separate paint order of table rows and cells. Keep the scroll, hit test and restyle tests when replacing the positioning code.
* Steps 18–24 keep depth while composing individual transforms, numeric matrices, perspective and preserve-3d descendants. A plane with constant homogeneous w can use the existing affine painter. The same geometry feeds client rectangles and hit testing. Edge-on surfaces still have descendants. Use Stylo's grouping and stacking rules and guard singular projections. Replace this path as native [3D rendering](https://drafts.csswg.org/css-transforms-2/#3d-transform-rendering) becomes available. Perspective that varies across a plane and general depth sorting remain incomplete.
* Steps 25–26 fix two losses found by the first combined run. Anchor positions need the same projection during layout, and a named view transition flattens its descendants. Both the anchor transform and view transition grouping tests recovered in the 1,815-test group and the full run.

## Individual changes

The 177 newly passing URLs include 36 script tests and 141 [visual comparisons](images.csv). Of the final image pairs, 132 are pixel exact, six fall within their WPT fuzzy limits and three require a mismatch. The three mismatch-only cases are preserve3d-overflow-percent, transform3d-rotatex-perspective-001 and transform3d-rotatex-ref. Nine more cases have both a positive and a negative reference. The saved pair for those cases can change from the failing negative comparison to the passing positive one.

There were 240 newly passing named assertions and four [lost assertions](../losses.csv).

* [Sticky scrollIntoView](https://wpt.live/css/css-position/sticky/position-sticky-scrollIntoView.html) expects an unshifted position. Blitz now uses the [shifted position](https://www.w3.org/TR/css-position-3/#stickypos-scroll). None of the four comparison browsers passes this URL.
* [Backface hit testing](https://wpt.live/css/css-transforms/preserve3d-backface-hit-test-2.html) loses a child hit under a hidden backface. Firefox passes this URL. The interaction of flattening and hit testing needs further work.
* Two point mappings, boxes 3 and 12 of [3d-point-mapping-2-transforminterop](https://wpt.live/css/css-transforms/3d-point-mapping-2-transforminterop.html), now fail under mixed perspective. The URL already failed.

The full run has 3,246 timeouts, 2,210 skips and zero crashes. The [transformed iframe resize test](https://wpt.live/css/css-ui/resize-iframe-3d-transform.tentative.html) previously failed its first width check. It now reaches unsupported testdriver pointer input and is skipped.

## Checks

An independent clean replay reached the recorded trees. All 39 experiment tests passed. The locked Blitz workspace passed 1,032 tests with three ignored. Formatting, Clippy and rustdoc passed.

All [300 unrelated timing URLs](../canvaspaths/timing.txt.gz) retained their results in every run. Across 20 alternating pairs the median times were 3.365 s and 3.325 s, with a median paired change of −0.045 s. Running 80 scripted documents in each of 20 pairs measured 27.44 ms and 27.12 ms per document, with a median paired change of +0.15 ms. Both differences are small compared with run-to-run variation.

## Reproduce

Use the [coverage caches](../../coverage/README.md) and a fresh output directory.

```sh
python3 scripts/replay_parity.py --out .runs/geometry --through geometry --focused --full
python3 scripts/parity.py --check
python3 -m unittest discover -s tests
```
