# Existing differences at overlapping glyphs

The final `svgtextpaint` build matches the immediate baseline for all reported benchmark pictures and geometry. Small incremental-versus-fresh differences occur in both builds. They were reduced to two overlapping labels on the baseline and are caused by the existing renderer changing how it groups overlapping antialiased drawing into images.

The baseline is main `bd5665edca12bc452e8b9b51db409d4a91ffc0ae` replayed with `svgkeptdrawings`, `svgdirectspeed` and `paintonlystyles`, without `svgtextpaint`. [Identities](identities.json) records every source tree, both binary hashes, compiler/platform, settings, exact fixture/runner/helper hashes, and the baseline source-file blob IDs. This is a comparison against the immediate unpatched baseline. The bare upstream Servo pin was not run, and these results do not attribute the behavior upstream.

## Cause and reduction

The benchmark uses 12px glyphs on rows 7.3px apart. In the baseline's `components/script/dom/svg/direct.rs`, `CachedElement::place` treats a drawing as frequently changed after `MIN_CHANGES = 2`. `Drawing::images` then separates that drawing from the stable runs before and after it. `Drawing::image` renders each run with tiny-skia/resvg. Layout's `push_direct_drawing` emits each resulting image separately to WebRender with premultiplied alpha. The overlapping antialiased coverage therefore crosses a different compositing and rounding boundary after the split.

The original logs change from one raster image to three after the second mutation; a fresh page has one image. Differences are confined to overlapping glyph rows and are at most one channel level, except the nested 200-label case whose maximum is two. Geometry does not change.

The [small fixture](minimal.html) changes only the number and arrangement of labels while retaining the font, colors and strings. The [exact measured runner](run_minimal.py) captures three mutations (`B`, `A`, `B`) and fresh pages with each final state. The second mutation restores the original text, but can change overlapping pixels once images split.

| Baseline control | Different pixels after first / second / third change | Raster images after first / second / third |
|---|---|---|
| One nested label | 0 / 0 / 0 | 1 / 1 / 1 |
| Two nested labels, 7.3px row gap | 0 / 7 / 11 | 1 / 2 / 2 |
| Two nested labels, 20px row gap | 0 / 0 / 0 | 1 / 2 / 2 |
| Ten nested labels in one nonoverlapping row | 0 / 0 / 0 | 1 / 3 / 3 |
| Two bidi labels, 7.3px row gap | 0 / 3 / 8 | 1 / 2 / 2 |
| Two bidi labels, 20px row gap | 0 / 0 / 0 | 1 / 2 / 2 |
| Twenty nested labels, 7.3px row gap | 0 / 76 / 76 | 1 / 3 / 3 |
| Twenty nested labels, 20px row gap | 0 / 0 / 0 | 1 / 3 / 3 |

The first mutation is exact before splitting starts. Separating the rows removes the differences even though the same images still split. These small overlapping controls differ by at most one channel level. [Baseline results](minimal-before.json) retain every mutation, geometry check, pixel count, bounds and renderer log record.

All four two-label controls were repeated with the final candidate using the identical fixture and runner. The [candidate results](minimal-after.json) have the same incremental/fresh outcomes. All **24 common PNGs are byte-for-byte identical across the two builds**, including initial, updated and fresh pictures. [Cross-build comparisons](cross-build.json) retain both hashes and each pixel comparison. The browser binaries themselves have different hashes.

## Selected original PNGs

These six PNGs are unchanged copies of the two-label nested controls after the third mutation. Full-size blank space is retained to preserve the original screenshot bytes. No cropped, recolored or amplified image is substituted for evidence.

| Two-label control | Baseline update | Candidate update | Fresh state | Incremental/fresh difference |
|---|---|---|---|---|
| Overlapping, 7.3px gap | [PNG](examples/overlap-before.png) | [PNG](examples/overlap-after.png) | [PNG](examples/overlap-fresh.png) | 11 pixels; largest channel difference 1 |
| Separated, 20px gap | [PNG](examples/separated-before.png) | [PNG](examples/separated-after.png) | [PNG](examples/separated-fresh.png) | 0 pixels |

[Example provenance](examples.json) records the original case, state, hash and size for each file. The remaining minimized pictures and raw browser logs are retained in the local run directories; their compact results are above.

## Original benchmark cases

[All 32 difference records](original-differences.json) cover both rounds and both sides of each case below. Their counts and bounds agree between baseline and candidate. [Original image hashes](original-images.json) preserve a summary of the corresponding updated/fresh screenshots without adding all large suite pictures to the repository.

| Original case, each round and build | Different incremental/fresh pixels | Largest channel difference |
|---|---:|---:|
| 100 ASCII labels, text-one | 122 | 1 |
| 100 ASCII labels, fill-one | 120 | 1 |
| 100 ASCII labels, transform-one | 110 | 1 |
| 1000 ASCII labels, text-one | 150 | 1 |
| 1000 ASCII labels, fill-one | 152 | 1 |
| 1000 ASCII labels, transform-one | 137 | 1 |
| 200 bidi labels, text-one | 100 | 1 |
| 200 nested labels, text-one | 122 | 2 |

These are pre-existing rounding differences under image partitioning, not new shaping or layout losses. No tolerance was added to the main benchmark comparison, and none of the records was removed. The optimization does not fix this separate behavior.

## Reproduce the reduction

The archived runner is the exact file that produced these results. Its imports preserve the original private workspace layout, so create that layout in a new directory. Set `repo_dir`, `pixel_repro_dir`, `before_binary`, `before_identity`, `after_binary` and `after_identity` to absolute paths for the repository, a new private output directory, and the two measured builds and their JSON build records. The Python environment needs Pillow and the repository runner dependencies.

```sh
mkdir -p "$pixel_repro_dir/pixel-controls" "$pixel_repro_dir/bench-draft"
cp "$repo_dir/servo/results/svg-text-paint/pixels/minimal.html" "$pixel_repro_dir/pixel-controls/"
cp "$repo_dir/servo/results/svg-text-paint/pixels/run_minimal.py" "$pixel_repro_dir/pixel-controls/"
cp "$repo_dir/servo/bench/svg-labels/run.py" "$pixel_repro_dir/bench-draft/"
ln -s "$repo_dir" "$pixel_repro_dir/repo"
python3.11 "$pixel_repro_dir/pixel-controls/run_minimal.py" \
  --out "$pixel_repro_dir/before" --binary "$before_binary" --identity "$before_identity"
python3.11 "$pixel_repro_dir/pixel-controls/run_minimal.py" \
  --out "$pixel_repro_dir/after" --binary "$after_binary" --identity "$after_identity" \
  --cases nested-2-overlap,nested-2-separated,bidi-2-overlap,bidi-2-separated
```

Each browser job uses `/private/tmp/skim-perf-native-work.lock`. The runner verifies the binary hash against its build record. These runs are correctness controls, not performance measurements. The SVG implementation, standard benchmark fixtures and repository test expectations were unchanged during this investigation. [Manifest](manifest.json) gives the hashes and sizes of the committed evidence files; raw input hashes are in `identities.json`.
