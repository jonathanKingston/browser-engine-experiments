# Security fixes and validation

The completed eight-stage Servo integration is preserved at frozen stage 3118
(`afd63dc8`) with its exact replay and runtime evidence. This branch reconciles
that work onto newer main revision `9c16cf3f` (stage 3177, `serializedbodytypes`).
Seven retained stages are pending on this newer source; the nested-opener
correction is incorporated into the unified authorization patch. The resulting
source is `823fa512`. Fresh runtime validation and Crown are complete; normal activation follows
the reviewed evidence. Final ASan/TSan checks remain separate gates. The table below describes the completed earlier integration;
newer-source results are recorded separately as they finish.

| Finding | Fix | Current evidence and remaining work |
|---|---|---|
| Adopted event handlers bypass CSP | `cspadoption` checks deferred handlers in their current document | 662 → 972 passing custom assertions; candidate preference-off control also passes. The documented compatibility preference preserves the specified timing when disabled. |
| Remote close authority and window lifecycle | `closingwindowgroups` retains pipeline group provenance; `remotecloseauth` checks sandbox permission, origin, familiarity and opener changes centrally | 24 → 26 close cases and 3 → 9 familiarity cases; 16 closure diagnostics and 20 opaque-close repetitions pass. Three live opener identities become stable and a disowned opener becomes null. The separately measured nested-opener correction and its full mode matrix pass. |
| Process-local shared-memory/Wasm delivery leaks | `processlocaldelivery` gives IPC deliveries ownership and releases abandoned values before engine shutdown | 71 browser behavior checks and six graceful shutdown profiles pass. Historical native/ASan cases improve 5 → 16; exact module and IPC-tree equivalence is recorded. Whole-browser sanitizer validation remains separate. |
| Unbounded text-balancing work | `balancework` bounds work above 1,024 segments with a signed-width greedy search | 35 enabled and 63 feature-off checks pass; 16 relayout controls pass. The 42 preference-enabled WPT pages retain the same eight reference failures. The quality tradeoff and disabling preference are documented. |
| Unbounded Blitz counter representation | `counterbytes` caps representation bytes | A fresh complete pair passes 23 integration cases (8 before); all 727 WPT pages and 1,400 assertions are unchanged. Normal default replay activates the exact tested tree after `panics`; [evidence and historical scope](../../blitz/results/parity/counterbytes/ACTIVATION.md) remain separate. |

`csphandlerpositions` additionally fixes two pre-existing CSP markup-handler
reporting assertions. `selecttextrestore` repairs the independently reproduced
loss of surrounding text collection after an unboxed select: 27 → 49 select
cases, with 55/56 table controls unchanged. The remaining table failure is
“root query: unboxed whitespace stays excluded under pre”; it predates the patch.

## Source and measurement provenance

Each of the seven stages retains its own actual adjacent measurement on the
previous stage-3054 source, starting at Servo tree `53a65a71`. These are not
relabeled as measurements on the newer source. Each retained stage records the
old full source maps under `recorded_sources`, while its patch and current
`before`/`trees` maps describe the clean replay on stage 3110. The resulting
seven-stage Servo tree is `0e7d2054` with 28 pinned source trees, including
ipc-channel `aba4878996068605aef5f4861c6735394d8bf343`.

The [individual evidence packets](../results/security-integration/adjacent-3054/manifest.json),
[seventh comparison](../results/security-integration/adjacent-3054/selecttextrestore/wpt.json),
[exact source reconstruction](../results/security-integration/recovery/seven-stage-proof.json),
and [normal landing plan](../results/security-integration/recovery/landing-plan.json)
keep those boundaries reviewable. All seven source changes retain their original
contents and source notices. Rebased patches change only the context required by
later upstream work; source identity checks and an independent overlap review
found no upstream fix that could be dropped.

The normal landing workflow applied all [eight standalone measured entries](../results/security-integration/nestedopenerlookup/eight-landing-plan.json), including the
new IPC source and the correction’s actual current-source pair. Its
[activation record](../results/security-integration/activation/replay.json)
verifies the unchanged first 3,110 stages, exact final trees, focused hashes and
rendered report. All 73 post-activation metadata tests pass, and the
[validated mode batch](../results/multiprocess/batch-nestedopenerlookup.json)
is saved through the normal dashboard workflow. An initial attempt rolled back when recovered upstream
comparison objects were missing; the retry passed after those objects were
materialized in the isolated workspace. The official private-index format check reports no new rustfmt
changes across 27 Servo and five IPC Rust file changes in the first seven stages,
plus one Servo file in the correction. These are source checks,
not runtime outcomes.

The restored sanitizer scripts preserve earlier snapshots when source or WPT
pins change and honor explicit bindgen compiler/library settings. The targeted
landing, replay, parity and sanitizer tooling suite passes all 129 tests; the
recovered close and relayout harness suites pass all 12 checks. Their
[records](../results/security-integration/tooling-tests/targeted.json) preserve
the initial loopback sandbox refusal and the successful authorized retries.

Fresh stage-3110 baseline and seven-stage candidate builds, custom checks,
172 policy WPT pages, 42 preference-enabled balance WPT pages, select/table
controls, relayout checks and Crown are recorded separately in the
[combined review](../results/security-integration/current3110/combinedacceptance.json).
The 172-page comparison gains only the two CSP reporting assertions; there are
no lost passes or new errors in that selection. Eight matched custom suites
have no lost cases. Setup failures before browser launch remain separate from
engine outcomes. ASan, TSan and the full mode matrix are independent gates.

The [corrected endpoint review](../results/security-integration/current3110-corrected/correctedacceptance.json)
retains all 1,552 matched custom assertions, the 16 closure cases, 20 opaque-close
repetitions, four identity observations, 49 select cases and 16 relayout cases.
The same one table control still fails. Its [build](../results/security-integration/current3110-corrected/build/current3110-corrected-build.json) and
[corrected-source Crown check](../results/security-integration/current3110-corrected/build/current3110-corrected-crown.json) pass. The
separate [preference-off supplement](../results/security-integration/current3110-corrected/current3110-corrected-csp-disabled-review.json)
passes all 972 assertions, unchanged from the seven-stage candidate.

## Nested opener regression and promotion

The full 404-page matrix found a persistent candidate-only failure in
`embedded-opener-remove-frame.html`: a nested frame lost its opener after its
embedding frame was removed. The centralized opener getter still rejected all
non-top-level contexts. `nestedopenerlookup` removes that obsolete getter guard
while preserving recorded-group checks; auxiliary familiarity policy is
unchanged. Its source endpoint is `afd63dc8`. The actual adjacent
[173-page comparison](../results/security-integration/nestedopenerlookup/focused-173/packet.json)
changes only the nested-opener assertion from FAIL to PASS; the other 1,768 named
assertions are unchanged. Existing failures and timeouts remain recorded. The
completed seven-stage mode results remain evidence of the regression and are not
replaced with a success claim. The
[corrected full mode packet](../results/security-integration/nestedopenerlookup/modes-corrected/packet.json)
has four runs of 404 pages, each with 3,141 passing and 118 existing failing
subtests; all pages finish as OK or PASS. All 52 tab checks pass. The corrected
endpoint has no persistent mainline loss or varying candidate result. Two
intermittent baseline clipboard assertions remain recorded separately.

The normal landing workflow appended the eight stages in order, preserving the
seven original comparisons and the correction's current-source pair. That completed composition ended at stage 3118, `nestedopenerlookup`.
Its source, focused records and stage metadata are preserved under
[frozen3110](../results/security-integration/activation/frozen3110/stage-records.json).

## Newer main reconciliation

The [source review](../results/security-integration/reconciliation-main3177/README.md)
retains the newer balancing tie rule and storage-key broadcast routing. It
consolidates remote and local opener access into one recorded-group policy,
keeps navigation opener caches synchronized, and preserves noopener isolation.
The old separate nested-opener stage becomes redundant in that getter; its
measurement and source remain archived. The seven retained patches pass the
official formatter across 28 Rust file changes. Full source object closure and
normal landing planning are verified. The fresh [3177 core pair](../results/security-integration/current3177/README.md)
passes all 1,552 candidate custom assertions (1,222 before), with no lost pass or
missing case. Select improves 27 → 49; table remains 55/56; closure/race/identity
and relayout checks complete. Both builds and Crown checks pass. The [full-mode pair](../results/security-integration/current3177/modes/README.md)
has no changed WPT status and the candidate passes all 52 tab checks; the baseline
startup collision remains separately classified. The [173-page policy comparison](../results/security-integration/current3177/policy/README.md)
has exactly two CSP reporting gains, and the one-page multiprocess isolation
supplement passes four assertions on both endpoints. Native sanitizer gates
remain separate. Earlier
3054/3110 comparisons remain explicitly historical in `recorded_sources`.

The external worktree was preserved when its volume stopped responding. This
internal review checkout starts from the exact frozen upstream commit and uses
verified source objects and public tool artifacts. Recovery manifests map
original artifact paths to portable archived bytes; unavailable artifacts are
identified explicitly. The unrelated `Stream.jsx`/`stream.jsx` checkout collision
on this case-insensitive filesystem is excluded from all task commits.
