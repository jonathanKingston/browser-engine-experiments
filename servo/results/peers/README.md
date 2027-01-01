# Which WPTs does Servo miss that other engines pass?

On [the same WPT revision](https://github.com/web-platform-tests/wpt/tree/c154e12b61df783fb65da501f1b414c4a35db3bb), at least two stable browsers pass 109,684 URLs. Servo at `texsuboffset` misses **1,233** of them. All three browsers pass **123** of those misses.

The [complete local runs](../full) use macOS arm64, and experimental features. The [score table](../progress.md#local-runs) names the media and WebRTC backends. The public products use different hosts and builds. The full comparison stops at the last complete local build. [Focused tests](../focused.md) of later changes are reported separately.

| Product or build | All shared URLs | At least two peers pass | All three pass |
|---|---:|---:|---:|
| Chrome | 115,904 / 128,648 (90.09%) | 108,356 / 109,684 (98.79%) | 92,701 / 92,701 (100.00%) |
| Firefox | 109,281 / 128,648 (84.95%) | 107,201 / 109,684 (97.74%) | 92,701 / 92,701 (100.00%) |
| Safari | 97,642 / 128,648 (75.90%) | 96,512 / 109,684 (87.99%) | 92,701 / 92,701 (100.00%) |
| Servo nightly | 92,788 / 128,648 (72.13%) | 91,098 / 109,684 (83.05%) | 79,908 / 92,701 (86.20%) |
| Local [base](../full/base.json.xz) | 92,640 / 128,648 (72.01%) | 90,971 / 109,684 (82.94%) | 79,810 / 92,701 (86.09%) |
| Local [builtin](../full/builtin.json.xz) | 94,003 / 128,648 (73.07%) | 92,255 / 109,684 (84.11%) | 80,957 / 92,701 (87.33%) |
| Local [flowedges](../full/flowedges.json.xz) | 95,279 / 128,648 (74.06%) | 92,649 / 109,684 (84.47%) | 81,310 / 92,701 (87.71%) |
| Local [tryorder](../full/tryorder.json.xz) | 95,884 / 128,648 (74.53%) | 93,146 / 109,684 (84.92%) | 81,760 / 92,701 (88.20%) |
| Local [svgroot](../full/svgroot.json.xz) | 96,836 / 128,648 (75.27%) | 93,988 / 109,684 (85.69%) | 82,449 / 92,701 (88.94%) |
| Local [gridaxes](../full/gridaxes.json.xz) | 97,522 / 128,648 (75.81%) | 94,608 / 109,684 (86.26%) | 82,965 / 92,701 (89.50%) |
| Local [siblingsubtree](../full/siblingsubtree.json.xz) | 98,575 / 128,648 (76.62%) | 95,529 / 109,684 (87.09%) | 83,684 / 92,701 (90.27%) |
| Local [canvasmath](../full/canvasmath.json.xz) | 99,441 / 128,648 (77.30%) | 96,282 / 109,684 (87.78%) | 84,297 / 92,701 (90.93%) |
| Local [svgsubpixels](../full/svgsubpixels.json.xz) | 99,618 / 128,648 (77.43%) | 96,441 / 109,684 (87.93%) | 84,425 / 92,701 (91.07%) |
| Local [scrollsettle](../full/scrollsettle.json.xz) | 100,847 / 128,648 (78.39%) | 97,546 / 109,684 (88.93%) | 85,302 / 92,701 (92.02%) |
| Local [containershorthand](../full/containershorthand.json.xz) | 100,859 / 128,648 (78.40%) | 97,553 / 109,684 (88.94%) | 85,303 / 92,701 (92.02%) |
| Local [mapcontext](../full/mapcontext.json.xz) | 100,999 / 128,648 (78.51%) | 97,682 / 109,684 (89.06%) | 85,362 / 92,701 (92.08%) |
| Local [hoverretarget](../full/hoverretarget.json.xz) | 101,339 / 128,648 (78.77%) | 97,938 / 109,684 (89.29%) | 85,552 / 92,701 (92.29%) |
| Local [svgimagesize](../full/svgimagesize.json.xz) | 104,767 / 128,648 (81.44%) | 100,686 / 109,684 (91.80%) | 87,381 / 92,701 (94.26%) |
| Local [quirksbodyscroll](../full/quirksbodyscroll.json.xz) | 107,312 / 128,648 (83.42%) | 102,950 / 109,684 (93.86%) | 89,112 / 92,701 (96.13%) |
| Local [timerclear](../full/timerclear.json.xz) | 107,389 / 128,648 (83.48%) | 102,994 / 109,684 (93.90%) | 89,149 / 92,701 (96.17%) |
| Local [topanchormode](../full/topanchormode.json.xz) | 108,120 / 128,648 (84.04%) | 103,621 / 109,684 (94.47%) | 89,639 / 92,701 (96.70%) |
| Local [hyphensproperty](../full/hyphensproperty.json.xz) | 109,128 / 128,648 (84.83%) | 104,454 / 109,684 (95.23%) | 90,245 / 92,701 (97.35%) |
| Local [hyphensproperty-libwebrtc](../full/hyphensproperty-libwebrtc.json.xz) | 109,258 / 128,648 (84.93%) | 104,564 / 109,684 (95.33%) | 90,344 / 92,701 (97.46%) |
| Local [hyphensproperty-gstreamer](../full/hyphensproperty-gstreamer.json.xz) | 109,489 / 128,648 (85.11%) | 104,731 / 109,684 (95.48%) | 90,470 / 92,701 (97.59%) |
| Local [avifsignature](../full/avifsignature.json.xz) | 114,683 / 128,648 (89.14%) | 108,134 / 109,684 (98.59%) | 92,409 / 92,701 (99.69%) |
| Local [avifsignature-multiprocess](../full/avifsignature-multiprocess.json.xz) | 114,672 / 128,648 (89.14%) | 108,111 / 109,684 (98.57%) | 92,386 / 92,701 (99.66%) |
| Local [serializedbodytypes](../full/serializedbodytypes.json.xz) | 115,025 / 128,648 (89.41%) | 108,373 / 109,684 (98.80%) | 92,522 / 92,701 (99.81%) |
| Local [texsuboffset](../full/texsuboffset.json.xz) | 115,113 / 128,648 (89.48%) | 108,451 / 109,684 (98.88%) | 92,578 / 92,701 (99.87%) |

## Firefox and Safari

The first set contains URLs that both Firefox and Safari pass, regardless of Chrome. The second contains every URL that at least one of the two passes. The last two columns count the URLs each build misses in those sets.

| Build | Both pass | At least one passes | Missed from both | Missed from either |
|---|---:|---:|---:|---:|
| Servo nightly | 80,608 / 94,029 (85.73%) | 91,821 / 112,894 (81.33%) | 13,421 | 21,073 |
| Local [base](../full/base.json.xz) | 80,515 / 94,029 (85.63%) | 91,680 / 112,894 (81.21%) | 13,514 | 21,214 |
| Local [builtin](../full/builtin.json.xz) | 81,694 / 94,029 (86.88%) | 93,026 / 112,894 (82.40%) | 12,335 | 19,868 |
| Local [flowedges](../full/flowedges.json.xz) | 82,052 / 94,029 (87.26%) | 93,734 / 112,894 (83.03%) | 11,977 | 19,160 |
| Local [tryorder](../full/tryorder.json.xz) | 82,506 / 94,029 (87.75%) | 94,298 / 112,894 (83.53%) | 11,523 | 18,596 |
| Local [svgroot](../full/svgroot.json.xz) | 83,203 / 94,029 (88.49%) | 95,179 / 112,894 (84.31%) | 10,826 | 17,715 |
| Local [gridaxes](../full/gridaxes.json.xz) | 83,730 / 94,029 (89.05%) | 95,827 / 112,894 (84.88%) | 10,299 | 17,067 |
| Local [siblingsubtree](../full/siblingsubtree.json.xz) | 84,524 / 94,029 (89.89%) | 96,768 / 112,894 (85.72%) | 9,505 | 16,126 |
| Local [canvasmath](../full/canvasmath.json.xz) | 85,154 / 94,029 (90.56%) | 97,540 / 112,894 (86.40%) | 8,875 | 15,354 |
| Local [svgsubpixels](../full/svgsubpixels.json.xz) | 85,284 / 94,029 (90.70%) | 97,709 / 112,894 (86.55%) | 8,745 | 15,185 |
| Local [scrollsettle](../full/scrollsettle.json.xz) | 86,236 / 94,029 (91.71%) | 98,859 / 112,894 (87.57%) | 7,793 | 14,035 |
| Local [containershorthand](../full/containershorthand.json.xz) | 86,236 / 94,029 (91.71%) | 98,867 / 112,894 (87.58%) | 7,793 | 14,027 |
| Local [mapcontext](../full/mapcontext.json.xz) | 86,319 / 94,029 (91.80%) | 99,004 / 112,894 (87.70%) | 7,710 | 13,890 |
| Local [hoverretarget](../full/hoverretarget.json.xz) | 86,514 / 94,029 (92.01%) | 99,300 / 112,894 (87.96%) | 7,515 | 13,594 |
| Local [svgimagesize](../full/svgimagesize.json.xz) | 88,432 / 94,029 (94.05%) | 102,174 / 112,894 (90.50%) | 5,597 | 10,720 |
| Local [quirksbodyscroll](../full/quirksbodyscroll.json.xz) | 90,200 / 94,029 (95.93%) | 104,594 / 112,894 (92.65%) | 3,829 | 8,300 |
| Local [timerclear](../full/timerclear.json.xz) | 90,237 / 94,029 (95.97%) | 104,640 / 112,894 (92.69%) | 3,792 | 8,254 |
| Local [topanchormode](../full/topanchormode.json.xz) | 90,745 / 94,029 (96.51%) | 105,282 / 112,894 (93.26%) | 3,284 | 7,612 |
| Local [hyphensproperty](../full/hyphensproperty.json.xz) | 91,386 / 94,029 (97.19%) | 106,245 / 112,894 (94.11%) | 2,643 | 6,649 |
| Local [hyphensproperty-libwebrtc](../full/hyphensproperty-libwebrtc.json.xz) | 91,488 / 94,029 (97.30%) | 106,369 / 112,894 (94.22%) | 2,541 | 6,525 |
| Local [hyphensproperty-gstreamer](../full/hyphensproperty-gstreamer.json.xz) | 91,616 / 94,029 (97.43%) | 106,544 / 112,894 (94.38%) | 2,413 | 6,350 |
| Local [avifsignature](../full/avifsignature.json.xz) | 93,686 / 94,029 (99.64%) | 110,547 / 112,894 (97.92%) | 343 | 2,347 |
| Local [avifsignature-multiprocess](../full/avifsignature-multiprocess.json.xz) | 93,666 / 94,029 (99.61%) | 110,529 / 112,894 (97.91%) | 363 | 2,365 |
| Local [serializedbodytypes](../full/serializedbodytypes.json.xz) | 93,813 / 94,029 (99.77%) | 110,820 / 112,894 (98.16%) | 216 | 2,074 |
| Local [texsuboffset](../full/texsuboffset.json.xz) | 93,873 / 94,029 (99.83%) | 110,909 / 112,894 (98.24%) | 156 | 1,985 |

To replay the latest local gaps, use `python3 scripts/servo_peers.py --missing both > urls.txt` from the repository root. Use `--missing either` for the larger set, with the common gaps first. Pass the resulting file to [the focused runner](../../README.md#replay-a-patch).

## Peer combinations

Each row is disjoint. For example, the Chrome and Firefox row excludes Safari passes.

| Only these peers pass | URLs | Local Servo passes | Local Servo misses |
|---|---:|---:|---:|
| Chrome, Firefox, Safari | 92,701 | 92,578 | 123 |
| Chrome, Firefox | 13,172 | 12,169 | 1,003 |
| Chrome, Safari | 2,483 | 2,409 | 74 |
| Firefox, Safari | 1,328 | 1,295 | 33 |

## Largest gaps by test directory

| Area | At least two pass | Servo misses | Of those, all three pass |
|---|---:|---:|---:|
| `webdriver/tests` | 469 | 300 | 0 |
| `css/css-text-decor` | 303 | 65 | 2 |
| `webcodecs` | 232 | 34 | 0 |
| `html/canvas` | 3,277 | 28 | 0 |
| `css/css-text` | 1,629 | 25 | 5 |
| `css/css-overflow` | 494 | 24 | 0 |
| `css/filter-effects` | 411 | 24 | 0 |
| `html/semantics` | 2,466 | 22 | 5 |
| `css/CSS2` | 6,263 | 21 | 1 |
| `loading/early-hints` | 44 | 21 | 0 |
| `document-picture-in-picture` | 20 | 19 | 0 |
| `IndexedDB` | 814 | 17 | 17 |
| `fetch/compression-dictionary` | 20 | 17 | 0 |
| `html/browsers` | 680 | 17 | 3 |
| `editing/other` | 388 | 15 | 2 |
| `css/css-masking` | 560 | 14 | 5 |
| `css/css-view-transitions` | 430 | 14 | 3 |
| `referrer-policy/css-integration` | 28 | 14 | 0 |
| `css/css-break` | 897 | 13 | 0 |
| `css/css-fonts` | 490 | 12 | 3 |

See [every area with a URL that two peers pass](areas.csv) and [the URL list](gaps.csv). Each URL variant counts once. A full pass needs a standalone PASS or an OK harness with at least one subtest and all subtests passing. OK in the gap list indicates incomplete subtest success. Skips, errors, timeouts and crashes count against support.

## Reference runs

- [Chrome 159.0.8154.59](https://wpt.fyi/results/?run_id=5161845493858304) on linux 22.04
- [Firefox 162.0](https://wpt.fyi/results/?run_id=4837850072481792) on linux 22.04
- [Safari 27.2 (22625.2.8.11.9)](https://wpt.fyi/results/?run_id=5139477975269376) on mac 27.20
- [Servo 0.9.0-4f6d8c08f](https://wpt.fyi/results/?run_id=6250295030710272) on linux 22.04

Run `python3 scripts/servo_peers.py` from the repository root to regenerate these files using the repository's hash and inventory checks.
