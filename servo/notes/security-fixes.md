# Security fixes and validation

The seven Servo stages are 3185 to 3191 of the series (Servo tree `247ddb2d`). They were
written and measured directly on stage 3177, `serializedbodytypes`, before seven other
stages landed below them. The patches are unchanged. The numbers and trees below are
from that first endpoint, where the stages were 3178 to 3184. The final stage is `selecttextrestore`,
Servo tree `823fa512`, with 28 pinned sources. The Blitz `counterbytes` fix is
also included in its normal default replay series after `panics`.

Stage 3192, `popupopener`, was added after five sixths of a full WPT run of the seven. Reusing a named window could
make a popup its own opener, and reading `opener` from a document that was already gone gave null.
Three pages failed, and pass again. The window closing and familiarity checks still pass, 26 of 26
and 9 of 9.

The fresh Servo pair passes all 1,552 candidate custom assertions: 330 gains from
1,222 baseline passes, with no lost pass or missing outcome. Both builds and Crown
checks pass. Native sanitizer validation remains a separate gate; no complete
native-sanitizer result for this final source is claimed here.

| Finding | Active fix | Fresh evidence |
|---|---|---|
| Adopted event handlers bypass CSP | `cspadoption` checks deferred handlers in their current document | 662 → 972 custom assertions; separate candidate preference-off control passes 972/972. The intentional timing difference and disabling preference are documented. |
| Remote close authority and window lifecycle | `closingwindowgroups` retains pipeline group provenance; `remotecloseauth` centralizes sandbox, origin, familiarity and opener policy | Close 25 → 26/26; familiarity 4 → 9/9. All 16 closure observations and 20 opaque-close repetitions complete. Stable live opener identities improve from one to all three; the disowned observation remains separate. |
| Process-local shared-memory/Wasm delivery leaks | `processlocaldelivery` owns IPC deliveries and releases abandoned values before engine shutdown | 71 browser checks and six graceful shutdown profiles pass. Native lifetime/sanitizer evidence is tracked separately from this browser pair. |
| Unbounded text-balancing work | `balancework` bounds work above 1,024 segments | 35 enabled and 63 feature-off assertions pass; 16 relayout controls pass with unchanged style, line and layout signatures. The quality tradeoff and disabling preference are documented. |
| Unbounded Blitz counter representation | `counterbytes` caps representation bytes | Fresh 8 → 23 integration passes; all 727 WPT pages and 1,400 named assertions are unchanged. Normal source replay verifies the exact tested tree and dependency trees. |

`csphandlerpositions` additionally fixes two existing CSP markup-handler reporting
assertions. `selecttextrestore` repairs independently reproduced loss of surrounding
text after an unboxed select: 27 → 49/49 cases. Table controls remain 55/56; the
unchanged failure is “root query: unboxed whitespace stays excluded under pre”.

## Current source and runtime evidence

The [normal activation record](../results/security-integration/current3177/activation/replay.json)
verifies the unchanged first 3,177 stages, all seven appended checkpoints, all
28 final source trees, original focused-report hashes and rendered results.
The new IPC source is pinned at `aba4878996068605aef5f4861c6735394d8bf343`.
The [source reconciliation](../results/security-integration/reconciliation-main3177/README.md)
preserves newer storage-key routing, finite balancing ties and noopener isolation.
It consolidates local/remote opener access into one recorded-group policy and
synchronizes navigation caches without making them an authority. The obsolete
nested-opener guard correction is incorporated into that getter. The complete
retained series passes the official formatter across 28 Rust file changes. The
[final repository suite](../results/security-integration/current3177/activation/repository-tests.json)
runs 513 tests: 511 pass and two are skipped, with no failure or error.

The [fresh core pair](../results/security-integration/current3177/README.md)
retains exact fixtures, raw results, source maps and build/resource identities.
The [candidate Crown record](../results/security-integration/current3177/build/current3177-combined-crown.json)
has exit zero and an exact source postcheck. The [173-page policy pair](../results/security-integration/current3177/policy/README.md)
has exactly two CSP reporting gains and no lost pass or missing name. Existing
shared-buffer errors and timeouts remain. A separate one-page multiprocess
noopener-isolation supplement passes all four assertions on both endpoints;
the same page's four single-process failures are explicitly preserved.

The [full process-mode pair](../results/security-integration/current3177/modes/README.md)
has four 404-page runs per endpoint. Each has 392 OK and 12 PASS pages, plus
3,141 passing and 118 existing failing subtests. No named WPT status changes or
varies. Two cookie failure messages contain different random values only.
The candidate passes all 52 tab checks. The original baseline remains 51/52:
its sole failure is an independently attributed WebDriver `AddrInUse` startup
collision. Separate 12/12 diagnostic repetitions do not replace it or count as
an engine gain. The accepted [current mode batch](../results/multiprocess/batch-selecttextrestore.json)
is saved through the normal dashboard workflow. The
[independent final audit](../results/security-integration/current3177/activation/independent-final-audit.json)
checks all eight full-mode raw reports, four policy runs and 104 tab outcomes;
the [provider audit](../results/security-integration/current3177/activation/provider-closure-audit.json)
verifies the complete internal object closure without changing frozen metadata.

The [Blitz packet](../../blitz/results/parity/counterbytes/ACTIVATION.md) preserves
the fresh complete pair, exact source/dependency replay, individual failures and
raw reports. Its historical recovery limitations remain separately archived.

## Preserved history and tooling

Each retained Servo stage keeps its actual stage-3054 adjacent measurement under
`recorded_sources`; fresh3177 endpoint validation does not relabel those older
pairs. The [frozen3110 activation](../results/security-integration/activation/replay.json)
and [eight original stage/source records](../results/security-integration/activation/frozen3110/stage-records.json)
remain in history. Its full matrix exposed the nested-opener regression; both
that blocked result and the separately measured successful correction remain
under [nestedopenerlookup](../results/security-integration/nestedopenerlookup/).

The restored sanitizer scripts preserve historical snapshots and honor explicit
bindgen compiler/library settings. Their targeted checks and the earlier
129-test tooling suite remain [recorded](../results/security-integration/tooling-tests/targeted.json).
The later [startup cleanup](../results/security-integration/current3177/startup-tooling/README.md)
passes ten ownership probes and five judging controls without changing any of
the 26 tab case bodies or expectations. It is explicitly after measurement;
the frozen runtime helper and original baseline failure are unchanged.

The original external worktree was preserved when its volume stopped responding.
The internal recovery uses verified source objects and public tool artifacts;
portable archives retain original paths and byte hashes. The unrelated
`Stream.jsx`/`stream.jsx` case-collision file is excluded from every task commit.
