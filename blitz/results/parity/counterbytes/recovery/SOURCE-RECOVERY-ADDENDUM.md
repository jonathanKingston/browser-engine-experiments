# Counter source recovery addendum

Fresh source-only replay of the public b637 series reproduces Blitz
`a64656b7069d7145af8f53fd4f54a2bb93d12b78`, Stylo overlay
`fd81a01dc3cfe989119789628e4f1dfa24c39cbe` and Taffy overlay
`d3dfe786c4bfdc987f84bfff21893d998a435b2b`. The unchanged active patch then
produces exact test-only `fbe0e9be84deb4301bebf69c98d1a927353c47d7`,
production `45a24ba33df90bcbdcda494f32379f7287539f5d`, and tested candidate
`4804b27416a867c544d0bab35a6cbc9d80fe770e`. Every tracked baseline and
candidate file was checked against its Git object.

The original replay functions are unchanged. Source retrieval used two cached
crate archives checked against the pinned Cargo.lock, instead of cargo metadata.
Complete Stylo328 and Taffy68 file inventories were verified against those
archives plus their exact tracked overlays; neither overlay is mistaken for a
complete crate. `dependency-files.recovered.json` is a new verification artifact,
not recovered bytes of the historical measured inventory.

`counterbytes-urls.txt` contains the exact727 published URLs. The archived public
selection equals the unchanged active runner filter of the pinned review corpus:
443 counter-style,260 list and24 CSS2 generated-counter pages. No optional-series
raw outcomes are substituted for active results.

No engine build or runtime was launched during this recovery. Original active
raw reports,logs,binaries and original ready commits remain unavailable. The
original RECOVERY packet and its historical summaries remain unchanged.

For fresh validation, integrate the exact active patch/common runner and the new
verified dependency inventory in an isolated validation checkout. Use the
`workspace` baseline (still at panics), private target/output directories, and
the pinned WPT. The existing active paired driver applies the same fixture
before both runs and uses the shared build/WPT locks. Do not use the separate
`candidate-source` checkout as its baseline. No runtime approval is implied by
this source-only artifact.
