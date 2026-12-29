# Focused SVG label results

Per-suite median and range of launch medians; paired changes are after minus before. Percentages use each pair's baseline, excluding zero baselines. No whole-browser speedup inference.

Cells show before → after median [minimum, maximum] across launches, followed by median paired percentage change. Negative changes are reductions; zero-baseline percentages are undefined. Separate suites are never pooled.

Setter, synchronous flush, drawing preparation, raster and screenshot completion remain separate metrics. The screenshot metric includes WebDriver, capture and encoding; these are not whole-browser gains.

Completed comparisons: 1. Missing inputs: 0. Correctness mismatches: 0. Unknown checks: 0. Identity warnings: 0.

| Suite / labels / mode / kind:variant | Pairs | Setter ms | Sync flush ms | Direct µs | Raster µs | Host screenshot ms |
|---|---:|---|---|---|---|---|
| paired-nested-repeat / 1 / fill-all / text:nested | 4 | 0.02 [0.01, 0.03] → 0.025 [0.01, 0.03]; +8.33% | 0.13 [0.08, 0.15] → 0.135 [0.09, 0.15]; -3.33% | 96 [78, 129] → 118 [87, 130]; +9.91% | 47.5 [43, 57] → 52.5 [52, 62]; +15.8% | 14.73 [14.32, 14.9] → 14.72 [14.67, 15.68]; +1.23% |
| paired-nested-repeat / 200 / fill-all / text:nested | 4 | 0.1 [0.1, 0.1] → 0.11 [0.1, 0.11]; +10% | 1.155 [1.1, 1.23] → 1.21 [1.19, 1.28]; +3.77% | 5418 [5059, 5550] → 5556 [5425, 5770]; +2.72% | 4259 [4077, 4433] → 4390 [4292, 4533]; +2.44% | 16.7 [16.58, 17.04] → 16.74 [16.65, 17.25]; +0.73% |

First-load preparation is measured through the first screenshot, before warmup mutations.

| Case | Initial direct µs | Initial raster µs | Initial direct calls | Initial raster calls |
|---|---|---|---|---|
| paired-nested-repeat / 1 / fill-all / text:nested | 6782 [3416, 1.124e+04] → 3398 [3337, 3607]; -35.7% | 1.388e+04 [1.156e+04, 1.536e+04] → 1.231e+04 [1.024e+04, 1.266e+04]; -7.83% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-nested-repeat / 200 / fill-all / text:nested | 8916 [8731, 9465] → 9157 [8751, 9652]; -0.362% | 1.244e+04 [1.237e+04, 1.273e+04] → 1.263e+04 [1.23e+04, 1.297e+04]; +1.53% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |

Drawing call counts below summarize individual timed samples; each original array is retained in JSON. Missing arrays remain unknown; a recorded count of zero means no calls for that sample.

| Case | Direct calls per sample (before → after) | Raster calls per sample (before → after) |
|---|---|---|
| paired-nested-repeat / 1 / fill-all / text:nested | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-nested-repeat / 200 / fill-all / text:nested | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |

## Correctness mismatches

None.

## Unknown correctness checks

None.

## Identity warnings

None.

## Missing comparison inputs

None.
