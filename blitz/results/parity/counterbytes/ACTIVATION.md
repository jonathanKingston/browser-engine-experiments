# Active counter byte bound

The normal default series includes `counterbytes` after `panics` via `../pending.csv`. Full source replay passes at Blitz `4804b274`, Stylo `fd81a01d` and Taffy `d3dfe786`; `activation-replay.json` records all source retrieval and input hashes. The replay uses unchanged application and checkpoint checks, with locked-checksum cached crate retrieval. It does not rerun browser tests.

The fresh complete pair in `summary.json` supplies the runtime evidence: 8 → 23 integration passes and unchanged 727 WPT pages / 1,400 named assertions. Existing WPT failures remain. `artifacts.json` verifies the original fresh packet; activation files are additional records. The original historical packet remains under `recovery/original-packet/`, and pre-fresh recovered metadata is preserved in `recovery/pre-fresh-current.tar.gz`. Historical raw-file limitations do not apply to this separate fresh packet.

This activates the patch on the recorded Blitz baseline in the local review branch. It does not claim a newer-main composition, sanitizer validation, or a merged change.
