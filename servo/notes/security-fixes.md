# Security fixes and validation

The eight reviewed Servo stages are packaged for the frozen repository revision
`b637f7cb` (stage 3110, `verticaltextareascrollbar`). They are not active yet.
Broader mode testing found one regression in nested opener lookup. Its separate
`nestedopenerlookup` correction passes the matched 173-page check with one gain
and no losses. Promotion is held for the corrected full mode matrix, which is
still running. Final ASan and TSan validation also remains pending.

| Finding | Fix | Current evidence and remaining work |
|---|---|---|
| Adopted event handlers bypass CSP | `cspadoption` checks deferred handlers in their current document | 662 → 972 passing custom assertions; candidate preference-off control also passes. The documented compatibility preference preserves the specified timing when disabled. |
| Remote close authority and window lifecycle | `closingwindowgroups` retains pipeline group provenance; `remotecloseauth` checks sandbox permission, origin, familiarity and opener changes centrally | 24 → 26 close cases and 3 → 9 familiarity cases; 16 closure diagnostics and 20 opaque-close repetitions pass. Three live opener identities become stable and a disowned opener becomes null. The separately measured nested-opener correction passes; its full mode matrix remains pending. |
| Process-local shared-memory/Wasm delivery leaks | `processlocaldelivery` gives IPC deliveries ownership and releases abandoned values before engine shutdown | 71 browser behavior checks and six graceful shutdown profiles pass. Historical native/ASan cases improve 5 → 16; exact module and IPC-tree equivalence is recorded. Whole-browser sanitizer validation remains separate. |
| Unbounded text-balancing work | `balancework` bounds work above 1,024 segments with a signed-width greedy search | 35 enabled and 63 feature-off checks pass; 16 relayout controls pass. The 42 preference-enabled WPT pages retain the same eight reference failures. The quality tradeoff and disabling preference are documented. |
| Unbounded Blitz counter representation | `counterbytes` caps representation bytes | Original active-series measurements report 8 → 23 integration cases and unchanged 727 WPT pages. Source recovery and a new independent dependency verification are complete; the original active raw logs and binaries remain on the unavailable external volume. This evidence limitation must remain explicit in the Blitz packet. |

`csphandlerpositions` additionally fixes two pre-existing CSP markup-handler
reporting assertions. `selecttextrestore` repairs the independently reproduced
loss of surrounding text collection after an unboxed select: 27 → 49 select
cases, with 55/56 table controls unchanged. The remaining table failure is
“root query: unboxed whitespace stays excluded under pre”; it predates the patch.

## Source and measurement provenance

Each of the seven stages retains its own actual adjacent measurement on the
previous stage-3054 source, starting at Servo tree `53a65a71`. These are not
relabeled as measurements on the newer source. Each pending entry records the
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

The normal replay preparer accepts the exact stage-3110 checkouts. The normal
landing planner accepts all [eight standalone measured entries](../results/security-integration/nestedopenerlookup/eight-landing-plan.json), including the
new IPC source and the correction’s actual current-source pair. The official private-index format check reports no new rustfmt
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
The same one table control still fails. Its build and Crown checks pass. The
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
replaced with a success claim. The corrected full mode matrix is still running.

The normal landing workflow is prepared to append the eight stages in order,
keeping the seven original comparisons and the correction's new pair; activation
has not run.
The final replay, focused-report rendering and repository checks must then run
against the actual active pins. No security finding is closed merely because
its patch has been copied into a pending directory.

The external worktree was preserved when its volume stopped responding. This
internal review checkout starts from the exact frozen upstream commit and uses
verified source objects and public tool artifacts. Recovery manifests map
original artifact paths to portable archived bytes; unavailable artifacts are
identified explicitly. The unrelated `Stream.jsx`/`stream.jsx` checkout collision
on this case-insensitive filesystem is excluded from all task commits.
