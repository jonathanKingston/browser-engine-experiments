# WebDriver input sources

Reusing a mouse ID for keyboard input could stop the WebDriver dispatcher. The corrected macOS build returns HTTP 400 with `invalid argument`. The original mouse remains usable and the ID accepts key actions after Release Actions. A native Rust test covers all 36 combinations of source and action types, including the three pointer subtypes.

The 325-page Mac arm64 comparison after `webcodecsaudiodecoder` rose from 108 to 109 passes. Releasing actions in a same-origin iframe passed. Two assertions gained a pass and none lost one. Neither build crashed. The page comparison used the pinned WPT checkout and the dummy media backend.

Both apparent gains varied. In five [isolated iframe pairs](../results/batches/webcodecsaudiodecoder-actionsource-release-1.json.gz), the page passed on both builds every time. The test that closes a browsing context on pointer down passed with a pointer up on the second build. In three isolated pairs, both builds consistently passed without the pointer up and failed with it. See [round one](../results/batches/webcodecsaudiodecoder-actionsource-pointer-1.json.gz), [round two](../results/batches/webcodecsaudiodecoder-actionsource-pointer-2.json.gz) and [round three](../results/batches/webcodecsaudiodecoder-actionsource-pointer-3.json.gz).

In a [broader comparison](../results/batches/webcodecsaudiodecoder-actionsource-broad.json.gz), 1,805 of 3,185 pages passed before the patch and 1,804 after it. Both builds had 59 timeouts, eight errors and the same one crash. The same-origin release page changed in the opposite direction from the 325-page run. The pointer-down assertions swapped outcomes, and a same-origin perform-actions assertion gained a pass. Two assertions gained passes and two lost them. Both losses passed on both builds in the isolated controls above. Neither run establishes a stable change in page count.

## Earlier comparisons

The [previous Mac pair](../results/batches/wdcaret-actionsource.json.gz) compared 3,185 pages after the editing selection correction and before WebCodecs. Both builds passed 1,805 pages and recorded a crash on the anchor download test. Across the [series from stage 846](../results/batches/mapcontext-actionsource.json.gz), passes rose from 1,685 to 1,805 with no lost pages or new crashes. Both Firefox and Safari pass 83 of the gains, and at least one passes 107. Six old media-query assertion names disappeared when the test switched branches with color support. The [six earlier pointer pairs](../results/batches/wdcaret-actionsource-repeat.json.gz) used that same earlier base.

The [original Linux and Mac comparisons](https://github.com/jonathanKingston/browser-engine-experiments/tree/3b49ca3e7a5a875300ba59364cc9288000e09a09/servo) preceded the editing correction. On that revision, Linux kept all 325 page and assertion outcomes and gained 119 pages over stage 846. Focused comparisons leave the full score unchanged.
