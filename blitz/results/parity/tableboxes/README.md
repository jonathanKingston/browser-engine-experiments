# Table wrappers, track visibility and sizing

Blitz gained **57 URLs and 52 assertions** in the full run. No passing URL or assertion regressed. There were 3,138 timeouts, 2,115 skips and no crashes. Of the 57 gains, 40 are in the Chrome and Safari overlap and 55 have at least one stable-browser pass. The [full results](../progress.md) keep the other URLs as controls.

## Table results

On this WPT revision, Blitz leads on both table directories and on the stable-browser subsets. Ladybird still passes 25 individual table URLs that Blitz misses. Counts overlap between rows.

| Table selection | URLs | Before | After | Ladybird |
|---|---:|---:|---:|---:|
| CSS2 tables | 375 | 349 (93.07%) | 368 (98.13%) | 365 (97.33%) |
| CSS Tables | 357 | 299 (83.75%) | 320 (89.64%) | 298 (83.47%) |
| Both directories | 732 | 648 (88.52%) | 688 (93.99%) | 663 (90.57%) |
| Chrome and Safari | 597 | 539 (90.28%) | 569 (95.31%) | 563 (94.30%) |
| Chrome, Safari and Firefox | 565 | 518 (91.68%) | 546 (96.64%) | 539 (95.40%) |
| Any of the three | 724 | 647 (89.36%) | 685 (94.61%) | 663 (91.57%) |

## What each patch covers

Apply the [Blitz patches](../../../patches/table-layout/) and the [Taffy patch](../../../../taffy/patches/) in [manifest order](stages.csv).

* Caption boxes contribute to the wrapper. Grid bounds control table backgrounds, borders and track offsets. Caption storage is only needed on tables with captions. Relative captions reuse the existing relative-position calculation. Keep these steps until upstream separates the wrapper and grid geometry, including fragmented rows.
* Collapsed tracks keep their role in sizing. Cumulative offsets remove hidden spans from the final geometry, including in right-to-left tables. Ordinary tables skip the offset arrays. The later rowspan step uses visible height for vertical alignment. Drop both once upstream handles collapsed tracks across spans.
* The local override of Taffy 0.17.0 uses the size returned by table layout to align an out-of-flow wrapper. This reuses the completed layout and leaves other box types alone. Remove the override when Taffy uses the measured table size for positioning and auto margins.
* Empty cells use content information collected while classifying children. This preserves collapsed borders while hiding empty separated cells. Fixed layout reuses column widths when distributing space. The caption minimum also constrains the wrapper. Retest these independently as upstream implements each case.
* Paint containment clips the wrapper, including captions. The last [frame patch](../../../patches/frames/0003-resource-order.patch) dispatches completed child frame loads before window load. This lets a page reveal a collapsed column from an iframe handler. Drop the event adapter when the normal document lifecycle waits for its child frames.

## Checking individual changes

The [focused comparison](changes.csv) includes three intermediate losses. The containment fix recovered `contain-paint-table-002.html`, the rowspan adjustment recovered `align-content-table-cell-004.html` and the frame event fix recovered `visibility-collapse-invalidation-001.html`. These fixes belong in the same series.

The full run also identified six affected URLs outside the initial selection. We replayed those six separately before and after every patch and included the results in the per-step digests. All six changes came from the caption minimum. Three CSS2 tests for margins and padding and the CSSOM offset test now pass. The offset, client and scroll tests gained 18 assertions between them.

All 41 [newly matching reference comparisons](images.csv) had different test and reference images before their respective step and identical files afterward. The reference itself changed in one case, `visibility-collapse-colspan-003.html`. Both pages use collapsed columns. The comparison was checked on both sides.

An earlier attempt to dispatch all completed resources also affected image events. It lost 43 assertions in `relevant-mutations.html` and introduced a timeout in `jpegxl/html-img.html`. The narrower change restores those results and keeps image delivery on its existing path. In the existing `editing/run/undo-redo.html` timeout, the first and second paragraph insertion assertions exchanged FAIL and TIMEOUT. Neither was a pass.

## Reproduce

Use the [coverage caches](../../coverage/README.md) and a fresh directory. The replay copies Cargo's locked Taffy source to that directory and checks the patched file tree on each subsequent step. The registry copy is unchanged.

```sh
python3 scripts/replay_parity.py --out .runs/tableboxes --through tableboxes --focused --full
python3 scripts/parity.py --check
python3 -m unittest discover -s tests
```
