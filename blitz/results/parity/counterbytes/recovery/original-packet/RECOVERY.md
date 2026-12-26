# Counter recovery packet

The active counter patch is byte-identical to the measured original: SHA-256
`fcd354c9c4d355bf9d00491d012cf093a52376cc8afd9ed69b7e2a2ce14200f1`.
Its fixture also matches the frozen original. Source recovery used completed
public tool artifacts and hash-verified public repository patches; no stalled
DockDisk paths were accessed and no engine tests were rerun.

Use `blitz/patches/counterbytes/0001-representation-bytes.patch` and merge the
row in `pending-wiring.patch` into the current pending manifest. Preserve
other pending rows. No optional followup features or replay-script changes
are needed. `recorded-wiring/pending.csv` is the historical manifest only.

The retained active adjacent pair was 8 passing / 15 failing named integration
tests before and 23 passing afterward. Both WPT runs retained 338 passing /
389 failing pages across 727 URLs, with 1129 passing / 271 failing named
assertions and no assertion changes. These are recorded completed results,
not a new recovery-time validation run.

This packet includes exact recovered code, runners and documentation, plus
their recovery provenance. Documentation is preserved from the original and
references raw reports, binaries and dependency inventories that remain on
the inaccessible drive. It is not a complete measurement archive or original
Git commit export. `RECOVERY.json` lists the recovered files and missing bytes.

The finding remains pending integration. Historical optional-followup 26-test
evidence is separate from this active 23-test result. The limit is 64 KiB per
representation; author affixes and aggregate content remain outside the cap.
