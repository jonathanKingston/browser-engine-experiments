# Vertical writing, bidirectional text and form controls

Blitz passed **28,440 of 68,026 URLs (41.81%)**, up 485 from [vector](../vector/README.md). It gained 474 and lost eight on the 45,540 URLs that Chrome and Safari both pass, reaching **25,169 (55.27%)**. On the 61,387 URLs passed by at least one of Chrome, Safari or Firefox, Blitz gained 494 and lost ten, reaching **27,946 (45.52%)**. [Full history](../progress.md) · [All areas](../areas.csv)

| Area | URLs | Previous | Blitz | Ladybird |
|---|---:|---:|---:|---:|
| CSS Writing Modes | 1,274 | 642 (50.39%) | 1,042 (81.79%) | 1,041 (81.71%) |
| Writing Modes passed by Chrome and Safari | 1,146 | 574 (50.09%) | 967 (84.38%) | 958 (83.60%) |
| Writing Modes passed by Chrome, Safari and Firefox | 1,136 | 571 (50.26%) | 964 (84.86%) | 955 (84.07%) |
| Writing Modes passed by any of those three | 1,259 | 640 (50.83%) | 1,039 (82.53%) | 1,041 (82.68%) |
| Writing Modes form controls | 89 | 9 (10.11%) | 55 (61.80%) | 78 (87.64%) |
| CSS total | 36,487 | 22,724 (62.28%) | 23,162 (63.48%) | 27,884 (76.42%) |

The Writing Modes totals are close. Ladybird still passes 136 URLs in that directory that Blitz misses. The browser filters change the comparison and overlap each other. The full denominator includes the tests outside the priority queue.

## Patch scope

Each [step](stages.csv) has a fixed test selection and before and after digests. The [individual results](changes.csv) include intermediate losses. The final run uses all 26 steps in order.

* Steps 1–2, 5 and 11 synthesize a central baseline when a vertical box lacks one and rotate the text, glyph mask and decorations into physical coordinates. Text shadows keep their physical offsets. Steps 15, 17 and 18 share the conversion between inline fragments, pointer hit testing and text editing. Retire these conversions when the text layout supplies vertical glyph and line geometry. Upright CJK and mixed glyph orientation are incomplete.
* Steps 3–4, 19 and 22 apply [CSS embedding and isolation](https://drafts.csswg.org/css-writing-modes-3/#unicode-bidi) to inline runs, blocks and inside list markers. The text offset map distinguishes inserted controls from authored text for selection and rendered text. Keep that distinction when the shaping library can accept direction scopes directly.
* Steps 6–10, 12–14, 16 and 20 cover HTML [meter values](https://html.spec.whatwg.org/multipage/form-elements.html#the-meter-element), progress, sliders, color swatches and buttons. They use the existing intrinsic layout and paint paths, reflect input constraints and clear stale editors when the input type changes. Remove the separate painters as the native widgets implement the corresponding writing modes and appearance rules. Slider dragging, a system color picker and animated indeterminate progress remain outside this change.
* Steps 21 and 23 apply baseline synthesis and centering to flex and grid items. Steps 24–26 handle [compressible controls](https://drafts.csswg.org/css-sizing-3/#compressible), including text inputs. Step 25 shares Taffy’s percentage cap between block and flex layout. Remove it when the pinned version applies the same intrinsic sizing rule to flex items.

## What changed

The 496 new URL passes comprise 12 script results and 484 [visual comparisons](images.csv). Of the image pairs, 444 matched pixel for pixel and 40 passed explicit mismatch tests. Seven meter comparisons previously rendered two blank images. No comparison threshold changed.

All 11 [URL losses](../losses.csv) previously matched pixel for pixel. Each still counts as a failure.

* [The orthogonal float](https://wpt.live/css/css-writing-modes/float-lft-orthog-htb-in-vlr-002.xht) now has a text placement difference. [The vertical table cell](https://wpt.live/css/css-writing-modes/table-cell-002.html) has a narrower green area and overflows to the left.
* The two vertical variants of [text-spacing-trim-span-001](https://wpt.live/css/css-text/text-spacing-trim/text-spacing-trim-span-001.html) show the limits of rotating the CJK run as a whole.
* Ruby bidi 001 and 004 and intrinsic inline size 001–003 now apply directional isolation to flattened content. Blitz still lacks full ruby layout.
* [Vertical flexbox placement](https://wpt.live/css/css-flexbox/flexbox-basic-block-vert-001v.xhtml) differs by a strip of 90 pixels. The middle variant of [vertical alignment-baseline](https://wpt.live/css/css-inline/alignment-baseline/alignment-baseline-vertical-rl-003.html?class=middle) places the inline box differently.

There were 393 newly passing named assertions and three losses in URLs that already failed. Two concern shrinking meter and progress in [legacy WebKit boxes](https://wpt.live/compat/webkit-box-item-shrink-001.html) and one concerns [preserved space around ruby](https://wpt.live/css/css-ruby/line-break-around-ruby-preserved-space.html). The totals stayed at 3,249 timeouts, 2,211 skips and zero crashes.

## Checks

A clean replay matched the tested engine trees. All 39 experiment tests passed. The locked Blitz workspace passed 1,047 tests with three ignored, including the network tests when run with local loopback access. Formatting, Clippy and rustdoc passed. The Taffy library passed 184 tests before and after step 25, with formatting and Clippy clean.

The [300 timing URLs](../canvaspaths/timing.txt.gz) include ruby-intrinsic-isize-001, one of the losses above. Each run matched its own full-suite results for every URL and named assertion. The runner checked the output location and freshness for each binary. Across 20 alternating pairs, median elapsed time went from 6.875 s to 6.730 s and median CPU time went from 22.753 s to 22.177 s across threads. The median within-pair changes were −0.125 s elapsed and −0.597 s CPU.

For 80 scripted documents per process, 20 alternating pairs measured medians of 65.65 and 59.97 ms per document with a paired median change of −1.05 ms. The control ranged from 36.04 to 102.69 ms. Concurrent builds made these measurements noisy. There was no consistent slowdown on this sample. The cost of pages dominated by vertical text or widgets needs a separate workload.

## Reproduce

Use the [coverage caches](../../coverage/README.md) and an empty output directory.

```sh
python3 scripts/replay_parity.py --out .runs/vertical --through vertical --focused --full
python3 scripts/parity.py --check
python3 -m unittest discover -s tests
```
