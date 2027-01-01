# Current main stage 3177: paired core evidence

This is a fresh pair on frozen repository revision `9c16cf3f`: baseline Servo
`63710f3c` versus the seven-stage candidate `823fa512`. It is separate from the
stage3054 adjacent pairs and the completed frozen3110 integration.

| Check | Baseline | Candidate |
|---|---:|---:|
| Eight matched custom suites | 1,222 / 1,552 | 1,552 / 1,552 |
| Remote close | 25 / 26 | 26 / 26 |
| Familiarity | 4 / 9 | 9 / 9 |
| Select restoration | 27 / 49 | 49 / 49 |
| Table controls | 55 / 56 | 55 / 56 |
| Relayout controls | 16 / 16 | 16 / 16 |
| Closure observations / opaque-close repetitions | 16 / 20 complete | 16 / 20 complete |
| Stable live opener identities | 1 / 3 | 3 / 3 |

The [named review](pair-review.json) records all 330 custom gains, no lost passes
or missing outcomes, the four identity observations, and the unchanged table
failure: “root query: unboxed whitespace stays excluded under pre”. The separate
candidate-only CSP preference-off run passes 972 assertions; it is not a matched
baseline pair. Relayout signatures, style and line observations are unchanged.

The [baseline build](build/current3177-build.json),
[candidate build](build/current3177-combined-build.json), and
[baseline Crown check](build/current3177-crown.json) completed with exit zero and
exact source postchecks. The [candidate Crown check](build/current3177-combined-crown.json) also completed
with exit zero and exact source postchecks. Its [append-only proof](candidate-crown-proof.json)
leaves the earlier waiting snapshot unchanged. The [full mode pair](modes/README.md)
and [173-page policy / one-page isolation pair](policy/README.md) now complete
this runtime scope. Native sanitizer checks remain separate. The original
[packaging-time status](gates-at-core-packaging.json) remains historically scoped.

The original full-mode baseline tab result remains 51/52. Its sole failure was
classified from the retained original log as a WebDriver `AddrInUse` startup
collision. The [classification](baseline-startup-classification.json) and
[orphan observation](baseline-orphan-process-observation.json) preserve that
failure and the separate 12/12 bounded same-case/control repetitions. These
repetitions do not rewrite the original result.

`core-evidence.tar.gz` contains 549 byte-verified files: exact drivers and primary
fixtures, custom/lifecycle/select/relayout outputs and logs, endpoint plans,
setup-only failures, and startup diagnostics. [archive.json](archive.json) maps
every member to its original path and SHA-256. The original absolute paths inside
records are retained for provenance. Staged binaries/resources and the duplicate
WPT manifest are omitted; their recorded identities remain. Each archive member
and its source file was rehashed after packaging. No active pin changed.

The [normal activation](activation/replay.json) appends the seven reviewed stages
as 3178–3184 and verifies the exact 28-source endpoint. The [final repository
suite](activation/repository-tests.json) has 511 passes and two skips, with no
failures. The [saved mode batch](../../multiprocess/batch-selecttextrestore.json)
is imported through the normal dashboard workflow. Native sanitizer scope
remains separate.
