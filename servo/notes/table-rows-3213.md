# Reusing table row boxes on macOS

On 31 December 2026 we tried keeping the layout boxes of unchanged rows
when a table grows. Adding a row took less time. Widening a column cost
more than on stage 3213. All four patches are pending. This experiment
measures individual edits on one machine.

## Three builds

Start from [the pinned stage 3213 sources](https://github.com/jonathanKingston/skim-engine/blob/e103be7bcb03062cae5dd35f0e32838d9200940e/servo/pins.json)
and keep the other repositories fixed. Apply just the linked Servo patches
in this order, checking the resulting Git trees.

| Build | Changes | Servo tree |
| --- | --- | --- |
| Stage | `texsuboffset` | `28a471ba170d6470b2769efa1d81f5dbeb0f7e8e` |
| Prerequisites | Stage plus [overflow between boxes](../pending/overflowbetweenboxes/servo.patch), [paint tracking](../pending/trackrepaint/servo.patch) and [row fragments](../pending/keptrows/servo.patch) | `675dd45ab95124af0d193935dbdc5c109317db0e` |
| Candidate | Prerequisites plus [row boxes](../pending/keptrowboxes/servo.patch) | `a3f72998fda0d666be1db56f5a40e7f21c66dfc3` |

The dependency order here isolates the change. The [earlier Linux
experiment](kept-row-boxes.md) used a larger stack. Keep those runs separate.

## Time and memory

Use optimized builds on macOS 27.0.1 arm64 with dummy media, libwebrtc,
experimental features and separate content processes. Launch each build
headless with fresh temporary storage at 1024 × 768 and device scale 1.
Use a five-cell table with 4,000 rows, 1 px border spacing, 14 px monospace
type on an 18 px line, unwrapped text and 1 px vertical and 4 px horizontal
cell padding.

| Measurement | Stage | Prerequisites | Candidate |
| --- | ---: | ---: | ---: |
| Append one prepared row and read the table height (ms) | 21.050 | 21.615 | 11.695 |
| Widen a column and force layout (ms) | 20.29 | 20.75 | 20.73 |
| Resident memory after 24 appends (MiB) | 344.64 | 344.78 | 321.23 |

Each column shows medians across launches. For the [paired comparisons](../bench/compare/keptrowboxes/mac-3213.json),
calculate each ratio or difference **within a round** before taking its
median. Dividing the displayed column medians can give a different result.

* **Append.** Cycle through all six build orders twice, keeping all 36
  launches. Lay out the table first. Time attaching one prepared row and
  reading `offsetHeight`. Check the output and undo the edit outside the
  interval. The candidate beat the prerequisites in 12 of 12 rounds with
  a median speedup of **1.85×**.
* **Widen.** In a separate 12 rounds, take the median of five changes per
  launch. The candidate took **2.19% longer** than the stage. The cost was
  already visible with the prerequisites. Against those, the candidate
  took 0.28% less time, too small a difference to draw a conclusion.
* **Memory.** Use each order once. Compare the initial table and the table
  after 24 consecutive appends, forcing layout each time. At each checkpoint
  wait two animation frames, then take three samples 75 ms apart and use
  the median sum of resident bytes for the browser and its content process.
  The candidate started **0.67 MiB higher** than the prerequisites and
  ended **23.97 MiB lower** (6.94% lower across paired rounds). The sum can
  count shared pages twice. Peak and private memory were outside this check.

## Layout checks

The [pinned WPT revision](https://github.com/web-platform-tests/wpt/tree/c154e12b61df783fb65da501f1b414c4a35db3bb)
supplied 2,210 selected pages. We compared 2,169 on all three builds.
The scope filter left out 41 pages, 18 by test name, 22 by
element or API and one with a reference outside the selected scope.

| Directory | Selected | Checked |
| --- | ---: | ---: |
| `css/CSS2/tables` | 375 | 375 |
| `css/css-tables` | 357 | 351 |
| `css/css-overflow` | 1,063 | 1,046 |
| `css/css-position` | 415 | 397 |

Of the first 360 pages, only the [orthogonal caption test](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-tables/caption-orthogonal-margin-in-table-block-axis.html)
varied. Each build passed 11 of 12 repeats. The other 1,809 pages matched
across all builds, with 1,299 passes, 378 failures, 123 partial results,
eight timeouts and one error. All 3,534 subtest outcomes there matched.
We saw no stable gain or loss. The full WPT score is unchanged.

A separate check compared edited tables with fresh layouts. Collapsing
a column or column group could leave descendants with stale rectangles
on all three builds, even when the pixels matched. This defect remains
in the measured candidate.

## Separate static table comparison

For this comparison we timed a synchronous edit through forced layout on one
Mac. We left startup, navigation, paint and presentation outside the interval.
The three Skim builds are the same combinations described above. This series
used a separate workload and its results stand apart from the earlier timing
and memory measurements.

| Build | Append (ms) | Widen once (ms) | Repeated widening (ms) |
| --- | ---: | ---: | ---: |
| Chrome 159.0.8154.113 | 2.610 | 8.470 | 8.015 |
| Firefox 162.0.2 | 4.800 | 5.960 | 5.500 |
| Skim stage 3213 | 20.675 | 21.990 | 19.905 |
| Three prerequisites | 21.665 | 22.320 | 20.060 |
| Candidate with row boxes | 11.770 | 22.205 | 20.580 |

The table gives medians across 12 balanced rounds. Each round launched all
five builds in sequence. We kept all 60 measured launches and ran eight
additional same-build controls separately. An earlier attempt stopped on
a final DOM check. We corrected the untimed padding cleanup in all four
templates and restarted with fresh launches in the original order. No timings
from the stopped attempt entered the comparison.

We compared times within each round before taking medians. The candidate
used 45.61% less append time than the prerequisites and 43.81% less than
stage 3213. It beat both in all 12 rounds. Appending still took 4.42× as
long as Chrome (95% interval 4.33–4.65) and 2.44× as long as Firefox
(2.36–2.66). We used 20,000 bootstrap draws for each interval. Repeated
widening took 2.99% longer than with the prerequisites, with a slowdown in
11 of 12 rounds.

The DOM checksums matched. Chrome differed by one CSS pixel at four sampled
cell offsets on append and eight on widening. We did not establish pixel
equivalence. These observations apply only to synchronous table layout.

## Six builds on the same table

On 31 December 2026 we repeated the static comparison on macOS 27.0.1 arm64
with a sixth browser, Ladybird. We kept the stage 3213 baseline, the same
three prerequisites and the same pending row-box candidate. Each round
ran all six builds, one at a time. Every build occupied each position twice
over the 12 rounds. All 72 launches contributed timings. We kept 36 extra
instrumented launches separate.

The table had 4,000 rows and five cells per row. We timed one synchronous
edit through the read of `offsetHeight`, excluding paint and presentation.
For repeated widening each launch contributed the median of five changes.
The table gives medians across the 12 launches for each build, in milliseconds.
Lower times are better.

| Build | Append | Widen once | Repeated widening |
| --- | ---: | ---: | ---: |
| Chrome 159.0.8154.113 | 2.635 | 8.470 | 8.200 |
| Firefox 162.0.2 | 4.380 | 5.820 | 5.440 |
| Ladybird 2026.53.1 | 8.1775 | 13.555 | 12.9575 |
| Skim stage 3213 | 20.595 | 21.750 | 19.960 |
| Three prerequisites | 20.905 | 22.840 | 20.035 |
| Pending row-box candidate | 11.845 | 22.505 | 20.615 |

Ratios are medians of within-round ratios, so they can differ from a ratio
of the displayed medians. The candidate took less time to append than the
prerequisites in all 12 rounds. It took 4.52× as long as Chrome, 2.64× as
long as Firefox and 1.44× as long as Ladybird. Single widening was inconclusive.
Repeated widening cost 3.31% more than the prerequisites in the paired
comparison and was slower in ten rounds. The patches remain pending.

The DOM checksums matched. The Skim builds agreed on geometry. Some sampled
cell offsets in Chrome and Ladybird differed from Skim by one CSS pixel.
The comparison measures this layout operation only. The signed [Ladybird
release](https://github.com/LadybirdBrowser/ladybird/releases/tag/2026.53.1)
at [bfaa2558](https://github.com/LadybirdBrowser/ladybird/commit/bfaa25584bf46c235452176ab9225e4927d68e03)
predates [#21360](https://github.com/LadybirdBrowser/ladybird/pull/21360)
and [#21354](https://github.com/LadybirdBrowser/ladybird/pull/21354).
The table describes that release.
