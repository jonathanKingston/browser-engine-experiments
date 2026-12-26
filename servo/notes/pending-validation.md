# Pending patch replay — 26 December 2026

All 98 tracked pending patch files at repository commit `c82ea399bd06e7149a651b44f07bbc2883e93da1` are accounted for in the [structured results](../results/pending-validation.json). Each check used its recorded input tree, an independent Git index and `git apply --cached --whitespace=error-all`, then compared the complete output tree with metadata. These are reproducibility checks, not runtime or security passes. Production patches, stage metadata and existing source checkouts were not changed.

| Recorded-input result | Files |
|---|---:|
| Applied and matched the recorded output tree | 50 |
| Applied, but output tree differs from metadata | 9 |
| Could not apply to the recorded input tree | 3 |
| Input tree remains unavailable | 36 |

## Recovered historical inputs

The earlier check had 46 matching outputs and 40 unavailable inputs. Exact historical patch replay recovered four inputs; their patches now reproduce their recorded outputs: `attributenames/servo.patch`, `blocksbelowfloats/servo.patch`, `blocksbesidefloats/servo.patch` and `gridcontentbaseline/taffy.patch`. Original statuses and patch SHA-256 values remain in the result records. Applying to a convenient current tree was never substituted for reproducing the recorded input.

[Recovery provenance](../results/security-review/recovered-base-provenance.json) records the original commits, pinned sources, patch digests and transitions. The block-layout reconstruction explicitly uses its historical active tip despite stale parent metadata; the resulting child input hashes match exactly, without validating that incorrect parent record. A [portable reproducer](../bench/security-review/reproduce_recovered_bases.py) independently recreated all four bases; [reproduction results](../results/security-review/pending-base-reproduction.json) and [inventory checks](../results/security-review/followup-checks.json) preserve that evidence.

A search of 1,552 local Git repositories found none of the original missing trees. Historical reconstruction can recover some of them from versioned patch bytes, even where intermediate metadata is stale. Other historical chains have missing/unrecorded transitions or conflicting patch context; 36 input trees remain unavailable. This is missing validation evidence, not 36 failed patches. Their exact hashes and file names are in the structured results.

The remaining inputs are 34 layout-chain files and two media-chain files, blocked by [four specific historical parent/input gaps](../results/security-review/remaining-input-causes.json). Resolving them requires recovering those source states or deliberately rebasing and re-recording the pending series with fresh paired tests.

## Three application failures explained

The failures remain failures against their recorded metadata. Separate [candidate-chain checks](../results/security-review/pending-candidate-chains.json) establish the following causes:

- `filtercontentbounds` requires the actual output of `svgtreescopes`, including the new filter node field. Its recorded input omits those changes.
- `filterdevicepixels` then requires the actual output of `filtercontentbounds`. Applying both in order succeeds, producing `94a09cd7858e7efd1e24270068cdcb81c13b4f8a` then `74fe84d88b49e7aaa2dc0479884f2895784bd10a`. Neither is the placeholder output recorded in its metadata.
- `tabletext` has a patch preimage matching `selecttext`, not its recorded `navigationcanceling` input. It applies after `selecttext`, producing `b1008d1c28673e9b85847b7c1ea16c86955818e3`, which still differs from its recorded output. This needs an explicit dependency and fresh metadata; the diff itself is usable.

These diagnostic applications are excluded from the 50 matching-output count. Repair the affected pending chains together: preserve the original measured results, regenerate before/after trees from a clean dependency-ordered replay, and rerun the same focused tests before and after each patch. Changing a hash alone cannot validate a measured result.

## Nine output-tree mismatches

All nine currently record identical before and after trees despite nonempty patches. This looks like unfinished metadata; it cannot be treated as a successful replay. The result file preserves expected and actual hashes.

- `servo/pending/adoptedstyleurls/servo.patch`
- `servo/pending/backdropblurscale/webrender.patch`
- `servo/pending/cssimagecanvas/servo.patch`
- `servo/pending/svgtreescopes/servo.patch`
- `servo/pending/lazypseudoanimations/servo.patch`
- `servo/pending/lazypseudoanimations/stylo.patch`
- `servo/pending/scopevisitedancestors/stylo.patch`
- `servo/pending/stylecancelorder/servo.patch`
- `servo/pending/typedsystemfonts/stylo.patch`

## Verified follow-up repairs

The original 50/98 snapshot above remains unchanged. Two later checks establish source reproducibility on their own recorded inputs:

* Commit `9981dfc8b4369820e64b202360d4550402048fd1` repairs stale diff context in `tablepositionedclip` and `positionedcollapsedcells`. Identical replay inputs improve from **32/34 to 34/34 exact outputs** across 30 retained entries. The original missing-input group contributes 33 rebased files; `customreverts` is superseded, and the additional Taffy file was already recovered separately. No old missing input was recovered by this rebase, and no new per-entry browser pass is claimed. [Comparison](../results/security-review/followups/layout/comparison.json), [before](../results/security-review/followups/layout/original-with-inputs.json), and [after](../results/security-review/followups/layout/repaired-rebase.json) retain the exact trees and patch hashes.
* Commit `86494d33` corrects the recorded outputs for the two entries still pending after newer main landed the others: `backdropblurscale` and `cssimagecanvas`. Both reproduce their corrected output trees with unchanged patch bytes. Browser validation is pending. [Replay](../results/security-review/followups/metadata/remaining-replay.json) and [main transition](../results/security-review/followups/metadata/main-transition.json) distinguish these installed candidate repairs from the larger historical metadata experiment.

The [broader saved 47-entry layout batch](../results/security-review/followups/layout/focused-summary.json) has 91 page gains and **four page losses**, with no named assertion regression. Its losses still need cause checks; aggregate improvement does not dismiss them. A later `emptyeditableitems` patch also has an [output-tree mismatch](../results/security-review/followups/layout/extra-batch-mismatch.json). Neither is a fresh runtime result for the repaired 30-entry chain. These limitations remain open while the focused repairs proceed.

## Dashboard treatment

The dashboard reports **50 of 98 trees matched** and lists mismatches, application failures and unavailable inputs separately. It is a dated snapshot tied to the reviewed commit; newer source edits need another replay. It does not change WPT totals, claim that pending patches are safe, or turn candidate-chain applicability into a recorded-tree pass.
