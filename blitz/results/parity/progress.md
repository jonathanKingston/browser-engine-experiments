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
| canvaspaths | 22,935 / 45,540 (50.36%) | 25,534 / 61,387 (41.60%) | 26,020 / 68,026 (38.25%) | 48,099 / 68,026 (70.71%) | 1,538 | 379 | 3,143 | 0 | 2,118 |

## Latest full run (canvaspaths)

Across the full inventory Blitz leads Ladybird in 24 of [the 789 areas](areas.csv) and trails in 515. Both engines have the same positive score in 63 and neither passes a URL in 187.

| Sample | URLs | Blitz | Ladybird | Gap | Only Blitz | Only Ladybird |
|---|---:|---:|---:|---:|---:|---:|
| Chrome and Safari | 45,540 | 22,935 (50.36%) | 40,571 (89.09%) | -17,636 | 821 | 18,457 |
| All three stable browsers | 43,236 | 22,484 (52.00%) | 39,276 (90.84%) | -16,792 | 746 | 17,538 |
| Any stable browser | 61,387 | 25,534 (41.60%) | 47,040 (76.63%) | -21,506 | 1,554 | 23,060 |
| All selected | 68,140 | 26,020 (38.19%) | 48,204 (70.74%) | -22,184 | 1,819 | 24,003 |
| All reported | 68,026 | 26,020 (38.25%) | 48,099 (70.71%) | -22,079 | 1,819 | 23,898 |
| CSS and SVG | 38,113 | 21,877 (57.40%) | 28,894 (75.81%) | -7,017 | 1,536 | 8,553 |
| Tables | 732 | 688 (93.99%) | 663 (90.57%) | +25 | 50 | 25 |
| css | 36,487 | 21,398 (58.65%) | 27,884 (76.42%) | -6,486 | 1,439 | 7,925 |
| svg | 1,626 | 479 (29.46%) | 1,010 (62.12%) | -531 | 97 | 628 |
| html | 9,969 | 2,757 (27.66%) | 7,269 (72.92%) | -4,512 | 181 | 4,693 |
| html/canvas | 3,132 | 1,720 (54.92%) | 2,287 (73.02%) | -567 | 126 | 693 |

Gains and losses are relative to the previous full run. [Individual losses](losses.csv) include named assertions and new skips, crashes and timeouts. See the [method and replay instructions](README.md).
