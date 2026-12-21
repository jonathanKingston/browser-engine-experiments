# Selectors, container queries and containment

Blitz passed **27,412 of 68,026 URLs (40.30%)**, up 498 from [activation](../activation/README.md). No URL lost a pass. Among the 45,540 URLs Chrome and Safari both pass, Blitz gained 424 and reached **24,188 (53.11%)**. Among the 61,387 URLs passed by at least one of Chrome, Safari and Firefox, Blitz gained 493 and reached **26,920 (43.85%)**. [Full history](../progress.md) · [Results by area](../areas.csv)

| Area | URLs | Previous | Blitz | Ladybird |
|---|---:|---:|---:|---:|
| Selectors | 856 | 458 (53.50%) | 624 (72.90%) | 759 (88.67%) |
| Conditional rules | 483 | 204 (42.24%) | 341 (70.60%) | 450 (93.17%) |
| Containment | 630 | 393 (62.38%) | 463 (73.49%) | 544 (86.35%) |
| Anchor positioning | 564 | 395 (70.04%) | 397 (70.39%) | 388 (68.79%) |
| CSS total | 36,487 | 21,800 (59.75%) | 22,285 (61.08%) | 27,884 (76.42%) |

## What the patches cover

The [replay order](stages.csv) records the trees, focus groups and results for each of 38 steps. Use the [per-test changes](changes.csv) to check which pieces still help after a dependency update.

* Selectors 1–6 adapt [Blitz #1826](https://github.com/DioxusLabs/blitz/pull/1826) by MHHukiewitz and Nico Burns. They wire up Stylo’s relative selector matching and invalidation on attribute, state and tree changes. Drop these as the corresponding upstream changes land. Steps 7–11 handle structural selectors inside `:has()`, avoid repeated sibling scans and bound the cost of comparing long class lists. The sibling index is a hint checked against the current child list. Earlier insertions can make it stale.
* Containers 1–6 and Stylo 9–12 provide [size and style queries](https://drafts.csswg.org/css-conditional-5/#container-queries), names, units and formatting and counter boundaries. Measure physical content sizes after layout. Only a change on a queried axis triggers another style pass for that subtree. The loop stops after eight passes, so very deep or unstable dependencies can remain unresolved. Retire each parser or preference patch once the pinned Stylo version supports the feature.
* Containers 7–8 expose query conditions and synchronous rule replacement. Constructed sheets share the document’s style lock. They cannot load imports through replacement or insertion. Full stylesheet adoption and asynchronous replacement remain separate work.
* Containers 9–13 and Stylo 13 implement [size containment](https://drafts.csswg.org/css-contain-2/#containment-size) and [intrinsic size overrides](https://drafts.csswg.org/css-sizing-4/#intrinsic-size-override). An empty grid still has explicit tracks and gaps. Taffy 11 reuses grid sizing to include them. Remove the override when upstream measures these axes with the same treatment of explicit tracks, ratios and column widths.
* Matching 1–4 enable filtered sibling selectors and inherited language ranges. Attribute and state changes must update siblings even when the filter contains a relative selector. A language override can also affect descendants. Matching 5–8 update `:target` on same-document links, queue window hash changes through the event driver and restrict a click to a single activation. URL resolution uses the base URL, while the navigation check uses the document URL. Scripted clicks cannot turn a different document into a local fragment navigation. General history traversal and assignment to `location.hash` remain incomplete.

## Individual changes

The 498 gains split evenly between script tests and [visual comparisons](images.csv). All 249 visual comparisons matched their references pixel for pixel. Only [multiple-conditions-001.html](https://wpt.live/css/css-conditional/container-queries/multiple-conditions-001.html) also changed its reference. The previously lost [dialog backdrop](https://wpt.live/css/css-conditional/container-queries/top-layer-dialog-backdrop.html) now passes.

Of the newly passing named assertions, 2,395 previously failed and 936 were absent from the earlier report. [Individual losses](../losses.csv) include eight assertions in [random-in-container-query.tentative.html](https://wpt.live/css/css-values/random-in-container-query.tentative.html). Enabling style queries lets some comparisons involving `random()` match. The tentative test expects rejection. The [CSSWG discussion](https://github.com/w3c/csswg-drafts/issues/10982#issuecomment-5563056165) remains relevant to deciding which values to reject. Keep this visible when updating Stylo.

The full run has 3,246 timeouts, 2,209 skips and zero crashes. One failing URL, [has-focus-display-change.html](https://wpt.live/css/selectors/has-focus-display-change.html), now reaches unsupported testdriver keyboard input and is skipped. In the intermediate runs, the collapsed-text relayout test briefly passed, as did two assertions each in the display-none and orthogonal percentage-padding tests. These failures were already present before the series. The other intermediate losses recovered, including the nested button that also activated its parent link.

## Checks

The clean replay reached the recorded trees. All 39 experiment tests and 184 Taffy library tests passed. The locked Blitz workspace passed 1,026 tests with three ignored. Formatting, Clippy and rustdoc passed.

The focused `has-complexity.html` test passed all seven assertions in 15.556 s before the validated sibling hint, 1.149 s after it and 1.116 s in the full run. The previous full build took 0.946 s and passed one assertion. A separate check of 80 scripted documents in each of 20 alternating pairs measured 32.13 ms per document before the series and 32.25 ms after it, by median.

All [300 unrelated timing URLs](../canvaspaths/timing.txt.gz) retained their results in each run. Across 20 alternating pairs the median times were 3.65 s and 3.39 s, with a paired median change of -0.040 s. Concurrent compilation affected some pairs. The measurements are too noisy to claim a general speedup.

## Reproduce

Use the [coverage caches](../../coverage/README.md) and a fresh output directory.

```sh
python3 scripts/replay_parity.py --out .runs/matching --through matching --focused --full
python3 scripts/parity.py --check
python3 -m unittest discover -s tests
```
