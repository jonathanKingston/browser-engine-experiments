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
