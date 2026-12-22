# WebDriver input sources at stage 882

Reusing a mouse ID for keyboard input could stop the WebDriver dispatcher. The corrected macOS build rejects the request with HTTP 400 and `invalid argument`. The mouse remains usable, and the same ID accepts key actions after release. A native Rust test covers all 36 combinations of source and action types, including the three pointer subtypes.

After the editing selection correction in stage 881, the [325-page Mac pair](../results/focused/actionsource.json.gz) rose from 108 to 109 passes. Releasing actions in a same-origin iframe passed. Closing the context on pointer down gained the variant without a pointer up and lost the variant with one. In [six isolated pairs](../results/batches/wdcaret-actionsource-repeat.json.gz), both builds consistently passed the former and failed the latter. Each of the six reports records both sides.

The [3,185-page pair](../results/batches/wdcaret-actionsource.json.gz) kept all 1,805 page passes and gained one pointer assertion. The anchor download test crashed on both sides. Across the [series from stage 846](../results/batches/mapcontext-actionsource.json.gz), passes rose from 1,685 to 1,805 with no lost pages or new crashes. Both Firefox and Safari pass 83 of the gains, and at least one passes 107. Six old media-query assertion names disappeared when the test switched branches with color support.

The [earlier Linux and Mac measurements](https://github.com/jonathanKingston/browser-engine-experiments/tree/3b49ca3e7a5a875300ba59364cc9288000e09a09/servo) preceded the editing correction. On that revision, Linux kept all 325 page and assertion outcomes and gained 119 pages over stage 846. Focused comparisons leave the full score unchanged.
