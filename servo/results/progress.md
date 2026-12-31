# Servo WPT support

Every full run uses the same 128,648 URLs at [WPT c154e12b61](https://github.com/web-platform-tests/wpt/tree/c154e12b61df783fb65da501f1b414c4a35db3bb). Priority covers URLs that Chrome Stable and Safari Stable both pass. The broader target includes every URL passed by Chrome, Safari or Firefox Stable.

| Full run | Priority | Broader target | All URLs | Timeouts | Crashes | Skips |
|---|---:|---:|---:|---:|---:|---:|
| Servo nightly | 80,728 / 95,184 (84.81%) | 92,411 / 120,442 (76.73%) | 92,788 / 128,648 (72.13%) | 1,612 | 53 | 319 |
| Local [base](full/base.json.xz) | 80,623 / 95,184 (84.70%) | 92,265 / 120,442 (76.61%) | 92,640 / 128,648 (72.01%) | 1,908 | 276 | 319 |
| Local [builtin](full/builtin.json.xz) | 81,793 / 95,184 (85.93%) | 93,632 / 120,442 (77.74%) | 94,003 / 128,648 (73.07%) | 1,894 | 275 | 319 |
| Local [flowedges](full/flowedges.json.xz) | 82,158 / 95,184 (86.31%) | 94,373 / 120,442 (78.36%) | 95,279 / 128,648 (74.06%) | 1,892 | 280 | 319 |
| Local [tryorder](full/tryorder.json.xz) | 82,620 / 95,184 (86.80%) | 94,949 / 120,442 (78.83%) | 95,884 / 128,648 (74.53%) | 1,919 | 273 | 319 |
| Local [svgroot](full/svgroot.json.xz) | 83,369 / 95,184 (87.59%) | 95,872 / 120,442 (79.60%) | 96,836 / 128,648 (75.27%) | 1,942 | 40 | 319 |
| Local [gridaxes](full/gridaxes.json.xz) | 83,904 / 95,184 (88.15%) | 96,535 / 120,442 (80.15%) | 97,522 / 128,648 (75.81%) | 1,939 | 6 | 319 |
| Local [siblingsubtree](full/siblingsubtree.json.xz) | 84,668 / 95,184 (88.95%) | 97,512 / 120,442 (80.96%) | 98,575 / 128,648 (76.62%) | 1,898 | 14 | 319 |
| Local [canvasmath](full/canvasmath.json.xz) | 85,307 / 95,184 (89.62%) | 98,305 / 120,442 (81.62%) | 99,441 / 128,648 (77.30%) | 1,890 | 9 | 319 |
| Local [svgsubpixels](full/svgsubpixels.json.xz) | 85,437 / 95,184 (89.76%) | 98,480 / 120,442 (81.77%) | 99,618 / 128,648 (77.43%) | 1,875 | 8 | 319 |
| Local [scrollsettle](full/scrollsettle.json.xz) | 86,389 / 95,184 (90.76%) | 99,654 / 120,442 (82.74%) | 100,847 / 128,648 (78.39%) | 1,616 | 10 | 319 |
| Local [containershorthand](full/containershorthand.json.xz) | 86,392 / 95,184 (90.76%) | 99,664 / 120,442 (82.75%) | 100,859 / 128,648 (78.40%) | 1,604 | 8 | 319 |
| Local [mapcontext](full/mapcontext.json.xz) | 86,487 / 95,184 (90.86%) | 99,803 / 120,442 (82.86%) | 100,999 / 128,648 (78.51%) | 1,605 | 5 | 319 |
| Local [hoverretarget](full/hoverretarget.json.xz) | 86,684 / 95,184 (91.07%) | 100,135 / 120,442 (83.14%) | 101,339 / 128,648 (78.77%) | 1,575 | 10 | 319 |
| Local [svgimagesize](full/svgimagesize.json.xz) | 88,783 / 95,184 (93.28%) | 103,407 / 120,442 (85.86%) | 104,767 / 128,648 (81.44%) | 1,360 | 1 | 319 |
| Local [quirksbodyscroll](full/quirksbodyscroll.json.xz) | 90,670 / 95,184 (95.26%) | 105,913 / 120,442 (87.94%) | 107,312 / 128,648 (83.42%) | 1,226 | 2 | 319 |
| Local [timerclear](full/timerclear.json.xz) | 90,712 / 95,184 (95.30%) | 105,982 / 120,442 (87.99%) | 107,389 / 128,648 (83.48%) | 1,203 | 2 | 319 |
| Local [topanchormode](full/topanchormode.json.xz) | 91,275 / 95,184 (95.89%) | 106,701 / 120,442 (88.59%) | 108,120 / 128,648 (84.04%) | 1,075 | 2 | 319 |
| Local [hyphensproperty](full/hyphensproperty.json.xz) | 91,962 / 95,184 (96.61%) | 107,680 / 120,442 (89.40%) | 109,128 / 128,648 (84.83%) | 1,027 | 2 | 319 |
| Local [hyphensproperty-libwebrtc](full/hyphensproperty-libwebrtc.json.xz) | 92,067 / 95,184 (96.73%) | 107,806 / 120,442 (89.51%) | 109,258 / 128,648 (84.93%) | 1,061 | 2 | 319 |
| Local [hyphensproperty-gstreamer](full/hyphensproperty-gstreamer.json.xz) | 92,194 / 95,184 (96.86%) | 108,030 / 120,442 (89.69%) | 109,489 / 128,648 (85.11%) | 751 | 3 | 319 |
| Local [avifsignature](full/avifsignature.json.xz) | 94,776 / 95,184 (99.57%) | 112,757 / 120,442 (93.62%) | 114,683 / 128,648 (89.14%) | 599 | 1 | 319 |
| Local [avifsignature-multiprocess](full/avifsignature-multiprocess.json.xz) | 94,751 / 95,184 (99.55%) | 112,742 / 120,442 (93.61%) | 114,672 / 128,648 (89.14%) | 639 | 46 | 319 |
| Local [serializedbodytypes](full/serializedbodytypes.json.xz) | 94,933 / 95,184 (99.74%) | 113,078 / 120,442 (93.89%) | 115,025 / 128,648 (89.41%) | 575 | 1 | 319 |
| Local [texsuboffset](full/texsuboffset.json.xz) | 94,987 / 95,184 (99.79%) | 113,166 / 120,442 (93.96%) | 115,113 / 128,648 (89.48%) | 575 | 1 | 319 |

## Local [texsuboffset](full/texsuboffset.json.xz)

Each column counts that engine’s passes on the same URLs. See [scores by area](areas.csv) and [reproduction instructions](../README.md).

| Sample | URLs | Servo | Chrome | Safari | Firefox | Ladybird |
|---|---:|---:|---:|---:|---:|---:|
| Chrome and Safari | 95,184 | 94,987 (99.79%) | 95,184 (100.00%) | 95,184 (100.00%) | 92,701 (97.39%) | 89,992 (94.55%) |
| All three stable browsers | 92,701 | 92,578 (99.87%) | 92,701 (100.00%) | 92,701 (100.00%) | 92,701 (100.00%) | 88,544 (95.52%) |
| Any stable browser | 120,442 | 113,166 (93.96%) | 115,904 (96.23%) | 97,642 (81.07%) | 109,281 (90.73%) | 104,854 (87.06%) |
| All URLs | 128,648 | 115,113 (89.48%) | 115,904 (90.09%) | 97,642 (75.90%) | 109,281 (84.95%) | 106,005 (82.40%) |

## Focused rebase comparison

Both patched builds stop at `columnlegend`. [Old Servo](https://github.com/servo/servo/tree/eeea6a92549526fd70a8550caf68e0695ec1256f) and [new Servo](https://github.com/servo/servo/tree/d7997db4110b8e2e0470c4d8ee2c73c67105bad5) use the same WPT pin. Each change cell shows URL gains/losses, then assertion gains/losses. These [focused results](rebase.json.gz) do not update the full score.

| Selection | Old base | Old patched | New base | New patched | Upstream alone | Local on old | Local on new | Patched change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Upstream areas | 63 / 123 (51.22%) | 63 / 123 (51.22%) | 63 / 123 (51.22%) | 63 / 123 (51.22%) | +0/−0, +0/−0 | +0/−0, +0/−0 | +0/−0, +0/−0 | +0/−0, +0/−0 |
| Shared source files | 24 / 75 (32.00%) | 61 / 75 (81.33%) | 24 / 75 (32.00%) | 61 / 75 (81.33%) | +0/−0, +0/−0 | +37/−0, +181/−0 | +37/−0, +181/−0 | +0/−0, +0/−0 |
| WebRTC enabled | 1 / 15 (6.67%) | 1 / 15 (6.67%) | 6 / 15 (40.00%) | 6 / 15 (40.00%) | +5/−0, +113/−0 | +0/−0, +0/−0 | +0/−0, +0/−0 | +5/−0, +113/−0 |
| Khronos WebGL | 10 / 15 (66.67%) | 10 / 15 (66.67%) | 10 / 15 (66.67%) | 10 / 15 (66.67%) | +0/−0, +1/−0 | +0/−0, +0/−0 | +0/−0, +0/−0 | +0/−0, +1/−0 |

The first two rows use benchmark settings. WebRTC uses an extra preference. The Khronos suite is outside the shared inventory. Selections overlap.

## Focused rebase comparison: d7997db411 → 875075355c

Both patched builds stop at `argumentobjectroot`. [Old Servo](https://github.com/servo/servo/tree/d7997db4110b8e2e0470c4d8ee2c73c67105bad5) and [new Servo](https://github.com/servo/servo/tree/875075355c13ed501ee9018ed0ba992d526addb6) use the same WPT pin. Each change cell shows URL gains/losses, then assertion gains/losses. These [focused results](rebase-875075355.json.gz) do not update the full score.

| Selection | Old base | Old patched | New base | New patched | Upstream alone | Local on old | Local on new | Patched change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Changed upstream areas | 51 / 104 (49.04%) | 53 / 104 (50.96%) | 53 / 104 (50.96%) | 55 / 104 (52.88%) | +2/−0, +33/−0 | +2/−0, +13/−9 | +2/−0, +13/−9 | +2/−0, +33/−0 |
| Parser controls | 42 / 132 (31.82%) | 88 / 132 (66.67%) | 43 / 132 (32.58%) | 89 / 132 (67.42%) | +1/−0, +31/−0 | +46/−0, +466/−0 | +46/−0, +466/−0 | +1/−0, +31/−0 |

All four builds use macOS arm64, the same release settings, dummy media and experimental WPT options. Selections overlap and are not a full-suite score.

In the changed-area selection, both local comparisons include nine passing CORS assertions whose names change from server port 18000 to 38000. The raw +13/−9 assertion counts retain these nine name changes and four additional passes. The upstream and patched-change comparisons use matching names.

## Focused rebase comparison: 875075355c → 158dd1a988

Both patched builds stop at `topanchormode`. [Old Servo](https://github.com/servo/servo/tree/875075355c13ed501ee9018ed0ba992d526addb6) and [new Servo](https://github.com/servo/servo/tree/158dd1a9887feeb86dae5d533e8e57273a1ee848) use the same WPT pin. Each change cell shows URL gains/losses, then assertion gains/losses. These [focused results](rebase-158dd1a98.json.gz) do not update the full score.

| Selection | Old base | Old patched | New base | New patched | Upstream alone | Local on old | Local on new | Patched change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Changed upstream expectations | 7 / 110 (6.36%) | 59 / 110 (53.64%) | 47 / 110 (42.73%) | 77 / 110 (70.00%) | +44/−4, +667/−26 | +53/−1, +2106/−0 | +30/−0, +1765/−0 | +18/−0, +324/−24 |
| Changed upstream areas | 72 / 1,733 (4.15%) | 1,532 / 1,733 (88.40%) | 72 / 1,733 (4.15%) | 1,525 / 1,733 (88.00%) | +1/−1, +68/−7 | +1465/−5, +11090/−21 | +1461/−8, +11022/−20 | +0/−7, +0/−6 |

All four builds use Linux x86_64, the same release settings, dummy media and experimental WPT options. Selections overlap and are not a full-suite score.

Upstream's `resvg` 0.51 and its new `align` mapping cost the patched build the checks listed in the [rebase notes](../notes/rebase-158dd1a988.md#pages-that-lost-something). The other losses between the patched builds are pages that vary from run to run on both.

## Local runs

Local runs use macOS arm64 with Servo’s experimental WPT options. They use dummy media and the `rtc` build for WebRTC, unless the run repeats a stage or comes after one that does. A repeat is named after what it changed: `libwebrtc` can send audio and video, and `gstreamer` plays media. The full runs from base through tryorder use the original Servo revision. Later full runs include upstream changes. The public runs use different platforms and builds. The [run index](full/runs.json) pins each compressed report by its uncompressed SHA-256. Each report preserves assertion names, order and duplicates.

## Public runs

The public Servo result and the browser comparisons come from wpt.fyi. The [report pins](browsers.json) include the OS, download URL and uncompressed SHA-256 for each browser.

- [servo Servo 0.9.0-4f6d8c08f](https://wpt.fyi/results/?run_id=6250295030710272) on linux 22.04
- [chrome 159.0.8154.59](https://wpt.fyi/results/?run_id=5161845493858304) on linux 22.04
- [safari 27.2 (22625.2.8.11.9)](https://wpt.fyi/results/?run_id=5139477975269376) on mac 27.20
- [firefox 162.0](https://wpt.fyi/results/?run_id=4837850072481792) on linux 22.04
- [ladybird 1.0-37be42b5a8c](https://wpt.fyi/results/?run_id=6220889671335936) on linux 26.04
