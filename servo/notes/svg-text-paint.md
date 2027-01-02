# Reuse SVG label layout across paint changes

`svgtextpaint`, after `paintonlystyles`, keeps the prepared glyph layout of eligible SVG text when its opaque fill changes. On this macOS arm64 build, recoloring 200 labels reduced median logged SVG preparation from **4.841 ms to 0.382 ms** across three paired launches (92.1% less). Screenshot completion stayed around 17 ms. This is a focused preparation result, not a whole-browser or frame-rate gain.

## Baseline and change

The baseline is a clean replay of all 3,213 landed stages plus `svgkeptdrawings`, `svgdirectspeed` and `paintonlystyles`. Their drawing equality, animation invalidation, shared parsed fonts, structural shape comparison, opaque blending and paint-only style invalidation are already included. Neither `svgpathbuffer` nor the separate `textlayout.rs` query-cache experiment is included or modified. Old serialization profile percentages are not evidence for this change.

The existing early version/style/dependency cache still runs first. A changed fill otherwise clones a label into an inert document, applies computed style, serializes XML and parses/shapes it again. Transform attribute changes can avoid parsing through the late markup comparison while still paying for document construction.

The new key owns text strings with child boundaries and namespace-qualified raw attributes. It ignores only unnamespaced fill and outer opacity/transform. Raw inline style remains exact, so changing `style.fill` or a class takes the ordinary path. Viewport, flags, writing mode, zoom and all other computed properties must agree. Dependencies must contain only the label with no referenced IDs. Selection, animation, stroke, shadows, nonopaque paint, nested elements, CDATA and environmental relative lengths fall back.

An unchanged RGB value retains the paint. Recoloring additionally requires one usvg text drawing with matching opaque solid fills in parsed spans, positioned spans and flattened paths, and no effects, decorations, definitions, strokes or intrinsic-color glyph groups/images. It copies layout records while sharing outline paths, updates all fill representations, allocates a new paint ID and uses `RecoloredText` to invalidate the old serialized-source comparison. Existing font-load eviction also removes recolored text.

Owned strings avoid address/version reuse. The existing XML character validator checks omitted raw fill/opacity attributes. Smaller draft/baseline probes demonstrated why malformed raw attributes and CDATA must fall back despite equal computed color/text. The final gallery covers these cases. No intended specification deviation or preference is added.

## Timings and limits

[Reproduction commands](../bench/svg-labels/README.md) use the existing browser driver. Each native job takes the shared advisory lock. Browser order and case order reverse on alternate rounds. Values are medians of launch medians. Each launch had four warmups, followed by three samples for the two smoke pairs and seven for every other pair. Setter, synchronous flush, engine preparation, raster and screenshot-completion measurements remain separate. Log byte offsets bracket samples because console markers arrive asynchronously.

| 200-label case | Launch pairs | Before preparation | After preparation | Paired reduction |
|---|---:|---:|---:|---:|
| Opaque fill on every label | 3 | 4.841 ms (4.812–4.884) | 0.382 ms (0.356–0.423) | 92.1% |
| No-op fill writes | 3 | 0.989 ms | 0.116 ms | 88.2% |
| Individual transforms | 3 | 1.034 ms | 0.130 ms | 87.4% |
| Group transform | 3 | 0.039 ms | 0.042 ms | Existing cache already hits |
| Unchanged | 3 | No drawing calls | No drawing calls | No work added on the early hit |
| Rectangle fill control | 2 | 0.059 ms | 0.062 ms | No gain expected |
| Bidi leaf fills | 2 | 7.390 ms | 0.423 ms | 94.3% |

The main fill redraw's raster time was 4.775 → 4.725 ms and host screenshot completion 16.84 → 16.94 ms. Preparation savings do not remove rasterization or frame/capture scheduling. Scaling covers 0, 1, 10, 100 and 1,000 labels with unchanged, one-text, one-fill and one-transform updates. [All launch/sample records](https://github.com/jonathanKingston/skim-engine/blob/0629cb57b51f00436e3bfde77b751609c3c360c5/servo/results/svg-text-paint/timings/analysis.md), including unfavorable observations, are retained.

Qualification adds raw-input copying on misses. Across eight identical initial 1,000-label loads per build, preparation medians were 28.310 → 28.353 ms, with overlapping ranges. Nested spans deliberately fall back: the first two-pair 200-label control was 8.7% slower in preparation; a separate four-pair repeat was 5.418 → 5.556 ms, a 2.7% paired increase, with overlapping ranges and 16.70 → 16.74 ms screenshot completion. This fallback cost remains a limitation. The two-pair 1,000-label one-text-change control also rose from 0.277 to 0.314 ms (+13.5%); the one-label control fell from 0.087 to 0.079 ms. These observations do not establish a causal regression, and no fallback speedup is claimed. [Repeats are separate](https://github.com/jonathanKingston/skim-engine/blob/0629cb57b51f00436e3bfde77b751609c3c360c5/servo/results/svg-text-paint/timings/nested-repeat-analysis.md), not pooled with the main experiment.

## Correctness

- All 56 mutation-gallery cases, two states each, match fresh layout and the baseline exactly in pixels and geometry. Coverage includes empty/tiny/large text, inheritance/styles, position lists/textLength, bidi, spans/text paths, resources, selection, animation, color glyphs, font changes and external length bases.
- A local font arriving after recolor visibly replaces fallback text; both resulting colors match fresh font-first layout and the baseline.
- The same 31 pinned WPT pages and 104 subtests have identical outcomes: 23 PASS, 2 OK and six existing page failures. Every assertion is compared. No support-score claim is made.
- Seven existing usvg/resvg controls pass on both snapshots. Three new helper tests and an exact-rendering comparison pass. Separate target directories prevent stale artifacts across snapshots. The resvg controls identically omit `memmap-fonts` to avoid an unrelated stale CLI initializer; they use filesystem font loading, leaving the memory-mapped loading path untested in those checks. Text, system-fonts, SVGZ and raster images remain enabled. [Validation records](https://github.com/jonathanKingston/skim-engine/blob/0629cb57b51f00436e3bfde77b751609c3c360c5/servo/results/svg-text-paint/validation/library-validation-summary.json) preserve diagnostic attempts and final checks.
- Crown passes on the final trees; borrow inspection adds no reported guard sites. The original clean 3,213-stage replay, final pending-stage replay and patch formatting pass. The corrected historical prefix on integration main was not replayed anew; its final trees equal the measured endpoint. Repository validation passes 522 tests (two skipped), plus result, score and pending metadata checks.
- Two single-process and two multiprocess runs of 404 pages agree in all 3,663 results, with no unstable results. Concurrent tab checks raced through the shared OS clipboard; repeats reproduced the collision on both binaries. Serialized clipboard repeats and the full unchanged tab suite with `--jobs=1` pass (52/52). Original failures remain recorded; `KNOWN` is unchanged. See [mode evidence](https://github.com/jonathanKingston/skim-engine/blob/0629cb57b51f00436e3bfde77b751609c3c360c5/servo/results/svg-text-paint/modes/README.md).

The dense timing fixture places 12px text at 7.3px row spacing. Its one-element mutations have 32 incremental/fresh mismatch checks shared identically by both builds, with no between-build pixel or geometry differences. These were minimized to two overlapping labels on the baseline: after the second change, existing drawing partitioning splits raster images and overlap compositing differs by one or two channel levels. Separating rows removes the difference despite the split. All 24 minimized candidate captures match baseline. This is established on the immediate unpatched experiment baseline, not attributed to bare upstream Servo. [Pixel evidence](https://github.com/jonathanKingston/skim-engine/blob/0629cb57b51f00436e3bfde77b751609c3c360c5/servo/results/svg-text-paint/pixels/README.md) retains every original difference and smaller controls.

## Identity and upstream status

Measurements use experiments commit `bd5665edca12bc452e8b9b51db409d4a91ffc0ae`, Servo pin `158dd1a9887feeb86dae5d533e8e57273a1ee848` and usvg/resvg pin `b923c756ac3fbbbac9d456a1485bdd8158438b7f`. Integration on `d2b5806b` includes reporting and historical-prefix repairs, but all upstream pins, final landed trees and pending predecessors are unchanged. Complete trees are in pending metadata and [build records](https://github.com/jonathanKingston/skim-engine/blob/0629cb57b51f00436e3bfde77b751609c3c360c5/servo/results/svg-text-paint/builds/labels-validated-build.json).

Optimized binaries use Rust 1.99.1, dummy media/libwebrtc and private dependencies/targets. Before SHA-256: `0229f17667d9f8f4aea6f91b2b843aa550a2423c0dab8c8f87ee8d5416e76a82`; after: `0ee30fa347e45bcb309b93d4aaf2af01775bcffca8d36d97fdbe168efb9d532b`.

After timing, a test fixture was corrected from a single-stop gradient (correctly simplified to solid paint) to a real gradient with an explicit precondition. Only that test file changed. Rebuilding produced the identical optimized binary; crown and focused WPT were repeated on the final tree. [The exact delta and equivalence](https://github.com/jonathanKingston/skim-engine/blob/0629cb57b51f00436e3bfde77b751609c3c360c5/servo/results/svg-text-paint/builds/runtime-equivalence.json) are recorded without relabeling old timing identities. Raw reports remain unchanged; canonical stage aliases have explicit hashes and mappings.

This is focused macOS validation, not a full WPT run or exhaustive font/platform coverage. The original user checkout, shared reference builds and sibling patches were untouched.

Checked upstream Servo `10f7f5d24412c8df9608b4063bae477be5d7ddb6` has no local `direct.rs` renderer; resvg `d41a95de76ff69987529b0e1d1d04f510a613bb7` has no corresponding bounded recolor API. This patch serves the experiment's direct renderer. Remove or shrink it when that renderer preserves text layout across paint updates upstream or locally.
