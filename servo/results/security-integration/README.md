# Security integration evidence

This directory preserves distinct measurement scopes. The frozen3110 activation
remains historical while `reconciliation-main3177/` records the newer-source
composition and `current3177/` its completed runtime validation and activation:

* `adjacent-3054/`: seven actual adjacent patch measurements on the original
  stage-3054 source. Raw logs, focused conversions and custom results retain
  their original source identities. The first six are indexed by `manifest.json`;
  `selecttextrestore/` contains the seventh conversion and its independent WPT
  and select/table comparisons.
* `current3110/`: fresh baseline versus seven-stage combined validation after
  the clean replay on frozen repository commit `b637f7cb`. `archive.json` maps
  original absolute paths to portable archives and lists every archived member's
  hash. Staged binaries and resource copies are omitted; build/resource hashes
  and source maps remain in the run records. These results do not validate the
  later nested-opener correction.
* `current3110-corrected/` and `nestedopenerlookup/`: corrected endpoint custom,
  lifecycle, select/table, relayout, build/Crown results and the actual eighth
  173-page adjacent comparison. The accepted corrected full mode matrix is preserved under
  `nestedopenerlookup/modes-corrected/`; sanitizer results remain a separate gate.
* `current3177/`: fresh exact newer-main baseline/candidate core checks and
  supplements, both builds, baseline Crown, and the preserved startup-collision
  diagnosis. The normal3184 activation and saved mode batch are linked; native sanitizer
  scope remains separate and earlier evidence is unchanged.
* `recovery/` and `historical-author-packets/`: exact source reconstruction,
  normal landing preflight, provenance and original standalone author packets.
  Historical prose and measurements remain historical; see the current
  [status and limitations](../../notes/security-fixes.md).

Each original measured stage's `recorded_sources` explicitly identifies its original
measurement. A clean replay on a newer source does not transform that old
measurement into a new per-stage runtime result.

The final mode matrix exposed a nested-opener regression in the seven-stage
endpoint. The separate correction passes its adjacent 173-page comparison. The corrected full mode matrix passes, and normal landing activates all eight
stages through 3118. `activation/replay.json` preserves the exact source and
measurement checks. Final sanitizer checks and newer-main reconciliation remain
separate. No entry in this directory alone closes a security finding.
