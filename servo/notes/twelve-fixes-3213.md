# Twelve pending fixes together on stage 3213

On 1 January 2027, a build with twelve fixes and `imagemaphover`, which was already pending, ran a selection of WPT pages. The control is stage 3213 without them. Both ran on Linux x86-64. Five of the twelve have been added to the pending queue since: `patternbilinear`, `sidewaysright`, `svgspacefragments`, `svguserules` and `tablescrollsize`. The runs are from before the rule to use GStreamer and libwebrtc for every build. They used dummy media and `rtc`, except in the separate [media run](#media).

| | Stage 3213 | Combined |
| --- | ---: | ---: |
| Pages | 19,703 | 19,703 |
| Passing pages, one run | 16,876 | 16,919 |
| Exclusive passes in all three repeats (54 pages) | 0 | 45 |

The combined build gained 48 passes and lost five in the first run, for a net gain of 43. The [scoring rule](../../scripts/parity.py) requires at least one assertion for a test with status `OK`, and all assertions must pass. Both builds reported `OK` with zero assertions for `cookies/third-party-cookies/third-party-cookies.tentative.https.html`. That page stays in the denominator and earns neither build a pass.

Of the 54 pages whose status or assertion counts changed, 45 passed only on the combined build in all three repeats. These include 42 individual gains, the caret page that passed in the combined run but failed each individual comparison, and two gains from the earlier `imagemaphover` patch. None of the three repeats lost a pass. The [list of 46 gains](twelve-fixes-3213.tsv) also includes an order-sensitive SVG hover result.

## Every page in the run

| File | Contents | SHA-256 of the uncompressed file |
| --- | --- | --- |
| [Combined run](../results/batches/twelve-fixes-3213.tsv.gz) | All 19,703 URLs with their start order, status and assertions on both builds | `8897dd5e56e4cf68638c5a1e862b29690851ea1b3d8ce9d4b58036e1dbee1e74` |
| [Repeats](../results/batches/twelve-fixes-3213-repeats.tsv.gz) | Each run after it, with every page that changed and the runs of `use-instance-hover.html` | `3e30a7478a3c5e8e3b465070225444e47e7ba3bb9da1fb26dc003c7ebc050635` |

The eleven individual comparisons outside `shortmedia` cover 19,704 distinct URLs. The run left out one of them, `svg/types/scripted/SVGLength-px-with-context.html`, because it was on a list of pages that change between runs of one build. It doesn't change in the comparison of `svguserules`, which is older than its place on that list. Nothing else was left out or replaced. URLs keep their query strings. The combined run covers 43 of the 44 individual gains. The remaining URL, `media-source/last-frame-dimensions.html`, belongs to the separate GStreamer comparison.

Six browsers ran at a time, so the start order mixes them. The log doesn't say which browser ran a page. `use-instance-hover.html` was the 13,257th page to start on the control and the 18,546th on the combined build. `filterable-select-appearance.tentative.html` started 180 pages before it on the control and 5,995 before it on the combined build.

## How the estimate counts these changes

The twelve individual comparisons show 44 distinct new passing pages, including the separate GStreamer result, and 11 additional passing assertions. They lost no passing pages or assertions. Four of those 44 pages are tentative. On [main at review time](https://github.com/jonathanKingston/skim-engine/tree/41481a9052014e682cfb272dff46875fd6eeb3c7), none of the other 40 already passed on stage 3213 or overlapped another pending gain or loss. Those 40 estimated gains include the order-sensitive hover result. The estimate gives losses precedence and counts each URL once. Neither the combined table nor the separate media run is added again. The full-run score is unchanged.

The tentative `shadow-dom/Document-caretPositionFromPoint.tentative.html` page passed 11 of 14 assertions on both individual controls. It reached 12 with `hiddencaretcontrols` alone and 13 with `textareacharwidth` alone. Only the combined result lists 14 of 14. Neither individual report contributes a passing page for it.

## What doesn't repeat

* `use-instance-hover.html` timed out twice and passed once on the combined build in the three repeats. It passed six times among 32 other pages and eight times alone. The solo runs tested only the combined build. It times out on both builds if it runs right after `filterable-select-appearance.tentative.html` in the same browser. The pointer action then fails with "invalid argument". This bug is older than these entries and has no fix yet.
* Four WebSocket pages over HTTP/2 timed out once on the combined build and one on the control. All five passed in three repeats on both.
* `prefetch-document.html` and `single-download-preload.html` change between runs on both builds.
* `filterable-select-appearance.tentative.html` fails on both. It timed out once.

## Media

`shortmedia` needs the GStreamer backend. On 715 media pages `last-frame-dimensions.html` is the only one that changes in all three repeats: both of its checks pass instead of one. In the single run of all 715, five pages crashed or timed out on the control and four others crashed on the combined build. None of those repeats as a difference.

## With everything else that is pending

A third build also has every other entry that was pending on `main` at `e4ba57dd7`, except `classicprint`, which doesn't apply to this stage. Its Servo tree is `ea3115189f76f5a56c848f4dc38f78646e5f47a4`. It ran 3,406 pages: the SVG, CSSOM View, table and overflow tests, and the pages that any pending entry changes.

All 46 pages in the list pass there too. `position-absolute-in-inline-vertical-lr` and `position-absolute-in-inline-vertical-writing-modes` lose checks, which comes from `fontqueue` and is explained in [its notes](fonts-during-layout.md).

## Builds

The patches were applied in this order: `svguserules`, `imagemaphover`, `svgusehover`, `firstpartyhsts`, `hiddencaretcontrols`, `keysonehost`, `patternbilinear`, `shortmedia`, `sidewaysright`, `stylesheetreferrer`, `svgspacefragments`, `tablescrollsize`, `textareacharwidth`. Only `svgusehover` needs its place, after the two before it.

| Input | Stage 3213 | Combined |
| --- | --- | --- |
| Servo tree | `28a471ba170d6470b2769efa1d81f5dbeb0f7e8e` | `27a0e36fc4022d8b217f2e92cbfd08fe829fa2da` |
| Stylo tree | `2313c7a402918c9b15266d4639c7437ddcbc84ed` | `890f41fe0f07a41f77dd788745967aa1fe2c6983` |
| usvg tree | `04ceb223756a7cff91d601b3883384a22826552e` | `dce35282819923a414b02329550cc158ca609cfd` |
| resvg tree | `e85a995f2993679b6d91ec2018bc2c2d9473ac5c` | `4a2335d47441994de9f0d29814c2e18b176dc500` |
| Binary SHA-256 | `6bc3a3717632875ca983fed24ac554a53f69f51982f7c9500aeda608b377f8d3` | `a291d7bb2587066fc0dcbe6790b66963f6ad5da3cba61618449214eacb70e087` |

Both used `scripts/servo_wpt.py` headless with temporary storage, six browsers at a time, the `rtc` WebRTC backend, dummy media and the [pinned WPT revision](https://github.com/web-platform-tests/wpt/tree/c154e12b61df783fb65da501f1b414c4a35db3bb). `wptrunner` waits for the completion signal of each test. This run measured correctness only.
