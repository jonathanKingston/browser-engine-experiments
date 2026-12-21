# Canvas 2D and hidden contents

Blitz gained 1,538 URLs and lost 379 in the [full comparison](../progress.md). The net gain was **1,159 URLs**. Chrome and Safari both pass 1,491 of the gains and 16 of the losses. The full suite gained 1,941 passing named assertions and lost none. Of those assertions, 220 were previously absent from the reports.

## Canvas scores

Rows overlap. These counts include the element and offscreen tests in `html/canvas/` on the [pinned inventory](../README.md).

| Sample | URLs | Before | After | Ladybird |
|---|---:|---:|---:|---:|
| All reported | 3,132 | 424 (13.54%) | 1,720 (54.92%) | 2,287 (73.02%) |
| Chrome and Safari | 2,145 | 127 (5.92%) | 1,536 (71.61%) | 2,108 (98.28%) |
| Chrome, Safari and Firefox | 2,093 | 118 (5.64%) | 1,519 (72.58%) | 2,072 (99.00%) |
| Any of the three | 2,669 | 196 (7.34%) | 1,629 (61.03%) | 2,283 (85.54%) |

Ladybird still passes 693 individual canvas URLs that Blitz misses. Text, patterns, image sources, shadows and compositing account for many of the remaining gaps in the shared Chrome and Safari set.

## Patch boundaries

The [manifest](stages.csv) records each [patch](../../../patches/canvas/), its input selection and before and after digests. [Changed results](changes.csv) include duplicate assertion names and intermediate losses. Retire the following pieces independently as the pinned engine acquires equivalent support.

* Steps 1–4 connect element and offscreen contexts to the same raster surface and implement the ImageData conversions. Preserve the existing custom paint source. Keep the bitmap bridge until native drawing, readback and painting share storage with equivalent reset semantics.
* Steps 5–9 add saved drawing state, composition, transforms, dimension resets and lazy storage. Normal source-over drawing can go directly to the bitmap. A full transparent layer is needed for operators that affect pixels outside the drawn shape. Keep the lazy storage step until unchanged surfaces can be painted without a new allocation for every snapshot.
* Step 10 skips hidden contents during paint, including replaced content such as a canvas. The box still paints its own decorations. Drop this patch when native content visibility handles the same cases. Dynamic visibility and top-layer cases remain incomplete.
* Step 11 takes a point-in-time snapshot for canvas-to-canvas drawing. Both source and destination must be supported canvas surfaces. The adapter does not import network images, video or arbitrary external pixels. Retire it when upstream supports self-drawing, source clipping and smoothing with origin checks.
* Steps 12–18 implement line state, path commands, clipping, arcs, rounded rectangles, hit testing and empty subpaths. Keep these pieces until upstream handles transformed paths and saved clips. Saved states share immutable dash patterns and clip masks.
* Steps 19–20 add Path2D and reuse the locked SVG parser for strings. The string step leaves the focused scores unchanged. Two Rust tests cover construction, including incomplete input. Steps 21–22 apply gradients and preserve whole turns in arcs. The final step recovers an intermediate annulus failure. Drop the adapters when the same path and gradient cases pass upstream.

The raster bridge uses premultiplied sRGBA. It checks dimensions and byte counts, limits a bitmap to 32,767 per axis and 64 MiB, and allocates pixels on demand. This is a per-surface limit. Copy-on-write snapshots can keep older buffers alive. Script conversions run outside mutable borrows of the document and drawing state.

## Visual changes

[Image comparisons](images.csv) cover all full-run pass changes that produced reftest images. The four hashes are SHA-256 of each test and reference PNG before and after the series. The browser column lists Chrome, Safari, Firefox and Ladybird with the letters C, S, F and L. The difference columns count changed pixels between test and reference, with the largest absolute channel difference recorded for the final run.

* All 379 lost passes were exact image matches before the series. Only the reference changed for 236. Only the test changed for 10. Both changed for 133. In 199 cases both earlier images were entirely white. Equal images alone can conceal missing functionality.
* Of the 133 where both changed, 106 use the same corner-shape helper. It paints an outline on both pages and uses a second canvas for the reference fill. The earlier match does not establish that CSS corners rendered correctly. These variants, 93 CSS Paint cases, 105 canvas layer cases and 33 canvas filter cases all remain in the [loss ledger](../losses.csv).
* The 16 shared Chrome and Safari losses include four dynamic content-visibility tests, nine offscreen worker comparisons, two bitmap-renderer transfers and an image shadow. Keep them in the work queue. A newly drawn reference does not implement the corresponding worker, layer, filter or transfer.
* Of 73 reftest gains, 66 now match byte for byte. The other seven fall within their declared fuzzy tolerances. The three new all-white pairs are hidden SVG content tests. No runner threshold or expectation changed. The other 1,465 gains are harness URLs.

Five failures became timeouts and three became skips. The timeouts involve two EXIF image bitmap cases, canvas drag and drop, a data URL image and image capture. All three skips involve drag and drop. The final report contains 3,143 timeouts, 2,118 skips and no crashes.

## Timing checks

A sample of 150 passing harness URLs and 150 passing reference URLs outside canvas kept identical results. After one warm-up, ten paired runs alternating build order took a median 3.130 s before and 3.175 s after (+1.4%). Ranges were 3.07–3.24 s and 3.07–3.31 s. Builds used the same CPU renderer, eight threads and Cargo release optimization level 1. A separate smoke test that creates a fresh script document and runs a short inline script measured 26.76 vs 27.60 ms per document in one series and 26.77 vs 26.80 ms in a repeat. Treat the cost of installing extra APIs as a concern on pages with scripts. These timings do not establish a speedup or rule out a small regression.

The [timing sample](timing.txt.gz) is saved separately from the scored selections. The comparison keeps the original runner quarantine to make all five new harness timeouts observable. None stalled the process.

## Reproduce

Use the [coverage caches](../../coverage/README.md) and a fresh directory. The focused replay reuses a preceding result only when it includes the entire next selection. The full run follows the batch.

```sh
python3 scripts/replay_parity.py --out .runs/canvaspaths --through canvaspaths --focused --full
python3 scripts/parity.py --check
python3 -m unittest discover -s tests
```
