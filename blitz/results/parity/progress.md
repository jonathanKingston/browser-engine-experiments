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
| raster | 23,268 / 45,540 (51.09%) | 25,885 / 61,387 (42.17%) | 26,372 / 68,026 (38.77%) | 48,099 / 68,026 (70.71%) | 353 | 1 | 3,145 | 0 | 2,119 |
| loading | 23,390 / 45,540 (51.36%) | 26,029 / 61,387 (42.40%) | 26,513 / 68,026 (38.97%) | 48,099 / 68,026 (70.71%) | 158 | 17 | 3,113 | 0 | 2,119 |
| positioning | 23,673 / 45,540 (51.98%) | 26,333 / 61,387 (42.90%) | 26,819 / 68,026 (39.42%) | 48,099 / 68,026 (70.71%) | 306 | 0 | 3,113 | 0 | 2,119 |
| activation | 23,764 / 45,540 (52.18%) | 26,427 / 61,387 (43.05%) | 26,914 / 68,026 (39.56%) | 48,099 / 68,026 (70.71%) | 97 | 2 | 3,246 | 0 | 2,208 |

## Latest full run (activation)

Across the full inventory Blitz leads Ladybird in 27 of [the 789 areas](areas.csv) and trails in 512. Both engines have the same positive score in 63 and neither passes a URL in 187.

| Sample | URLs | Blitz | Ladybird | Gap | Only Blitz | Only Ladybird |
|---|---:|---:|---:|---:|---:|---:|
| Chrome and Safari | 45,540 | 23,764 (52.18%) | 40,571 (89.09%) | -16,807 | 904 | 17,711 |
| All three stable browsers | 43,236 | 23,277 (53.84%) | 39,276 (90.84%) | -15,999 | 802 | 16,801 |
| Any stable browser | 61,387 | 26,427 (43.05%) | 47,040 (76.63%) | -20,613 | 1,653 | 22,266 |
| All selected | 68,140 | 26,914 (39.50%) | 48,204 (70.74%) | -21,290 | 1,919 | 23,209 |
| All reported | 68,026 | 26,914 (39.56%) | 48,099 (70.71%) | -21,185 | 1,919 | 23,104 |
| CSS and SVG | 38,113 | 22,288 (58.48%) | 28,894 (75.81%) | -6,606 | 1,623 | 8,229 |
| Tables | 732 | 688 (93.99%) | 663 (90.57%) | +25 | 50 | 25 |
| css | 36,487 | 21,800 (59.75%) | 27,884 (76.42%) | -6,084 | 1,526 | 7,610 |
| svg | 1,626 | 488 (30.01%) | 1,010 (62.12%) | -522 | 97 | 619 |
| html | 9,969 | 3,210 (32.20%) | 7,269 (72.92%) | -4,059 | 190 | 4,249 |
| html/canvas | 3,132 | 2,074 (66.22%) | 2,287 (73.02%) | -213 | 126 | 339 |

Gains and losses are relative to the previous full run. [Individual losses](losses.csv) include named assertions and new skips, crashes and timeouts. See the [method and replay instructions](README.md).
