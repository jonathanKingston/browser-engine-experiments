# Servo Acid3 validation

The current source-only package targets frozen #177 commit
`27f90f73264f94795f101110dc5c53fd5432648c`: baseline 824
`collectionattributes` to final 859 `wdcaret`, on Servo 875 and the unchanged
WPT revision. Compilation, Acid3, WPT and visual results for these sources
remain pending. Relocating the package does not validate or apply it.

| Current directory | Contents |
| --- | --- |
| [replay/](replay/README.md) | Corrected05 overlay, 37 source payloads across 35 steps, pins, replay tools and source/formatting receipts |
| [controls/](controls/README.md) | The 3,185-URL integration union, original per-step selections, source boundaries and pending validation plan |
| [visual/](visual/README.md) | Required offline Acid3 image verifier, tests and capture instructions |

Use these three paths for new checkouts and helper bindings. Set `kit` to the
absolute `replay/` directory when following its scratch-tracker commands;
use `controls/integration-union.txt` for both exact endpoints and pass
`visual/` as the visual helper directory. The Mac runner uses explicit
descriptor paths in [the existing workflow PR](https://github.com/jonathanKingston/browser-engine-experiments/pull/220).
It does not resolve the old package name in `controls/source.json`.

The 132 retained files are byte-for-byte copies of the sealed published
packages. Verify each directory's unchanged `SHA256SUMS` from inside that
directory before use. Their READMEs and receipts retain original package
labels and historical sibling links; the table above is the current location
map. Those strings are provenance, not instructions to create duplicate
folders or to rewrite an archived source identity.

| Sealed package | Original manifest SHA-256 |
| --- | --- |
| `replay/` | `38f618108efcef924fb8127a7e5a686413aa3f1487c8a42ea5c351638a6f282c` |
| `controls/` | `81c7f79dac0a37a4bec8fdf65592d489208152602342e34c3d2514acc9316bf6` |
| `visual/` | `ec9db27bd59b4f3869a8921d557ca5124ec59a7d0f89c6cf97f2675685a63076` |

All previous validation checkpoints remain at
[commit b867ee3d](https://github.com/jonathanKingston/browser-engine-experiments/tree/b867ee3d5a0c654bdaf920802b9444af7c5da60f)
and their earlier immutable commits. In particular, the visual verifier here
is byte-identical to the dependency at
[15e7e2b](https://github.com/jonathanKingston/browser-engine-experiments/tree/15e7e2b58b2b03ac03891a61658e6a0727b0ac33/linux-823-corrected03-controls/visual-kit).
Older source kits and Linux results are intentionally absent from this branch
tip; no historical commit or local evidence was deleted.

Keep the original WPT files and expectations. Require two clean numbered
100/100 runs on the same exact build, retain the separate raw visual verdict
and pixel differences, and validate the final source on macOS before merging.
Historical scores remain attached to their original sources and platforms.
