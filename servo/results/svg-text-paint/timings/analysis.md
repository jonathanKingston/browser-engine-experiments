# Focused SVG label results

Per-suite median and range of launch medians; paired changes are after minus before. Percentages use each pair's baseline, excluding zero baselines. No whole-browser speedup inference.

Cells show before → after median [minimum, maximum] across launches, followed by median paired percentage change. Negative changes are reductions; zero-baseline percentages are undefined. Separate suites are never pooled.

Setter, synchronous flush, drawing preparation, raster and screenshot completion remain separate metrics. The screenshot metric includes WebDriver, capture and encoding; these are not whole-browser gains.

Completed comparisons: 6. Missing inputs: 0. Correctness mismatches: 32. Unknown checks: 0. Identity warnings: 0.

| Suite / labels / mode / kind:variant | Pairs | Setter ms | Sync flush ms | Direct µs | Raster µs | Host screenshot ms |
|---|---:|---|---|---|---|---|
| paired-smoke / 1 / fill-all / text:ascii | 1 | 0.02 [0.02, 0.02] → 0.01 [0.01, 0.01]; -50% | 0.08 [0.08, 0.08] → 0.09 [0.09, 0.09]; +12.5% | 57 [57, 57] → 9 [9, 9]; -84.2% | 48 [48, 48] → 51 [51, 51]; +6.25% | 15.05 [15.05, 15.05] → 15.49 [15.49, 15.49]; +2.95% |
| paired-smoke / 200 / fill-all / text:ascii | 1 | 0.09 [0.09, 0.09] → 0.09 [0.09, 0.09]; +0% | 0.99 [0.99, 0.99] → 0.97 [0.97, 0.97]; -2.02% | 4644 [4644, 4644] → 356 [356, 356]; -92.3% | 4776 [4776, 4776] → 4453 [4453, 4453]; -6.76% | 16.53 [16.53, 16.53] → 16.63 [16.63, 16.63]; +0.617% |
| paired-scaling / 0 / fill-one / text:ascii | 2 | 0.005 [0, 0.01] → 0.005 [0, 0.01]; +0% (1 defined pairs) | 0.025 [0.02, 0.03] → 0.03 [0.02, 0.04]; +16.7% | 0 [0, 0] → 0 [0, 0]; undefined | 0 [0, 0] → 0 [0, 0]; undefined | 14.26 [14.17, 14.35] → 14.48 [14.35, 14.62]; +1.54% |
| paired-scaling / 0 / text-one / text:ascii | 2 | 0.01 [0.01, 0.01] → 0.01 [0.01, 0.01]; +7.11e-11% | 0.03 [0.03, 0.03] → 0.035 [0.03, 0.04]; +16.7% | 0 [0, 0] → 0 [0, 0]; undefined | 0 [0, 0] → 0 [0, 0]; undefined | 14.37 [14.36, 14.37] → 14.39 [14.27, 14.51]; +0.179% |
| paired-scaling / 0 / transform-one / text:ascii | 2 | 0.01 [0.01, 0.01] → 0.01 [0.01, 0.01]; -7.11e-11% | 0.035 [0.03, 0.04] → 0.035 [0.03, 0.04]; -1.78e-11% | 0 [0, 0] → 0 [0, 0]; undefined | 0 [0, 0] → 0 [0, 0]; undefined | 14.43 [14.35, 14.51] → 14.35 [14.32, 14.39]; -0.522% |
| paired-scaling / 0 / unchanged / text:ascii | 2 | 0 [0, 0] → 0.005 [0, 0.01]; undefined | 0.03 [0.02, 0.04] → 0.035 [0.03, 0.04]; +37.5% | 0 [0, 0] → 0 [0, 0]; undefined | 0 [0, 0] → 0 [0, 0]; undefined | 14.73 [14.45, 15] → 14.57 [14.35, 14.78]; -1.09% |
| paired-scaling / 1 / fill-one / text:ascii | 2 | 0.02 [0.02, 0.02] → 0.02 [0.02, 0.02]; +7.11e-11% | 0.125 [0.1, 0.15] → 0.135 [0.12, 0.15]; +10% | 108 [91, 125] → 20.5 [19, 22]; -80.8% | 54 [48, 60] → 56 [50, 62]; +3.75% | 14.62 [14.46, 14.79] → 14.84 [14.69, 14.99]; +1.47% |
| paired-scaling / 1 / text-one / text:ascii | 2 | 0.035 [0.03, 0.04] → 0.03 [0.03, 0.03]; -12.5% | 0.205 [0.19, 0.22] → 0.185 [0.16, 0.21]; -10.2% | 86.5 [68, 105] → 79 [68, 90]; -7.14% | 54 [46, 62] → 54.5 [48, 61]; +1.37% | 14.8 [14.56, 15.03] → 14.72 [14.6, 14.85]; -0.493% |
| paired-scaling / 1 / transform-one / text:ascii | 2 | 0.02 [0.01, 0.03] → 0.015 [0.01, 0.02]; -16.7% | 0.11 [0.08, 0.14] → 0.105 [0.08, 0.13]; -3.57% | 31.5 [23, 40] → 12 [9, 15]; -61.7% | 55.5 [53, 58] → 58 [54, 62]; +4.39% | 15.28 [14.95, 15.6] → 15.09 [14.81, 15.37]; -1.22% |
| paired-scaling / 1 / unchanged / text:ascii | 2 | 0.005 [0, 0.01] → 0.005 [0, 0.01]; -100% (1 defined pairs) | 0.06 [0.06, 0.06] → 0.065 [0.06, 0.07]; +8.33% | 0 [0, 0] → 0 [0, 0]; undefined | 0 [0, 0] → 0 [0, 0]; undefined | 14.38 [14.36, 14.41] → 14.51 [14.47, 14.56]; +0.892% |
| paired-scaling / 10 / fill-one / text:ascii | 2 | 0.015 [0.01, 0.02] → 0.02 [0.02, 0.02]; +50% | 0.145 [0.12, 0.17] → 0.16 [0.16, 0.16]; +13.7% | 100.5 [76, 125] → 22.5 [22, 23]; -76.3% | 59 [54, 64] → 58 [52, 64]; -1.85% | 14.47 [13.48, 15.46] → 14.7 [14.64, 14.77]; +2.13% |
| paired-scaling / 10 / text-one / text:ascii | 2 | 0.02 [0.02, 0.02] → 0.03 [0.03, 0.03]; +50% | 0.23 [0.21, 0.25] → 0.24 [0.22, 0.26]; +4.38% | 84 [75, 93] → 87 [78, 96]; +3.61% | 58 [55, 61] → 55 [49, 61]; -5.45% | 14.86 [14.65, 15.07] → 14.89 [14.68, 15.1]; +0.181% |
| paired-scaling / 10 / transform-one / text:ascii | 2 | 0.02 [0.02, 0.02] → 0.015 [0.01, 0.02]; -25% | 0.15 [0.14, 0.16] → 0.145 [0.11, 0.18]; -4.46% | 36 [33, 39] → 14.5 [11, 18]; -60.3% | 58 [52, 64] → 52.5 [46, 59]; -9.68% | 14.78 [14.7, 14.87] → 14.67 [14.37, 14.97]; -0.805% |
| paired-scaling / 10 / unchanged / text:ascii | 2 | 0 [0, 0] → 0.005 [0, 0.01]; undefined | 0.08 [0.07, 0.09] → 0.09 [0.09, 0.09]; +14.3% | 0 [0, 0] → 0 [0, 0]; undefined | 0 [0, 0] → 0 [0, 0]; undefined | 14.73 [14.63, 14.83] → 15.2 [14.74, 15.66]; +3.18% |
| paired-scaling / 100 / fill-one / text:ascii | 2 | 0.02 [0.02, 0.02] → 0.025 [0.02, 0.03]; +25% | 0.425 [0.42, 0.43] → 0.4 [0.39, 0.41]; -5.9% | 132.5 [126, 139] → 38 [38, 38]; -71.3% | 70.5 [67, 74] → 65 [61, 69]; -7.29% | 15.47 [15.44, 15.5] → 15.03 [14.52, 15.53]; -2.86% |
| paired-scaling / 100 / text-one / text:ascii | 2 | 0.03 [0.03, 0.03] → 0.025 [0.02, 0.03]; -16.7% | 0.51 [0.51, 0.51] → 0.495 [0.48, 0.51]; -2.94% | 115.5 [115, 116] → 108 [108, 108]; -6.49% | 72.5 [71, 74] → 69 [68, 70]; -4.82% | 15.77 [15.7, 15.83] → 15.57 [15.49, 15.65]; -1.25% |
| paired-scaling / 100 / transform-one / text:ascii | 2 | 0.025 [0.02, 0.03] → 0.02 [0.02, 0.02]; -16.7% | 0.405 [0.4, 0.41] → 0.415 [0.41, 0.42]; +2.47% | 54.5 [49, 60] → 31 [30, 32]; -42.3% | 69.5 [69, 70] → 67.5 [67, 68]; -2.88% | 15.51 [15.36, 15.65] → 15.55 [15.49, 15.61]; +0.289% |
| paired-scaling / 100 / unchanged / text:ascii | 2 | 0.005 [0, 0.01] → 0 [0, 0]; -100% (1 defined pairs) | 0.34 [0.34, 0.34] → 0.34 [0.34, 0.34]; +0% | 0 [0, 0] → 0 [0, 0]; undefined | 0 [0, 0] → 0 [0, 0]; undefined | 15.29 [15.23, 15.34] → 15.17 [15.13, 15.21]; -0.755% |
| paired-scaling / 1000 / fill-one / text:ascii | 2 | 0.025 [0.02, 0.03] → 0.03 [0.03, 0.03]; +25% | 2.895 [2.89, 2.9] → 3.06 [2.94, 3.18]; +5.69% | 304.5 [295, 314] → 216 [203, 229]; -29.1% | 94 [88, 100] → 130 [130, 130]; +38.9% | 30.13 [29.69, 30.57] → 30.37 [30.32, 30.41]; +0.81% |
| paired-scaling / 1000 / text-one / text:ascii | 2 | 0.03 [0.03, 0.03] → 0.03 [0.03, 0.03]; +1.8e-22% | 3.075 [3.03, 3.12] → 3.165 [3.14, 3.19]; +2.96% | 276.5 [274, 279] → 313.5 [294, 333]; +13.5% | 101.5 [101, 102] → 101.5 [100, 103]; +0.00971% | 30.25 [30.17, 30.34] → 30.99 [30.51, 31.47]; +2.44% |
| paired-scaling / 1000 / transform-one / text:ascii | 2 | 0.03 [0.03, 0.03] → 0.03 [0.03, 0.03]; +9.47e-11% | 2.96 [2.95, 2.97] → 2.92 [2.92, 2.92]; -1.35% | 252 [245, 259] → 219.5 [208, 231]; -13% | 106.5 [103, 110] → 129 [114, 144]; +21.7% | 30.31 [30.26, 30.36] → 30.16 [29.94, 30.37]; -0.503% |
| paired-scaling / 1000 / unchanged / text:ascii | 2 | 0.005 [0, 0.01] → 0.005 [0, 0.01]; -100% (1 defined pairs) | 2.845 [2.84, 2.85] → 2.86 [2.86, 2.86]; +0.528% | 0 [0, 0] → 0 [0, 0]; undefined | 0 [0, 0] → 0 [0, 0]; undefined | 22.23 [22.12, 22.34] → 22.31 [22.13, 22.49]; +0.379% |
| paired-redraw / 200 / fill-all / text:ascii | 3 | 0.1 [0.1, 0.11] → 0.1 [0.1, 0.11]; +0% | 1 [1, 1.03] → 1.03 [0.99, 1.29]; +3% | 4841 [4812, 4884] → 382 [356, 423]; -92.1% | 4775 [4770, 4926] → 4725 [4703, 4872]; -1.4% | 16.84 [16.77, 16.99] → 16.94 [16.63, 17.19]; +1.03% |
| paired-redraw / 200 / group-transform / text:ascii | 3 | 0.02 [0.02, 0.02] → 0.02 [0.02, 0.02]; +0% | 0.74 [0.72, 0.76] → 0.75 [0.74, 0.77]; +1.35% | 39 [39, 41] → 42 [41, 44]; +7.69% | 4753 [4744, 4815] → 4798 [4785, 4827]; +1.14% | 16.46 [16.41, 16.61] → 16.57 [16.39, 16.73]; +0.659% |
| paired-redraw / 200 / noop-fill / text:ascii | 3 | 0.09 [0.09, 0.11] → 0.11 [0.1, 0.11]; +11.1% | 0.95 [0.93, 0.96] → 0.95 [0.94, 1]; -1.04% | 989 [983, 1025] → 116 [116, 121]; -88.2% | 6 [6, 6] → 6 [6, 6]; +0% | 16.19 [16.15, 16.39] → 16.59 [16.52, 16.68]; +2.31% |
| paired-redraw / 200 / transform-all / text:ascii | 3 | 0.11 [0.11, 0.12] → 0.11 [0.11, 0.11]; +0% | 1.02 [1, 1.04] → 1.04 [1.02, 1.05]; +2.73e-12% | 1034 [1029, 1056] → 130 [127, 140]; -87.4% | 4767 [4738, 4769] → 4762 [4756, 4767]; -0.105% | 16.83 [16.82, 16.91] → 16.82 [16.82, 16.95]; -0.0364% |
| paired-redraw / 200 / unchanged / text:ascii | 3 | 0 [0, 0] → 0.01 [0, 0.01]; undefined | 0.63 [0.6, 0.63] → 0.63 [0.6, 0.63]; -4.51e-12% | 0 [0, 0] → 0 [0, 0]; undefined | 0 [0, 0] → 0 [0, 0]; undefined | 16.03 [15.73, 16.17] → 16.08 [15.91, 16.29]; +1.59% |
| paired-rect / 200 / fill-all / rect:ascii | 2 | 0.125 [0.12, 0.13] → 0.115 [0.11, 0.12]; -7.69% | 0.51 [0.46, 0.56] → 0.445 [0.44, 0.45]; -12% | 59 [57, 61] → 62 [61, 63]; +5.15% | 226.5 [226, 227] → 228 [221, 235]; +0.656% | 15.49 [15.41, 15.57] → 15.33 [15.3, 15.36]; -1.02% |
| paired-rect / 200 / noop-fill / rect:ascii | 2 | 0.13 [0.12, 0.14] → 0.12 [0.12, 0.12]; -7.14% | 0.42 [0.42, 0.42] → 0.4 [0.39, 0.41]; -4.76% | 51.5 [48, 55] → 49.5 [49, 50]; -3.5% | 6 [6, 6] → 5.5 [5, 6]; -8.33% | 15.23 [15.15, 15.31] → 15.05 [14.94, 15.16]; -1.21% |
| paired-rect / 200 / unchanged / rect:ascii | 2 | 0 [0, 0] → 0.01 [0.01, 0.01]; undefined | 0.055 [0.04, 0.07] → 0.08 [0.08, 0.08]; +57.1% | 0 [0, 0] → 0 [0, 0]; undefined | 0 [0, 0] → 0 [0, 0]; undefined | 14.67 [14.48, 14.85] → 14.61 [14.55, 14.68]; -0.346% |
| paired-bidi / 200 / fill-all / text:bidi | 2 | 0.105 [0.1, 0.11] → 0.1 [0.1, 0.1]; -4.55% | 1.02 [0.95, 1.09] → 1.075 [1.04, 1.11]; +6.13% | 7390 [7155, 7626] → 422.5 [411, 434]; -94.3% | 5312 [5141, 5483] → 5424 [5408, 5441]; +2.23% | 23.5 [18.81, 28.19] → 17.06 [17.05, 17.06]; -24.4% |
| paired-bidi / 200 / text-one / text:bidi | 2 | 0.025 [0.02, 0.03] → 0.025 [0.02, 0.03]; +8.33% | 0.815 [0.81, 0.82] → 0.83 [0.82, 0.84]; +1.84% | 142.5 [134, 151] → 149.5 [139, 160]; +4.85% | 79 [79, 79] → 133 [80, 186]; +68.4% | 16.49 [16.43, 16.55] → 16.54 [16.42, 16.66]; +0.327% |
| paired-nested / 200 / fill-all / text:nested | 2 | 0.105 [0.1, 0.11] → 0.11 [0.11, 0.11]; +5% | 1.195 [1.11, 1.28] → 1.48 [1.25, 1.71]; +25.9% | 5300 [5016, 5583] → 5736 [5594, 5878]; +8.69% | 4218 [4100, 4335] → 4500 [4447, 4553]; +6.82% | 16.87 [16.48, 17.26] → 17.36 [17.19, 17.52]; +2.93% |
| paired-nested / 200 / text-one / text:nested | 2 | 0.035 [0.03, 0.04] → 0.04 [0.04, 0.04]; +16.7% | 0.86 [0.86, 0.86] → 0.88 [0.86, 0.9]; +2.33% | 131 [130, 132] → 139 [131, 147]; +6.07% | 71.5 [71, 72] → 65 [63, 67]; -9.07% | 16.28 [16.27, 16.3] → 16.37 [16.31, 16.42]; +0.51% |

First-load preparation is measured through the first screenshot, before warmup mutations.

| Case | Initial direct µs | Initial raster µs | Initial direct calls | Initial raster calls |
|---|---|---|---|---|
| paired-smoke / 1 / fill-all / text:ascii | 3338 [3338, 3338] → 3393 [3393, 3393]; +1.65% | 1e+04 [1e+04, 1e+04] → 1.269e+04 [1.269e+04, 1.269e+04]; +26.9% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-smoke / 200 / fill-all / text:ascii | 1.551e+04 [1.551e+04, 1.551e+04] → 8593 [8593, 8593]; -44.6% | 1.47e+04 [1.47e+04, 1.47e+04] → 1.282e+04 [1.282e+04, 1.282e+04]; -12.8% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-scaling / 0 / fill-one / text:ascii | 14 [14, 14] → 16 [15, 17]; +14.3% | 0 [0, 0] → 0 [0, 0]; undefined | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-scaling / 0 / text-one / text:ascii | 14 [13, 15] → 16.5 [16, 17]; +18.7% | 0 [0, 0] → 0 [0, 0]; undefined | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-scaling / 0 / transform-one / text:ascii | 14 [14, 14] → 16 [16, 16]; +14.3% | 0 [0, 0] → 0 [0, 0]; undefined | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-scaling / 0 / unchanged / text:ascii | 51.5 [14, 89] → 16 [15, 17]; -36.9% | 0 [0, 0] → 0 [0, 0]; undefined | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-scaling / 1 / fill-one / text:ascii | 3480 [3208, 3753] → 3723 [3337, 4109]; +6.75% | 1.284e+04 [1.227e+04, 1.341e+04] → 1.216e+04 [1.192e+04, 1.241e+04]; -4.98% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-scaling / 1 / text-one / text:ascii | 3608 [3311, 3906] → 3436 [3262, 3610]; -4.53% | 1.152e+04 [9865, 1.316e+04] → 1.272e+04 [1.233e+04, 1.311e+04]; +12.3% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-scaling / 1 / transform-one / text:ascii | 3479 [3394, 3564] → 3608 [3516, 3701]; +3.72% | 1.275e+04 [1.263e+04, 1.287e+04] → 1.282e+04 [1.269e+04, 1.295e+04]; +0.568% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-scaling / 1 / unchanged / text:ascii | 4182 [3472, 4892] → 4098 [3457, 4738]; -1.79% | 1.285e+04 [1.278e+04, 1.293e+04] → 1.302e+04 [1.291e+04, 1.312e+04]; +1.26% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-scaling / 10 / fill-one / text:ascii | 3856 [3671, 4042] → 3654 [3339, 3970]; -5.41% | 1.275e+04 [1.262e+04, 1.289e+04] → 1.146e+04 [9913, 1.3e+04]; -10.3% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-scaling / 10 / text-one / text:ascii | 3680 [3465, 3894] → 3833 [3638, 4028]; +4.22% | 1.134e+04 [9883, 1.279e+04] → 1.267e+04 [1.233e+04, 1.302e+04]; +13.3% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-scaling / 10 / transform-one / text:ascii | 3980 [3777, 4183] → 3778 [3465, 4091]; -5.23% | 1.27e+04 [1.259e+04, 1.28e+04] → 1.261e+04 [1.239e+04, 1.282e+04]; -0.716% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-scaling / 10 / unchanged / text:ascii | 3782 [3674, 3889] → 3934 [3749, 4119]; +3.98% | 1.185e+04 [1.068e+04, 1.302e+04] → 1.281e+04 [1.278e+04, 1.283e+04]; +9.1% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-scaling / 100 / fill-one / text:ascii | 6233 [6152, 6314] → 6073 [5879, 6267]; -2.59% | 1.308e+04 [1.301e+04, 1.314e+04] → 1.177e+04 [1.1e+04, 1.254e+04]; -9.99% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-scaling / 100 / text-one / text:ascii | 6118 [6105, 6130] → 6163 [6102, 6224]; +0.746% | 1.292e+04 [1.29e+04, 1.293e+04] → 1.298e+04 [1.286e+04, 1.309e+04]; +0.444% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-scaling / 100 / transform-one / text:ascii | 6258 [6034, 6481] → 6046 [6022, 6071]; -3.26% | 1.296e+04 [1.29e+04, 1.302e+04] → 1.289e+04 [1.286e+04, 1.292e+04]; -0.535% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-scaling / 100 / unchanged / text:ascii | 6074 [5951, 6197] → 6152 [5968, 6336]; +1.39% | 1.293e+04 [1.291e+04, 1.296e+04] → 1.289e+04 [1.278e+04, 1.3e+04]; -0.319% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-scaling / 1000 / fill-one / text:ascii | 2.8e+04 [2.753e+04, 2.846e+04] → 2.941e+04 [2.895e+04, 2.986e+04]; +5.09% | 2.559e+04 [2.535e+04, 2.583e+04] → 2.575e+04 [2.541e+04, 2.61e+04]; +0.639% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-scaling / 1000 / text-one / text:ascii | 2.795e+04 [2.784e+04, 2.807e+04] → 2.841e+04 [2.828e+04, 2.853e+04]; +1.63% | 2.559e+04 [2.549e+04, 2.569e+04] → 2.582e+04 [2.568e+04, 2.596e+04]; +0.9% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-scaling / 1000 / transform-one / text:ascii | 3.084e+04 [2.845e+04, 3.324e+04] → 2.82e+04 [2.797e+04, 2.842e+04]; -7.97% | 2.559e+04 [2.554e+04, 2.564e+04] → 2.569e+04 [2.565e+04, 2.573e+04]; +0.397% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-scaling / 1000 / unchanged / text:ascii | 2.831e+04 [2.82e+04, 2.842e+04] → 2.818e+04 [2.808e+04, 2.828e+04]; -0.444% | 2.558e+04 [2.536e+04, 2.58e+04] → 2.552e+04 [2.548e+04, 2.557e+04]; -0.207% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-redraw / 200 / fill-all / text:ascii | 8802 [8638, 8905] → 8875 [8436, 8944]; +0.438% | 1.31e+04 [1.302e+04, 1.314e+04] → 1.302e+04 [1.285e+04, 1.372e+04]; -0.656% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-redraw / 200 / group-transform / text:ascii | 8749 [8631, 9159] → 9217 [8597, 9949]; +0.633% | 1.308e+04 [1.3e+04, 1.347e+04] → 1.32e+04 [1.278e+04, 1.351e+04]; -1.71% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-redraw / 200 / noop-fill / text:ascii | 8701 [8541, 8721] → 8871 [8772, 8909]; +2.16% | 1.306e+04 [1.297e+04, 1.306e+04] → 1.304e+04 [1.292e+04, 1.314e+04]; -0.146% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-redraw / 200 / transform-all / text:ascii | 8751 [8708, 8868] → 8659 [8382, 8784]; -2.36% | 1.301e+04 [1.286e+04, 1.302e+04] → 1.306e+04 [1.285e+04, 1.321e+04]; +0.261% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-redraw / 200 / unchanged / text:ascii | 8829 [8004, 8833] → 8838 [8760, 8946]; +1.33% | 1.307e+04 [1.241e+04, 1.31e+04] → 1.133e+04 [1.073e+04, 1.298e+04]; -13.3% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-rect / 200 / fill-all / rect:ascii | 134.5 [87, 182] → 189 [88, 290]; +30.2% | 1.324e+04 [1.302e+04, 1.345e+04] → 1.362e+04 [1.263e+04, 1.461e+04]; +2.79% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-rect / 200 / noop-fill / rect:ascii | 83 [80, 86] → 139 [84, 194]; +70.1% | 1.282e+04 [1.275e+04, 1.288e+04] → 1.278e+04 [1.272e+04, 1.283e+04]; -0.311% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-rect / 200 / unchanged / rect:ascii | 81 [80, 82] → 87.5 [84, 91]; +7.99% | 1.256e+04 [1.23e+04, 1.283e+04] → 1.293e+04 [1.291e+04, 1.294e+04]; +2.93% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-bidi / 200 / fill-all / text:bidi | 1.38e+04 [1.308e+04, 1.452e+04] → 1.338e+04 [1.303e+04, 1.373e+04]; -2.9% | 5604 [5602, 5607] → 5699 [5628, 5770]; +1.69% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-bidi / 200 / text-one / text:bidi | 1.254e+04 [1.234e+04, 1.274e+04] → 1.323e+04 [1.306e+04, 1.34e+04]; +5.51% | 5672 [5608, 5735] → 5706 [5644, 5768]; +0.633% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-nested / 200 / fill-all / text:nested | 1.158e+04 [1.131e+04, 1.185e+04] → 9874 [9427, 1.032e+04]; -14.8% | 1.291e+04 [1.24e+04, 1.341e+04] → 1.327e+04 [1.28e+04, 1.375e+04]; +3.15% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |
| paired-nested / 200 / text-one / text:nested | 9341 [9318, 9364] → 9485 [9424, 9546]; +1.54% | 1.279e+04 [1.275e+04, 1.282e+04] → 1.291e+04 [1.289e+04, 1.293e+04]; +0.955% | 1 [1, 1] → 1 [1, 1]; +0% | 1 [1, 1] → 1 [1, 1]; +0% |

Drawing call counts below summarize individual timed samples; each original array is retained in JSON. Missing arrays remain unknown; a recorded count of zero means no calls for that sample.

| Case | Direct calls per sample (before → after) | Raster calls per sample (before → after) |
|---|---|---|
| paired-smoke / 1 / fill-all / text:ascii | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-smoke / 200 / fill-all / text:ascii | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-scaling / 0 / fill-one / text:ascii | 0 [0, 0] → 0 [0, 0] | 0 [0, 0] → 0 [0, 0] |
| paired-scaling / 0 / text-one / text:ascii | 0 [0, 0] → 0 [0, 0] | 0 [0, 0] → 0 [0, 0] |
| paired-scaling / 0 / transform-one / text:ascii | 0 [0, 0] → 0 [0, 0] | 0 [0, 0] → 0 [0, 0] |
| paired-scaling / 0 / unchanged / text:ascii | 0 [0, 0] → 0 [0, 0] | 0 [0, 0] → 0 [0, 0] |
| paired-scaling / 1 / fill-one / text:ascii | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-scaling / 1 / text-one / text:ascii | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-scaling / 1 / transform-one / text:ascii | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-scaling / 1 / unchanged / text:ascii | 0 [0, 0] → 0 [0, 0] | 0 [0, 0] → 0 [0, 0] |
| paired-scaling / 10 / fill-one / text:ascii | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-scaling / 10 / text-one / text:ascii | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-scaling / 10 / transform-one / text:ascii | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-scaling / 10 / unchanged / text:ascii | 0 [0, 0] → 0 [0, 0] | 0 [0, 0] → 0 [0, 0] |
| paired-scaling / 100 / fill-one / text:ascii | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-scaling / 100 / text-one / text:ascii | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-scaling / 100 / transform-one / text:ascii | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-scaling / 100 / unchanged / text:ascii | 0 [0, 0] → 0 [0, 0] | 0 [0, 0] → 0 [0, 0] |
| paired-scaling / 1000 / fill-one / text:ascii | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-scaling / 1000 / text-one / text:ascii | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-scaling / 1000 / transform-one / text:ascii | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-scaling / 1000 / unchanged / text:ascii | 0 [0, 0] → 0 [0, 0] | 0 [0, 0] → 0 [0, 0] |
| paired-redraw / 200 / fill-all / text:ascii | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-redraw / 200 / group-transform / text:ascii | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-redraw / 200 / noop-fill / text:ascii | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-redraw / 200 / transform-all / text:ascii | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-redraw / 200 / unchanged / text:ascii | 0 [0, 0] → 0 [0, 0] | 0 [0, 0] → 0 [0, 0] |
| paired-rect / 200 / fill-all / rect:ascii | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-rect / 200 / noop-fill / rect:ascii | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-rect / 200 / unchanged / rect:ascii | 0 [0, 0] → 0 [0, 0] | 0 [0, 0] → 0 [0, 0] |
| paired-bidi / 200 / fill-all / text:bidi | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-bidi / 200 / text-one / text:bidi | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-nested / 200 / fill-all / text:nested | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |
| paired-nested / 200 / text-one / text:nested | 1 [1, 1] → 1 [1, 1] | 1 [1, 1] → 1 [1, 1] |

## Correctness mismatches

- `{"input": 1, "suite": "paired-scaling", "case": [1, 100, "text-one", "text", "ascii"], "check": "before_fresh", "value": {"same_size": true, "changed_pixels": 122, "bounds": [5, 37, 937, 47]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [1, 100, "text-one", "text", "ascii"], "check": "after_fresh", "value": {"same_size": true, "changed_pixels": 122, "bounds": [5, 37, 937, 47]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [1, 100, "fill-one", "text", "ascii"], "check": "before_fresh", "value": {"same_size": true, "changed_pixels": 120, "bounds": [18, 37, 937, 47]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [1, 100, "fill-one", "text", "ascii"], "check": "after_fresh", "value": {"same_size": true, "changed_pixels": 120, "bounds": [18, 37, 937, 47]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [1, 100, "transform-one", "text", "ascii"], "check": "before_fresh", "value": {"same_size": true, "changed_pixels": 110, "bounds": [32, 37, 937, 47]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [1, 100, "transform-one", "text", "ascii"], "check": "after_fresh", "value": {"same_size": true, "changed_pixels": 110, "bounds": [32, 37, 937, 47]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [1, 1000, "text-one", "text", "ascii"], "check": "before_fresh", "value": {"same_size": true, "changed_pixels": 150, "bounds": [5, 366, 946, 376]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [1, 1000, "text-one", "text", "ascii"], "check": "after_fresh", "value": {"same_size": true, "changed_pixels": 150, "bounds": [5, 366, 946, 376]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [1, 1000, "fill-one", "text", "ascii"], "check": "before_fresh", "value": {"same_size": true, "changed_pixels": 152, "bounds": [5, 366, 946, 376]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [1, 1000, "fill-one", "text", "ascii"], "check": "after_fresh", "value": {"same_size": true, "changed_pixels": 152, "bounds": [5, 366, 946, 376]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [1, 1000, "transform-one", "text", "ascii"], "check": "before_fresh", "value": {"same_size": true, "changed_pixels": 137, "bounds": [6, 366, 946, 375]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [1, 1000, "transform-one", "text", "ascii"], "check": "after_fresh", "value": {"same_size": true, "changed_pixels": 137, "bounds": [6, 366, 946, 375]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [2, 1000, "transform-one", "text", "ascii"], "check": "before_fresh", "value": {"same_size": true, "changed_pixels": 137, "bounds": [6, 366, 946, 375]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [2, 1000, "transform-one", "text", "ascii"], "check": "after_fresh", "value": {"same_size": true, "changed_pixels": 137, "bounds": [6, 366, 946, 375]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [2, 1000, "fill-one", "text", "ascii"], "check": "before_fresh", "value": {"same_size": true, "changed_pixels": 152, "bounds": [5, 366, 946, 376]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [2, 1000, "fill-one", "text", "ascii"], "check": "after_fresh", "value": {"same_size": true, "changed_pixels": 152, "bounds": [5, 366, 946, 376]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [2, 1000, "text-one", "text", "ascii"], "check": "before_fresh", "value": {"same_size": true, "changed_pixels": 150, "bounds": [5, 366, 946, 376]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [2, 1000, "text-one", "text", "ascii"], "check": "after_fresh", "value": {"same_size": true, "changed_pixels": 150, "bounds": [5, 366, 946, 376]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [2, 100, "transform-one", "text", "ascii"], "check": "before_fresh", "value": {"same_size": true, "changed_pixels": 110, "bounds": [32, 37, 937, 47]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [2, 100, "transform-one", "text", "ascii"], "check": "after_fresh", "value": {"same_size": true, "changed_pixels": 110, "bounds": [32, 37, 937, 47]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [2, 100, "fill-one", "text", "ascii"], "check": "before_fresh", "value": {"same_size": true, "changed_pixels": 120, "bounds": [18, 37, 937, 47]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [2, 100, "fill-one", "text", "ascii"], "check": "after_fresh", "value": {"same_size": true, "changed_pixels": 120, "bounds": [18, 37, 937, 47]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [2, 100, "text-one", "text", "ascii"], "check": "before_fresh", "value": {"same_size": true, "changed_pixels": 122, "bounds": [5, 37, 937, 47]}}`
- `{"input": 1, "suite": "paired-scaling", "case": [2, 100, "text-one", "text", "ascii"], "check": "after_fresh", "value": {"same_size": true, "changed_pixels": 122, "bounds": [5, 37, 937, 47]}}`
- `{"input": 4, "suite": "paired-bidi", "case": [1, 200, "text-one", "text", "bidi"], "check": "before_fresh", "value": {"same_size": true, "changed_pixels": 100, "bounds": [6, 74, 921, 84]}}`
- `{"input": 4, "suite": "paired-bidi", "case": [1, 200, "text-one", "text", "bidi"], "check": "after_fresh", "value": {"same_size": true, "changed_pixels": 100, "bounds": [6, 74, 921, 84]}}`
- `{"input": 4, "suite": "paired-bidi", "case": [2, 200, "text-one", "text", "bidi"], "check": "before_fresh", "value": {"same_size": true, "changed_pixels": 100, "bounds": [6, 74, 921, 84]}}`
- `{"input": 4, "suite": "paired-bidi", "case": [2, 200, "text-one", "text", "bidi"], "check": "after_fresh", "value": {"same_size": true, "changed_pixels": 100, "bounds": [6, 74, 921, 84]}}`
- `{"input": 5, "suite": "paired-nested", "case": [1, 200, "text-one", "text", "nested"], "check": "before_fresh", "value": {"same_size": true, "changed_pixels": 122, "bounds": [5, 74, 946, 84]}}`
- `{"input": 5, "suite": "paired-nested", "case": [1, 200, "text-one", "text", "nested"], "check": "after_fresh", "value": {"same_size": true, "changed_pixels": 122, "bounds": [5, 74, 946, 84]}}`
- `{"input": 5, "suite": "paired-nested", "case": [2, 200, "text-one", "text", "nested"], "check": "before_fresh", "value": {"same_size": true, "changed_pixels": 122, "bounds": [5, 74, 946, 84]}}`
- `{"input": 5, "suite": "paired-nested", "case": [2, 200, "text-one", "text", "nested"], "check": "after_fresh", "value": {"same_size": true, "changed_pixels": 122, "bounds": [5, 74, 946, 84]}}`

## Unknown correctness checks

None.

## Identity warnings

None.

## Missing comparison inputs

None.
