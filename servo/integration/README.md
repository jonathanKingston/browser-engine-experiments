# Open PR integration

This branch combines the 52 open PR heads in [snapshot.json](snapshot.json) on frozen `main` commit `7329cfdb2813e205107695fc82f3e3758c0e3a02`. The user requested one refresh after main and several PRs changed during preparation, then a frozen test batch. The [initial 55-PR snapshot](snapshot-initial.json) and its commits remain in the branch history. The original PR branches are unchanged.

Both Servo builds succeed. All 974 stages replay, the original 92 repository checks passed, and all 56 Servo checks pass after the focus and column-constructor API integration fixes. Formatting and saved-result checks also pass.

The fresh three-page smoke comparison loses **3 page passes and 35 assertion passes**. The baseline passes all three pages and 153 assertions; the candidate passes none of the three pages completely. The affected pages are `css/css-viewport/zoom/computed-initial.html`, `css/css-sizing/button-min-width.html`, and `css/cssom-view/client-props-zoom.html`. See the [summary and build identities](smoke-summary.json), [paired outcomes](smoke.json.gz), and raw [baseline](smoke-baseline-wptreport.json.gz) / [candidate](smoke-candidate-wptreport.json.gz) reports.

The initial full comparison and paired loss rerun are complete. Each endpoint covered the exact **128,648-URL** pinned inventory across six shards, with matching platform metadata and no missing or duplicate URLs.

| Initial full comparison | Baseline `textcount` | Candidate `columnedges` |
|---|---:|---:|
| Complete URL passes | 101,152 | 103,024 |

The candidate gains **1,975** complete URL passes and loses **103**, plus **332** assertion passes. There are also **1,065** changed outcomes entering errors, timeouts, crashes, not-run or precondition failures, and **97** missing assertion identities. These categories overlap and need individual review.

A matched rerun of all **347** selected URLs loses **81** page passes and **249** assertion passes. It reproduces **324** original loss rows, adds **6** loss rows, and does not reproduce **111** original rows. Non-reproduction alone does not clear an original loss. The rerun has **983** severe changes and **68** missing assertion identities.

The [full summary and identities](initial/full-summary.json), [full normalized pair](initial/full-pair.json.gz), [raw selected full results](initial/full-raw-losses.json.gz), [full loss list](initial/full-losses.csv), [repeat summary](initial/repeat-summary.json), and [per-URL review list](initial/loss-review.json) preserve this initial comparison. The raw repeat reports and complete changed rows are in the same directory. They measure source commit `69a74409587a453a0841c23ccadc535e940ad764`, before regression repairs.

Regression repairs are in progress. This branch is **blocked from merging** until the losses are resolved and the repaired build and eventual merge base are validated. The initial results remain unchanged when later repair measurements are added.

The comparison baseline is stage `textcount` (855). The integration candidate ends at `columnedges` (974), using Servo `875075355c13ed501ee9018ed0ba992d526addb6` and WPT `c154e12b61df783fb65da501f1b414c4a35db3bb` on Linux x86_64 with the dummy media backend. Both endpoints must use the same environment and test selection.

Imported stages have been renumbered. Their `integration_origin` records the PR and source commit. Existing focused reports retain the original measured parent and component trees in `recorded_sources`; none is a measurement of the combined candidate. `touchactions`, `opaqueorigins` and the `columnrefresh` integration delta have no imported focused measurement. Historical stage numbers in the PR descriptions and narrative remain historical.

The merge gate requires complete baseline and candidate reports for all six full WPT shards, matching the pinned inventory, followed by inspection and paired reruns of individual lost URL passes, assertion passes, missing assertions, and new errors, timeouts or crashes. A net improvement does not clear regressions. Repository checks, clean source replay and builds are separate prerequisites. Original per-patch validation remains required when an imported patch changes during integration. Validation scope is Servo WPT only, as requested. Blitz changes remain in the merge branch but are outside this merge gate.

Known blockers reported by the incoming PRs include:

| PR | Reported issue |
|---|---|
| [#176](https://github.com/jonathanKingston/browser-engine-experiments/pull/176) | CSS zoom loses 22 pages reproducibly and additional assertions. |
| [#229](https://github.com/jonathanKingston/browser-engine-experiments/pull/229) | The original column rewrite lost four pages. The refreshed PR reports recovering all four; the fresh combined full run must verify that. Its original resize benchmark was slower. |
| [#232](https://github.com/jonathanKingston/browser-engine-experiments/pull/232) | Enabling service workers loses one page and two assertions, with additional timeouts. |

The incoming reports above are warnings to investigate in the combined build, not fresh Servo measurements. No WPT expectations or test sources are changed by this integration.


Replay Servo with the normal `scripts/replay_servo.py` entry point. Replay Blitz with `python3 scripts/replay_blitz_integration.py --out .runs/blitz-integration`, which combines `panics` and `followups` while keeping their historical measurements separate.
