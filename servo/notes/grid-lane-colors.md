# Column rule colors in Grid Lanes

On 1 January 2027, an experimental build passed 60 of 81 selected
web-platform tests, up from 54. The two builds differed only in the
[rule color patches](../pending/lanerulecolors/). Both builds already
included the three changes in the [956-page comparison](layout-3213.md#tab-wrapping-with-ruby-and-gaps).
The 81 pages are a subset of that comparison. These results leave the
full score and pending estimate unchanged.

| Check | Total | Three patches | With rule colors | Lost |
| --- | ---: | ---: | ---: | ---: |
| Visual comparisons | 54 | 45 | 49 | 0 |
| Pages passing every assertion | 27 | 9 | 11 | 0 |
| All pages | 81 | 54 | 60 | 0 |
| Assertions | 1,660 | 1,008 | 1,274 | 0 |

The [page list](grid-lane-colors.tsv) records both outcomes and the
number of passing assertions per page. Visual tests have zero assertions.
The sample retained all 44 page gains and all 946 assertion gains from
the three changes. Both builds passed them, so they contribute nothing
to the difference here.

## What changed

Seven visual tests drew black rules where their references expected
other colors. Stylo rejected lists of colors, and the painter chose one
color for the whole container. The patch accepts comma-separated color
lists, expands `rule-color` to both axes and cycles colors in logical
gutter order. A rule split by a spanning item keeps one color.

Four of those seven pages now match. The other three still differ outside
the corrected strips. In all, 10,480 mismatched pixels now match and no
matching pixel became a mismatch. The other two new page passes cover
[row color interpolation](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/animation/row-rule-color-interpolation.html)
and [multiple shorthand values](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/animation/rule-color-interpolation-multiple-values-001.html).

## Reproduce the comparison

Start at [stage 3213](https://github.com/jonathanKingston/skim-engine/blob/77e69eea26a5569106993d54a9c5652f8d25cd51/servo/pins.json).
Apply `rubyemphasismarks`, `preservetabwrap` and `laneoccupancy` in that
order. Add both `lanerulecolors` patches for the second build. Use the
[pinned WPT revision](https://github.com/web-platform-tests/wpt/tree/c154e12b61df783fb65da501f1b414c4a35db3bb)
and the exact URLs in the page list. Alternate which build runs first.
Use separate page and reference captures and wait for the layout to settle.
Both optimized macOS arm64 builds ran headless with multiple processes,
dummy media, libwebrtc, an in-memory clipboard and an 800 × 600 viewport
at device scale 1.

| Identity | Three patches | With rule colors |
| --- | --- | --- |
| Servo tree | `7988543962042c7082fd615eed8e210b9c9ef006` | `e2a6b8d28c4e374396e6ba7b43d631d7df874073` |
| Stylo tree | `e86d17e340df156bc5d9b536e89c95c6c1ea4078` | `668ae765263440a64a159a41bff38aa9cd5ec333` |
| Binary SHA-256 | `c49e660b504183d9a385e7ebf2b3d145b4e395b1dddbfa923ea0c20abf54206e` | `8425ed4b7b5ebd37550bd30427002f0cd8bbd7c7becea2dbbfb8242a4b9335d1` |

The pending entry only needs [laneoccupancy](../pending/laneoccupancy/).
Replaying those two entries gives Servo tree
`4f7e962eeaec0345d3eb72f73595decee174e8de` and the same final Stylo tree.
That smaller combination has no separate browser result.

For additional visual checks, compare [initial layout](../bench/grid-lane-colors/stripes.html)
and [scripted changes](../bench/grid-lane-colors/repaint.html) with
[the same fixed stripes](../bench/grid-lane-colors/stripes-ref.html).
Wait for the scripted page to remove `reftest-wait`. Compare
[a split rule](../bench/grid-lane-colors/split.html) with
[its reference](../bench/grid-lane-colors/split-ref.html).
These three checks and a separate collapsed-track check corrected 6,400 pixels
with no changes outside the expected strips. All eight CSSOM checks passed
after the change, up from zero. The synthetic checks are outside WPT.

## Limits

Five visual pages and 16 assertion pages still failed. The 23 fragmentation
tests that failed in the larger comparison were outside this follow-up.
Row painting, general grid and flex painting, and `repeat()` syntax remain
incomplete. Forced colors were unsupported on the test device. This run
did not measure speed. Keep the patches pending until broader rendering,
performance and process-mode checks pass.

The [Stylo longhand](https://github.com/servo/stylo/blob/5ed9f7b408cce04e74a2962c03e956177357de0f/style/properties/longhands.toml)
still specifies a single color and the [shorthand list](https://github.com/servo/stylo/blob/5ed9f7b408cce04e74a2962c03e956177357de0f/style/properties/shorthands.toml)
lacks `rule-color`. Drop the relevant changes when upstream supports
[rule color lists](https://drafts.csswg.org/css-gaps-1/#column-row-rule-color)
and paints them in gutter order.
