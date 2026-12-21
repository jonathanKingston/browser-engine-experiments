# CSS anchor positioning

Blitz passed **26,819 of 68,026** reported URLs. The [full run](../progress.md) gained 306 URLs and lost none. Of the gains, 283 pass in both Chrome and Safari, 304 pass in at least one of Chrome, Safari and Firefox, and two have no stable-browser pass. There were 3,113 timeouts, 2,119 skips and no crashes.

## Anchor positioning

The rows below are overlapping subsets of `css/css-anchor-position/` on the [same revision](../README.md).

| URLs | Count | Before | After | Ladybird |
|---|---:|---:|---:|---:|
| All reported | 564 | 80 (14.18%) | 377 (66.84%) | 388 (68.79%) |
| Chrome and Safari | 487 | 76 (15.61%) | 353 (72.48%) | 370 (75.98%) |
| Chrome, Safari and Firefox | 434 | 69 (15.90%) | 327 (75.35%) | 359 (82.72%) |
| Any stable browser | 556 | 80 (14.39%) | 375 (67.45%) | 387 (69.60%) |

The 11-URL gap includes 84 passes unique to Ladybird and 73 unique to Blitz in this pair. Outside this directory, four scroll anchoring tests, two alignment tests and one each in containment, overflow and CSS values also began passing.

## Why keep these patches

The [manifest](stages.csv) interleaves the [Blitz series](../../../patches/positioning/), [Stylo changes](../../../../stylo/patches/) and [Taffy changes](../../../../taffy/patches/). The library overrides are local to the experiment. Drop each override when the pinned dependency offers the same behavior and the focused results still hold.

* Blitz 1 adapts [Phoenix’s top-layer work](https://github.com/DioxusLabs/blitz/pull/1998) to the pinned viewport and hit-testing APIs. Keep DOM ancestry for styling while laying out and painting open popovers separately. Patch 3 uses the opening control as an implicit anchor. These steps support button activation in the engine. Script APIs need separate work.
* Blitz 2 and 4–6 resolve named anchors, lengths, percentages, constraints and scoped names. Index names on style changes and remove entries on detach. Resolve geometry after normal flow, using layout order and containing blocks to reject unavailable anchors. Stylo 6 and 7 let the adapter use the existing math tree and scoped names without serializing CSS.
* Blitz 7–11 and Taffy 2–5 implement position areas, centering, writing modes, named fallback rules, flips and option ordering. Use Stylo’s rule resolver. Taffy measures alternatives before laying out the selected box. Check the unclamped margin box, stop on the first fit in normal order and bound retries at 16 fallback options. See [position fallback](https://drafts.csswg.org/css-anchor-position-1/#fallback).
* Blitz 12–17 and Taffy 6–8 track scroll dependencies, clipping, conditional visibility, the last successful option and the containing block used to check overflow. A forced layout during a script does not commit a new fallback for later frames. Hidden positioned boxes are excluded from both paint and hit testing.
* Blitz 18–21 use the paint transform in CSS pixels, include scrollable containing blocks and expose the resolved insets to CSSOM. A changed transform on a tracked anchor or ancestor invalidates its layout path. Taffy 9 includes the last in-flow bottom margin in [scrollable overflow](https://drafts.csswg.org/css-overflow-3/#scrollable). Stylo 8 reports the transformed geometry in the local build’s named feature query.

Remaining gaps include fragmented and multicolumn anchors, shadow trees, sticky positioning, animated transforms and 3D projection. The geometry code handles affine transforms and rectangular clips. Clip paths can require a different visibility calculation.

## Checks and individual changes

The [focused comparisons](changes.csv) use the same URL list before and after each step. Two temporary passes in the `position-area-overflow-icb-006` pair disappeared when viewport overflow handling changed. Both failed before the batch. They use `safe normal`, which Stylo drops. The last block-margin change recovered the outstanding scroll fallback case.

An initial full run gained 304 URLs and lost one. The geometry followed transforms but the feature query still returned false. After fixing transform invalidation and the query, we repeated 1,047 anchor and conditional tests and then the whole run.

The final gain includes 161 harness URLs and 145 [reference tests](images.csv). Every new visual match was pixel-identical. Four reference images also changed, and ten visibility tests matched an empty reference. A matching pair alone cannot establish that every detail rendered correctly.

There were 11,248 failing assertions that became passes. Six previously passing names disappeared from the [comparison](../losses.csv). The four checks in `scrollable-containing-block-dynamic.html` now include the actual anchor name. The two named-feature checks in `at-supports-named-feature-001.html` now say “should be true”. Both URLs still pass with unchanged assertion counts.

The locked Blitz workspace passed 1,004 tests with three ignored. Formatting, Clippy, rustdoc and the 184 Taffy library tests passed. Ten alternating pairs on the [same 300 unrelated URLs](../canvaspaths/timing.txt.gz) had median wall times of 3.21 s before and 3.24 s after. All statuses matched. A second check created 40 scripted documents per run in ten alternating pairs. The median time per document went from 26.77 to 27.56 ms. These short, local measurements include run-to-run variation.

## Reproduce

Use the [coverage caches](../../coverage/README.md) and a fresh output directory.

```sh
python3 scripts/replay_parity.py --out .runs/positioning --through positioning --focused --full
python3 scripts/parity.py --check
python3 -m unittest discover -s tests
```
