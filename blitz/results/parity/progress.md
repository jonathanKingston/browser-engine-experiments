# Blitz WPT support

The priority column counts URLs both Chrome Stable and Safari Stable pass. The broader target includes every URL that at least one of Chrome, Safari or Firefox passes. Each percentage is the fraction of that set Blitz passes.

| Full run | Priority | Broader target | All reported | Ladybird overall | Gained | Lost | Timeouts | Crashes | Skips |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0020 | 20,432 / 45,540 (44.87%) | 23,004 / 61,387 (37.47%) | 23,599 / 68,026 (34.69%) | 48,099 / 68,026 (70.71%) | 0 | 0 | 3,563 | 7 | 2,114 |
| coverage | 21,039 / 45,540 (46.20%) | 23,724 / 61,387 (38.65%) | 24,321 / 68,026 (35.75%) | 48,099 / 68,026 (70.71%) | 727 | 5 | 3,560 | 7 | 2,115 |
| fixes | 21,122 / 45,540 (46.38%) | 23,810 / 61,387 (38.79%) | 24,422 / 68,026 (35.90%) | 48,099 / 68,026 (70.71%) | 115 | 14 | 3,560 | 7 | 2,115 |
| controls | 21,420 / 45,540 (47.04%) | 24,174 / 61,387 (39.38%) | 24,803 / 68,026 (36.46%) | 48,099 / 68,026 (70.71%) | 383 | 2 | 3,556 | 0 | 2,115 |
| inlineframes | 21,420 / 45,540 (47.04%) | 24,175 / 61,387 (39.38%) | 24,804 / 68,026 (36.46%) | 48,099 / 68,026 (70.71%) | 1 | 0 | 3,138 | 0 | 2,115 |
| tableboxes | 21,460 / 45,540 (47.12%) | 24,230 / 61,387 (39.47%) | 24,861 / 68,026 (36.55%) | 48,099 / 68,026 (70.71%) | 57 | 0 | 3,138 | 0 | 2,115 |

## Latest full run (tableboxes)

Across the full inventory Blitz leads Ladybird in 24 of [the 789 areas](areas.csv) and trails in 514. Both engines have the same positive score in 64 and neither passes a URL in 187.

| Sample | URLs | Blitz | Ladybird | Gap | Only Blitz | Only Ladybird |
|---|---:|---:|---:|---:|---:|---:|
| Chrome and Safari | 45,540 | 21,460 (47.12%) | 40,571 (89.09%) | -19,111 | 816 | 19,927 |
| All three stable browsers | 43,236 | 21,018 (48.61%) | 39,276 (90.84%) | -18,258 | 741 | 18,999 |
| Any stable browser | 61,387 | 24,230 (39.47%) | 47,040 (76.63%) | -22,810 | 1,670 | 24,480 |
| All selected | 68,140 | 24,861 (36.49%) | 48,204 (70.74%) | -23,343 | 2,080 | 25,423 |
| All reported | 68,026 | 24,861 (36.55%) | 48,099 (70.71%) | -23,238 | 2,080 | 25,318 |
| CSS and SVG | 38,113 | 22,029 (57.80%) | 28,894 (75.81%) | -6,865 | 1,661 | 8,526 |
| Tables | 732 | 688 (93.99%) | 663 (90.57%) | +25 | 50 | 25 |
| css | 36,487 | 21,549 (59.06%) | 27,884 (76.42%) | -6,335 | 1,563 | 7,898 |
| svg | 1,626 | 480 (29.52%) | 1,010 (62.12%) | -530 | 98 | 628 |
| html | 9,969 | 1,446 (14.50%) | 7,269 (72.92%) | -5,823 | 317 | 6,140 |
| html/canvas | 3,132 | 424 (13.54%) | 2,287 (73.02%) | -1,863 | 261 | 2,124 |

Gains and losses are relative to the previous full run. [Individual losses](losses.csv) include named assertions and new skips, crashes and timeouts. See the [method and replay instructions](README.md).
