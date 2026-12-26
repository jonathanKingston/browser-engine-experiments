# Standalone bounded-balancing validation

The signed-width `balancework` candidate builds and passes the focused paired
checks against the reviewed main tree. It remains an **unlanded pending patch**;
review finding `review-20261226-4` stays open in the active dashboard. These are
standalone results on the historical reviewed stage, not newer-main integration
or combined-security-patch results.

| Provenance | Baseline | Candidate |
|---|---|---|
| Servo tree | `56ea2576f83b542ecae75f4b8aab4e14d5bffbc4` | `b5313fdb7f3bd4366191dea0ae2dfda1cd966e15` |
| Binary SHA-256 | `1dc14befb33719a43fcc3f8d8fb4b98c635dd1fcb8c650657b9aa65bb42dc20c` | `4b8f43dc142ee3296254110f8572f9739a770f15954855448fc059e912612d89` |

The repository baseline is `c82ea399bd06e7149a651b44f07bbc2883e93da1`, through
stage `unchangedtransitions`. All 26 build source trees match the before/after
maps in the pending entry. The candidate release build used Rust 1.99.1,
dummy media and RTC, offline locked dependencies, and the same optimization
settings as the immutable baseline build. Its post-build source verification
passes. [Build record](build.json), [build log](build.log.gz), and
[baseline build record](baseline-build.json) retain the details. The build's
start timestamp includes time waiting for the shared lock; compilation took
3m 37s. Two earlier environment failures (sandbox cache access, then Python path
selection) produced no candidate runtime evidence.

| Check | Baseline | Signed-width candidate |
|---|---:|---:|
| Mutation versus fresh layout | 31/31 | 31/31 |
| Feature-off control | 31/31 | 31/31 |
| Frozen relayout corpus | 16/16 | 16/16 |
| WPT pages | 6 OK, 28 PASS, 8 FAIL | 6 OK, 28 PASS, 8 FAIL |
| WPT named subtests | 32 PASS | 32 PASS |

Every enabled run explicitly sets `layout_css_text_wrap_style_enabled=true`.
The feature-off pair explicitly sets it false; support disappears and geometry
is identical between builds. All 31 integration cases preserve observed line
counts. Seven choose different breaks: five permute equal line-end positions,
while the first-line and nested-cloned-edge fixtures have more even observed
line ends. [Geometry review](geometry-review.json) explains that diagnostic
metric and its limits. Full geometry is preserved in the compressed integration
records; [artifact hashes](artifact-hashes.json) pin the raw results and exact
fixture. The same frozen 16 pages and seeds use the unchanged
`scripts/servo_fuzz.py --relayout` oracle. Missing/duplicate executions and any
non-OK outcome make the adapter fail; four isolated adapter tests pass.

The WPT pair uses pin `c154e12b61df783fb65da501f1b414c4a35db3bb`, two workers,
empty expectations, single-process Servo and the repository runner. Its small
adapter enables the preference in the stage's own prefs file and holds the
shared WPT port lock. The official reports retain the common base-stage label;
the verified binary hashes identify variants. Of 43 requested files, 42 are
automated pages; `text-wrap-balance-with-svg-001.html` is classified as `visual`
by the pinned manifest and is not counted as run or passed.

The eight failures are individually unchanged, including their reftest image
hashes/messages: `text-wrap-balance-float-001` through `-005`, and
`text-wrap-balance-line-clamp-007`, `-010`, `-011`. The floats are excluded by
the existing balancer eligibility checks. The three clamp pages exercise
paragraph boundaries/ellipsis or lines before a balanced paragraph. This
patch does not change their outcomes or attribute them to itself. No page or
named-subtest status changes, new crashes, timeouts or harness errors occur in
the completed pair. [Full comparison](wpt-comparison.json) keeps every outcome;
official reports and raw logs are retained unchanged. An earlier wrapper
startup attempt did not run tests and is excluded from these claims.

The earlier review draft (`08823f0f…`, binary `5c243b3b…`) is separate evidence.
It passes all 31 mutation/fresh comparisons but fails the three new negative
hanging-indent quality assertions. The signed-width candidate passes them.
[Its raw result](integration-original-draft.json.gz) is retained rather than
silently treating the old draft's passes as acceptance of this patch.

The component harness passes 65 cases and five bounded scaling pairs. At
16,000 segments, visits fall from 87,070,401 to 236,494 with two lines retained.
These are operation counts, not a browser timing claim. It also records a
synthetic cloned-edge case where the bounded search misses an improvement that
the exact optimizer finds. That quality limitation remains documented under
the disabling preference in `specification-differences.md`; this is not full
CSS conformance or sanitizer validation. The older draft's wall-time results
are not reused as measurements of the signed-width candidate.

The pending metadata, exact predecessor maps and focused report hash validate
with the normal repository loader. Its measured WPT delta is zero URLs and
zero subtests, and seven pending-result unit tests pass. The next action is
review/integration onto newer main, followed by the integration owner's exact
source/build checks. No standalone validation blocker remains.
