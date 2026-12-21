# Canvas images and filters

Blitz passed **26,372 of 68,026** reported URLs. The [full comparison](../progress.md) gained 353 URLs and lost one. Chrome and Safari both pass 333 of the gains with no losses on that overlap. The broader target gained 352 and lost one. Named checks gained 1,067 passes, including 211 newly reported checks, and lost two.

## Canvas scores

The rows overlap and include both element and offscreen tests under `html/canvas/`.

| Sample | URLs | Before | After | Ladybird |
|---|---:|---:|---:|---:|
| All reported | 3,132 | 1,720 (54.92%) | 2,053 (65.55%) | 2,287 (73.02%) |
| Chrome and Safari | 2,145 | 1,536 (71.61%) | 1,852 (86.34%) | 2,108 (98.28%) |
| Chrome, Safari and Firefox | 2,093 | 1,519 (72.58%) | 1,833 (87.58%) | 2,072 (99.00%) |
| Any of the three | 2,669 | 1,629 (61.03%) | 1,962 (73.51%) | 2,283 (85.54%) |

Ladybird still passes 363 canvas URLs that Blitz misses, including 268 in the Chrome and Safari overlap. No previously passing canvas URL failed in the final build.

## Why keep these patches

The [manifest](stages.csv) lists the [patches](../../../patches/canvas/) in order and records the input selection and before and after results for each step. [Individual changes](changes.csv) include intermediate losses. Remove each group when the corresponding upstream implementation passes the same controls.

* Steps 23–26 snapshot patterns, preserve shadow state and paint shadows in bitmap coordinates. The draw path reuses the existing image library for blur. Step 25 exposed a missing drop shadow in the reference comparison for `canvas-filter-shadow-and-properties-blur.html`. Step 39 restored the match.
* Steps 27–29 carry origin cleanliness through drawing, copies and patterns. Raster readback needs a matching pending request and resolved URL, plus either a data URL or a same-origin HTTP(S) request through a provider that guarantees direct loads. The comparison uses the original document URL even when the base changes. Other images can be displayed but taint the destination. Keep the checks until the engine provides equivalent origin and redirect information.
* Steps 30–31 preserve response bytes until read and implement Blob snapshots and slices. An HTTP(S) script provider must opt in to exposing bytes and enforce access across redirects. The local fixture reader can serve binary responses. Its script loader still accepts just HTTP(S) fixtures. These changes cover a subset of Fetch and File API. They do not implement CSP or general CORS handling.
* Steps 32–36 decode and transfer ImageBitmap snapshots, reuse the checked ImageData view and add crop, resize and orientation handling. Keep the bitmap context until upstream handles mutually exclusive contexts, ownership transfer and origin state. Color management and worker transfers remain incomplete.
* Step 37 shares fixture path validation between image and script loads. Steps 38–41 parse filters with Stylo, combine drop shadows and canvas shadows, apply anyrender color matrices and preserve a halo for blurred edges. URL filters and lengths requiring style context remain out of scope.

The raster path keeps one converted image up to 4 MiB per runtime. Bitmap dimensions are capped at 32,767 per axis. Bitmap and Blob storage is limited to 64 MiB each. Additional effect buffers and live snapshots still consume memory. The CPU effects use 8-bit sRGB and cap the blur standard deviation at 128 pixels.

## Changes to check

Of the 353 gains, 344 were harness tests. The [nine visual gains](images.csv) include eight exact matches. The opacity test differs by one channel level on 4,308 pixels, within its own limits of two levels and 14,000 pixels. None of the new matches were entirely white. The runner thresholds and expected results are unchanged.

The URL loss and both named losses are in `infrastructure/server/test-pac.sub.html`. The runner serves local fixtures without proxy auto-configuration. Reading a cross-origin fixture had allowed the checks to pass. Keep the origin check and revisit the test with a proxy-aware provider.

Three failures became timeouts in URL lifetime, ImageBitmap origin and cross-domain bitmap transfer. A wide-gamut ImageBitmap timeout became a failure. A media source Blob test changed from failure to skip. The final run reported 3,145 timeouts, 2,119 skips and no crashes.

## Checks and timing

The locked workspace tests passed (997 tests), including checks on provider changes, redirects, cached pixels and bitmap transfer. The formatting, Clippy, rustdoc and license checks passed. A separate pixel probe checked invert with opacity, a shifted drop shadow and pixels on both sides of a blurred edge.

The same [300 unrelated URLs](../canvaspaths/timing.txt.gz) kept identical results. Two rounds of ten alternating pairs after warm-up gave median times of 3.430 vs 3.545 seconds, then 3.230 vs 3.155 seconds. Runs ranged from 3.05 to 6.25 seconds before and 3.06 to 4.82 seconds after. A single-threaded startup check with 40 scripted documents per sample took 30.03 vs 28.48 ms per document, then 28.97 vs 27.33 ms. The measurements vary enough that a small regression is still possible. They measure the cost on unrelated pages, leaving the drawing cost of newly supported operations unmeasured.

## Reproduce

Use the [coverage caches](../../coverage/README.md) and a fresh output directory. Run the selected tests before and after each change, then the full suite for the batch.

```sh
python3 scripts/replay_parity.py --out .runs/raster --through raster --focused --full
python3 scripts/parity.py --check
python3 -m unittest discover -s tests
```
