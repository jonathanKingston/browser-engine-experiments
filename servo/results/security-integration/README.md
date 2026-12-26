# Security integration evidence

This directory preserves three distinct scopes:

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
* `recovery/` and `historical-author-packets/`: exact source reconstruction,
  normal landing preflight, provenance and original standalone author packets.
  Historical prose and measurements remain historical; see the current
  [status and limitations](../../notes/security-fixes.md).

Each pending stage's `recorded_sources` explicitly identifies its original
measurement. A clean replay on a newer source does not transform that old
measurement into a new per-stage runtime result.

The final mode matrix exposed a nested-opener regression in the seven-stage
endpoint. Promotion is blocked until the separate correction and final gates
complete. No entry in this directory alone closes a security finding.
