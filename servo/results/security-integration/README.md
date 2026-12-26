# Security integration evidence

This directory preserves distinct measurement scopes:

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
  173-page adjacent comparison. The corrected full mode matrix and sanitizer
  results remain separate gates.
* `recovery/` and `historical-author-packets/`: exact source reconstruction,
  normal landing preflight, provenance and original standalone author packets.
  Historical prose and measurements remain historical; see the current
  [status and limitations](../../notes/security-fixes.md).

Each pending stage's `recorded_sources` explicitly identifies its original
measurement. A clean replay on a newer source does not transform that old
measurement into a new per-stage runtime result.

The final mode matrix exposed a nested-opener regression in the seven-stage
endpoint. The separate correction passes its adjacent 173-page comparison. Promotion is
held while the corrected full mode matrix runs; final sanitizer checks remain
separate. No entry in this directory alone closes a security finding.
