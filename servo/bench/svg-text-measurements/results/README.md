# SVG text preparation evidence

`report.json` collects the final paired timing medians and validation counts.
The three `*-summary.json` files include every launch median and semantic
comparison. `changes.json.gz`, `positions.json.gz` and `controls.json.gz`
preserve all raw samples, geometry/selection outputs, launch arguments, load
averages and exact binary/fixture/font identities. Decompress with Python's
`gzip` module or `gzip -dc`.

`build-identities.json` records both binaries and every dependency pin/tree;
`build-environment.json` and `libwebrtc-identity.json` record toolchain/backend
inputs. `wpt-*.json.gz` and `wpt-*.raw.jsonl.gz` preserve the original reports;
`wpt-comparison.json` lists the three existing failed assertions and shows no
status differences. The canonical pair is also saved in the pending entry.
`upstream.json` records the upstream inspection. `sha256.json` hashes these
evidence files; `validation-checks.json` records the non-browser checks.

Machine-local paths in these copies use `$BEFORE_BINARY`, `$AFTER_BINARY`,
`$WPT`, `$RESULTS` and `$LIBWEBRTC_SOURCE`. Python commands use the interpreter
name. The binary, source and fixture hashes identify the measured inputs.
The samples, outputs and WPT reports are unchanged. The manifest covers the
files as published here.

The measured experiment base is bd5665ed. Main later advanced to 87c78b07
with nightly baseline reporting changes, then d2b5806b repaired intermediate
stages 12–740. The complete texsuboffset endpoint, dependency pins and
replay/WPT helpers used here are unchanged; see `main-recheck.json`.

These are focused measurements on a shared Mac, not an idle-machine study,
whole-browser gain or full WPT score. See the linked notes for scope and
limitations; see the parent README for a repeatable runner invocation.
