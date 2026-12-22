# Open PR integration

This branch combines the 55 PR heads in [snapshot.json](snapshot.json), including drafts, on `main` commit `55f69c2ef8552582e5b3753fc57801c2f155c52d`. PR #78 had already merged when this snapshot was taken. The original PR branches are unchanged.

Validation is in progress. This branch is **not cleared to merge**.

The comparison baseline is stage `xmlbytes` (849). The integration candidate ends at `querytransition` (969), using Servo `875075355c13ed501ee9018ed0ba992d526addb6` and WPT `c154e12b61df783fb65da501f1b414c4a35db3bb` on Linux x86_64 with the dummy media backend. Both endpoints must use the same environment and test selection.

Imported stages have been renumbered. Their `integration_origin` records the PR and source commit. Existing focused reports retain the original measured parent and component trees in `recorded_sources`; none is a measurement of the combined candidate. `touchactions` and `opaqueorigins` have no imported focused measurement. Historical stage numbers in the PR descriptions and narrative remain historical.

The merge gate requires complete baseline and candidate reports for all six full WPT shards, matching the pinned inventory, followed by inspection and paired reruns of individual lost URL passes, assertion passes, missing assertions, and new errors, timeouts or crashes. A net improvement does not clear regressions. Repository checks, clean source replay and builds are separate prerequisites. Original per-patch validation remains required when an imported patch changes during integration. Validation scope is Servo WPT only, as requested. Blitz changes remain in the merge branch but are outside this merge gate.

Known blockers reported by the incoming PRs include:

| PR | Reported issue |
|---|---|
| [#176](https://github.com/jonathanKingston/browser-engine-experiments/pull/176) | CSS zoom loses 22 pages reproducibly and additional assertions. |
| [#229](https://github.com/jonathanKingston/browser-engine-experiments/pull/229) | The column rewrite loses four pages, overlaps the earlier fragmentation patches, and reports slower column resizes. |
| [#232](https://github.com/jonathanKingston/browser-engine-experiments/pull/232) | Enabling service workers loses one page and two assertions, with additional timeouts. |

The incoming reports above are warnings to investigate in the combined build, not fresh Servo measurements. No WPT expectations or test sources are changed by this integration.


Replay Servo with the normal `scripts/replay_servo.py` entry point. Replay Blitz with `python3 scripts/replay_blitz_integration.py --out .runs/blitz-integration`, which combines `panics` and `followups` while keeping their historical measurements separate.
