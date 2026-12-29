# SVG label native validation

Reliable library evidence is in `crate-validation/before-v4`, `after-v4`, and `fixture-v2`.
`library-validation-summary.json` records identities, exact commands, targets, results and limits.
Every native job used the shared advisory lock. The library checkouts and build targets are private;
no original checkout or reference cache was changed.

Seven identical existing controls pass before/after: text transforms, character positions, rendered
font fallback, Arabic letter spacing, coordinate lists, COLR and SBIX. The candidate resvg test
matches fresh-rendered pixels for rotated/textLength Latin, bidi Arabic, and overlapping glyphs.
The three new usvg tests pass with the corrected two-stop gradient fixture: layout/bounds and
shared outline geometry remain unchanged, the source tree stays immutable, unsupported paint and
decorations are rejected, and intrinsic COLR/bitmap glyph fixtures reach the expected groups.

The original new gradient fixture had one stop, which existing usvg parsing deliberately reduces
to a solid color (`paint_server.rs::convert_linear`, `stops_to_color`). Its rejection assertion was
wrong. `usvg-text-fill-tests-fixed.rs` and `usvg-test-fixture-fix.patch` add a second distinct stop
and assert a real retained gradient before rejection. `fixture-v2` validates that test-only change
in a new snapshot/target, leaving measured source and binaries intact. Its library source bytes
match after-v4 exactly. Root owns the final test-only source record and rebuilt binary comparison.

Each snapshot resolves the browser lock with exact local crate patches. Metadata/package-ID checks
show exactly one usvg, selected from the intended snapshot. Baseline/after hashes and all commands
are in identity.json. Each fresh target belongs to one snapshot, avoiding artifact sharing between
archived workspaces. New tests are additional correctness checks, not before/after score gains.

The resvg integration commands identically use `--no-default-features --features svgz,text,system-fonts,raster-images`.
This preserves text/filesystem-font/SVGZ/raster rendering but omits memmap-fonts, skipping the unrelated
CLI target whose pre-existing Options initializer omits three fields. These runs do not test that
CLI or memory-mapped font loading. usvg tests retain default features.

Earlier attempts remain diagnostic evidence:

- Initial offline preparation needed only locked fontconfig-parser 0.5.9; fetched checksum matched.
- v2 hit the same unrelated resvg CLI compilation error before any rendered assertion.
- v2/v3 shared a target across different snapshot workspaces. Cargo reused a library lacking the new
  API. cache-reuse-evidence.json and cache-probe.log identify exact package IDs, relative dep-info,
  feature-enabled metadata, and rustc's --extern path. The fresh after-v4 target contains the API;
  its tests compile. Do not cite v2/v3 as final source-identified results.
- fixture-v1 copy preparation encountered an upstream dangling README symlink; fixture-v2 preserves
  symlinks. No native test ran in fixture-v1.

`check_pending.sh` completed a clean replay of all 3,213 landed stages and pending svgkeptdrawings,
svgdirectspeed, paintonlystyles, svgtextpaint using local source clones and a separate output.
Canonical Servo/Stylo formatting checks passed. The SVG crates have no rustfmt.toml, so the additional
check_crate_format.py uses defaults and the repository's patch-aware comparison helpers; it checked
three changed Rust files with zero new formatting issues. The initial direct check_series call
required a nonexistent config and is retained as a preparation error. Root's final crown check and
browser galleries/WPT are separate records.

The prepared mode_checks.py wrapper runs the unchanged 404-page inventory twice per mode and all tab
cases, with strict process observations and a lock for each job. It writes private reports and uses
canonical servo_modes comparison functions; root owns its run/results. No KNOWN list is changed.
