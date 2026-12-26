# Recovered focused lifecycle source packet

`closingwindowgroups.patch` is byte-identical to the frozen original: SHA-256
`8479855f6b5986418e4a851e3a9222320fcf9e4dd84c4f601bc76d6ad6a2e1b3`.
It changes only constellation.rs, pipeline.rs and windowproxy.rs.

Two independent internal recoveries agree: public printed patch spans with a
matching overlap, and replay of the original public source edits against the
exact historical base. `handoff.json` lists hashes, provenance and both clean
application trees. These are source checks, not repeated engine validations.

Import the patch as `servo/bench/close-lifecycle/closingwindowgroups.patch`.
`notes-recovery/close-lifecycle.md` belongs at `servo/notes/close-lifecycle.md`;
the three JSON files belong under `servo/results/close-lifecycle/`. Preserve
their historical pending-validation statements alongside newer results.
The notes were reconstructed from public records and have no separately
attested historical byte hashes. Patch bytes and source trees do.

`patch-artifacts/` preserves the public-output reconstruction. The other
provenance records document the independent source replay; its private
`replay/` Git store uses only an internal recovered object provider. No
DockDisk paths were opened, no private reasoning was exported, no engine
build/test ran, and the recovered integration repository was not modified.
