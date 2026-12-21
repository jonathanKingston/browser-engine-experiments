# Blitz WPT support

The priority column counts URLs both Chrome Stable and Safari Stable pass. The broader target includes every URL that at least one of Chrome, Safari or Firefox passes. Each percentage is the fraction of that set Blitz passes.

| Full run | Priority | Broader target | All reported | Ladybird overall | Gained | Lost | Timeouts | Crashes | Skips |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0020 | 20,432 / 45,540 (44.87%) | 23,004 / 61,387 (37.47%) | 23,599 / 68,026 (34.69%) | 48,099 / 68,026 (70.71%) | 0 | 0 | 3,563 | 7 | 2,114 |
| coverage | 21,039 / 45,540 (46.20%) | 23,724 / 61,387 (38.65%) | 24,321 / 68,026 (35.75%) | 48,099 / 68,026 (70.71%) | 727 | 5 | 3,560 | 7 | 2,115 |
| fixes | 21,122 / 45,540 (46.38%) | 23,810 / 61,387 (38.79%) | 24,422 / 68,026 (35.90%) | 48,099 / 68,026 (70.71%) | 115 | 14 | 3,560 | 7 | 2,115 |

## Latest full run (fixes)

Across the full inventory Blitz leads Ladybird in 22 of [the 789 areas](areas.csv) and trails in 517. Both engines have the same positive score in 63 and neither passes a URL in 187.

| Sample | URLs | Blitz | Ladybird | Gap | Only Blitz | Only Ladybird |
|---|---:|---:|---:|---:|---:|---:|
| Chrome and Safari | 45,540 | 21,122 (46.38%) | 40,571 (89.09%) | -19,449 | 797 | 20,246 |
| All three stable browsers | 43,236 | 20,694 (47.86%) | 39,276 (90.84%) | -18,582 | 728 | 19,310 |
| Any stable browser | 61,387 | 23,810 (38.79%) | 47,040 (76.63%) | -23,230 | 1,629 | 24,859 |
| All selected | 68,140 | 24,422 (35.84%) | 48,204 (70.74%) | -23,782 | 2,020 | 25,802 |
| All reported | 68,026 | 24,422 (35.90%) | 48,099 (70.71%) | -23,677 | 2,020 | 25,697 |
| CSS and SVG | 38,113 | 21,612 (56.71%) | 28,894 (75.81%) | -7,282 | 1,606 | 8,888 |
| Tables | 732 | 457 (62.43%) | 663 (90.57%) | -206 | 31 | 237 |
| css | 36,487 | 21,132 (57.92%) | 27,884 (76.42%) | -6,752 | 1,508 | 8,260 |
| svg | 1,626 | 480 (29.52%) | 1,010 (62.12%) | -530 | 98 | 628 |
| html | 9,969 | 1,426 (14.30%) | 7,269 (72.92%) | -5,843 | 312 | 6,155 |
| html/canvas | 3,132 | 418 (13.35%) | 2,287 (73.02%) | -1,869 | 255 | 2,124 |

Gains and losses are relative to the previous full run. [Individual losses](losses.csv) include named assertions and new skips, crashes and timeouts. See the [method and replay instructions](README.md).
