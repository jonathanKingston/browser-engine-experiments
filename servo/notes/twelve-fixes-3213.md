# Twelve pending fixes together on stage 3213

On 1 January 2027, a build with twelve fixes and `imagemaphover`, which was already pending, ran every page that the focused comparisons of the twelve cover. The control is stage 3213 without them. Both ran on Linux x86-64.

| | Stage 3213 | Combined |
| --- | ---: | ---: |
| Pages | 19,703 | 19,703 |
| Passing pages, one run | 16,877 | 16,920 |
| Pages that pass only on this build in all three repeats | 0 | 45 |

The [page list](twelve-fixes-3213.tsv) has 46 pages and the entry each belongs to: 44 from the twelve and two from `imagemaphover`. No page got worse in a way that repeats. The focused comparisons had already shown these gains, so this run adds nothing to the estimate. It doesn't change the full score either.

## What doesn't repeat

* `use-instance-hover.html` is the 46th page. It passes 6 of 6 times among 32 other pages and 8 of 8 alone, and the control never passes it. It times out on both builds if it runs right after `filterable-select-appearance.tentative.html` in the same browser. The pointer action then fails with "invalid argument". This bug is older than these entries and has no fix yet.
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
