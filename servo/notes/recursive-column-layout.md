# Recursive column layout

Apply the seven changes from `columnbreaks` through `columnedges` together after `formorder`. The first change replaces the placement of flex lines and floats. Later changes restore and extend support for fragmented containers. The integration keeps the existing column restyle and painting behavior and uses the unbroken rectangle of a split background once.

## macOS comparison after form ordering

All rows compare the same 3,141 WPT URLs on macOS arm64. The last row measures the complete batch.

| Comparison | Passing URLs | URL gains / losses | Assertion gains / losses |
| --- | ---: | ---: | ---: |
| [`formorder` to `columnbreaks`](../results/batches/formorder-columnbreaks-3141.json.gz) | 1,413 to 1,498 | +265 / −180 | +51 / −8 |
| [`columnbreaks` to `columnflexgrid`](../results/batches/columnbreaks-columnflexgrid-3141.json.gz) | 1,498 to 2,039 | +541 / −0 | +61 / −0 |
| [`columnflexgrid` to `columntables`](../results/batches/columnflexgrid-columntables-3141.json.gz) | 2,039 to 2,160 | +121 / −0 | +84 / −0 |
| [`columntables` to `columnnested`](../results/batches/columntables-columnnested-3141.json.gz) | 2,160 to 2,237 | +77 / −0 | +20 / −0 |
| [`columnnested` to `columnspanners`](../results/batches/columnnested-columnspanners-3141.json.gz) | 2,237 to 2,272 | +35 / −0 | +6 / −0 |
| [`columnspanners` to `floatceiling`](../results/batches/columnspanners-floatceiling-3141.json.gz) | 2,272 to 2,275 | +3 / −0 | +0 / −0 |
| [`floatceiling` to `columnedges`](../results/batches/floatceiling-columnedges-3141.json.gz) | 2,275 to 2,285 | +11 / −1 | +0 / −1 |
| [`formorder` to `columnedges`](../results/batches/formorder-columnedges.json.gz) | 1,413 to 2,285 | +873 / −1 | +214 / −1 |

The peer counts compare `formorder` with `columnedges` on this selection. Both and either refer to Firefox and Safari.

| Peer passes | Before | After | Gains / losses |
| --- | ---: | ---: | ---: |
| Firefox | 1,165 / 1,700 | 1,588 / 1,700 | +423 / −0 |
| Safari | 1,119 / 1,614 | 1,535 / 1,614 | +416 / −0 |
| Both | 1,010 / 1,298 | 1,251 / 1,298 | +241 / −0 |
| Either | 1,274 / 2,016 | 1,872 / 2,016 | +598 / −0 |
| Chrome and Safari | 1,076 / 1,533 | 1,458 / 1,533 | +382 / −0 |

Both builds passed all 40 [form ordering checks](../bench/form-order.html) and all 1,746 [paint samples](../bench/column-slice.html) with no layout errors. The `columnedges` build matched the alignment reference and the first twelve trim references pixel for pixel.

All 180 URL passes and eight assertion passes lost temporarily at `columnbreaks` had returned by `columnedges`. After `columnspanners`, four baseline references still failed. The `floatceiling` fix restored `align-content-block-overflow-000`. The `columnedges` fix restored `text-box-trim-multicol-009`, `-010` and `-012`. The final build retained all 33 earlier flex and float gains.

The eight builds timed out on the same two pages, `spanner-in-inline-filter-005` and `column-count-crash.https`. None crashed.

The one lost URL and assertion both came from the first `align-content: normal` check in `align-content-multicol.html`. The check expected 10 pixels and got 11 on `columnedges`. The original measurement stays in the complete comparison above.

A separate check served the same unmodified page locally and opened it in a fresh Servo process for each visit. The order of the three builds rotated. All 32 assertions passed on each of 12 visits per build for `formorder`, `floatceiling` and `columnedges`.

In three repeats of the 24-page set, the alignment page passed on both builds every time. Ten pages gained a pass in every comparison, including eight trim pages and two balancing pages. Both builds still failed the trim cases with spanners, `text-box-trim-multicol-013` and `-014`.

Of the five form and iframe controls, the validity, radio and range pages passed every time. The cross-origin iframe preservation page failed once on `formorder`. Removing the iframe with `innerHTML` produced zero load events instead of one. The picker timed out once on each build after WebDriver returned HTTP 400.

The 18-page layout selection ran three times on each of the eight builds. The alignment page passed all 24 runs. Comparing `formorder` with `columnedges` reproduced the same ten gains and the same two outstanding trim failures in all three rounds.

On both builds in the single-worker comparison, the picker passed alone. When the range page ran first on the same worker, the range page passed and the picker timed out after WebDriver rejected an action sequence with HTTP 400. Neither test crashed.

### 24 layout, form and iframe pages

| Stages | Repeat 1 | Repeat 2 | Repeat 3 |
| --- | ---: | ---: | ---: |
| `formorder` to `columnedges` | [1](../results/batches/formorder-columnedges-repeat-1.json.gz) | [2](../results/batches/formorder-columnedges-repeat-2.json.gz) | [3](../results/batches/formorder-columnedges-repeat-3.json.gz) |

### 18 alignment, trimming and balancing pages

| Stages | Repeat 1 | Repeat 2 | Repeat 3 |
| --- | ---: | ---: | ---: |
| `formorder` to `columnbreaks` | [1](../results/batches/formorder-columnbreaks-layout-repeat-1.json.gz) | [2](../results/batches/formorder-columnbreaks-layout-repeat-1.json.gz) | [3](../results/batches/formorder-columnbreaks-layout-repeat-1.json.gz) |
| `columnbreaks` to `columnflexgrid` | [1](../results/batches/columnbreaks-columnflexgrid-layout-repeat-1.json.gz) | [2](../results/batches/columnbreaks-columnflexgrid-layout-repeat-1.json.gz) | [3](../results/batches/columnbreaks-columnflexgrid-layout-repeat-1.json.gz) |
| `columnflexgrid` to `columntables` | [1](../results/batches/columnflexgrid-columntables-layout-repeat-1.json.gz) | [2](../results/batches/columnflexgrid-columntables-layout-repeat-1.json.gz) | [3](../results/batches/columnflexgrid-columntables-layout-repeat-1.json.gz) |
| `columntables` to `columnnested` | [1](../results/batches/columntables-columnnested-layout-repeat-1.json.gz) | [2](../results/batches/columntables-columnnested-layout-repeat-1.json.gz) | [3](../results/batches/columntables-columnnested-layout-repeat-1.json.gz) |
| `columnnested` to `columnspanners` | [1](../results/batches/columnnested-columnspanners-layout-repeat-1.json.gz) | [2](../results/batches/columnnested-columnspanners-layout-repeat-1.json.gz) | [3](../results/batches/columnnested-columnspanners-layout-repeat-1.json.gz) |
| `columnspanners` to `floatceiling` | [1](../results/batches/columnspanners-floatceiling-layout-repeat-1.json.gz) | [2](../results/batches/columnspanners-floatceiling-layout-repeat-1.json.gz) | [3](../results/batches/columnspanners-floatceiling-layout-repeat-1.json.gz) |
| `floatceiling` to `columnedges` | [1](../results/batches/floatceiling-columnedges-layout-repeat-1.json.gz) | [2](../results/batches/floatceiling-columnedges-layout-repeat-1.json.gz) | [3](../results/batches/floatceiling-columnedges-layout-repeat-1.json.gz) |
| `formorder` to `columnedges` | [1](../results/batches/formorder-columnedges-layout-repeat-1.json.gz) | [2](../results/batches/formorder-columnedges-layout-repeat-1.json.gz) | [3](../results/batches/formorder-columnedges-layout-repeat-1.json.gz) |

### Picker on one worker

Each entry gives the picker result on the earlier build and then the later build.

| Stages | Picker alone | Picker after the range page |
| --- | --- | --- |
| `formorder` to `columnedges` | [PASS to PASS](../results/batches/formorder-columnedges-picker-alone.json.gz) | [TIMEOUT to TIMEOUT](../results/batches/formorder-columnedges-picker-after-range.json.gz) |

## Earlier comparisons from `actionsource`

These measurements use the earlier integration at [dc1da15437f4](https://github.com/jonathanKingston/browser-engine-experiments/commit/dc1da15437f406e5ccb777dabe7a3bbda5ae7b9a). The stage numbers below refer to that series.

Apply stages 883–889 together. Stage 883 replaces the earlier placement of flex lines and floats from stages 857 and 868–870. The five original changes from #229 run through stage 887. During integration, stage 883 was adjusted to keep the stage 858 restyle and stage 859 painting behavior. Split backgrounds now use the unbroken rectangle once. Stages 888 and 889 address the four remaining losses.

The [macOS comparison](../results/batches/actionsource-columnedges-mac.json.gz) and [Linux comparison](../results/batches/actionsource-columnedges-linux.json.gz) use the same 3,141 WPT URLs from CSS Break, CSS Multicolumn and other tests that use columns. The corresponding builds used identical source trees across platforms.

| Platform | Before | After | URL gains | Assertion gains |
| --- | ---: | ---: | ---: | ---: |
| macOS arm64 | 1,412 | 2,286 | 874 | 215 |
| Linux arm64 | 1,417 | 2,290 | 873 | 214 |

Neither pair lost a passing URL or assertion, or added an error, timeout or crash. Both still time out on `spanner-in-inline-filter-005` and `column-count-crash.https`. On both platforms Firefox passes 423 of the gained URLs and Safari passes 416. Their intersection accounts for 241 gains and their union for 598. Chrome and Safari both pass 382. All 33 URLs gained in the earlier flex and float stages still pass on macOS.

The same selection ran at each step on macOS. Gains and losses are relative to the preceding build.

| Stage | Passes | Gained | Lost |
| --- | ---: | ---: | ---: |
| `columnbreaks` | 1,498 | 266 | 180 |
| `columnflexgrid` | 2,039 | 541 | 0 |
| `columntables` | 2,160 | 121 | 0 |
| `columnnested` | 2,237 | 77 | 0 |
| `columnspanners` | 2,271 | 35 | 1 |
| `floatceiling` | 2,275 | 4 | 0 |
| `columnedges` | 2,286 | 11 | 0 |

Stage 887 still lost four baseline passes. The reference for `align-content-block-overflow-000` placed two floats two pixels too low when its columns became visible. Stage 888 corrects their position. A [separate float and clearance check](../results/batches/columnspanners-floatceiling.json.gz) rose from 667 to 668 passes on 779 URLs with no losses.

Stage 889 restores `text-box-trim-multicol-009`, `-010` and `-012`. A [text edge and trim comparison](../results/batches/floatceiling-columnedges.json.gz) rose from 107 to 118 passes on 203 URLs with no losses. All twelve trim references through `-012` matched pixel for pixel, as did the alignment reference. The [slice check](../bench/column-slice.html) had no layout errors and matched all 1,746 color samples.

The `align-content: normal` assertion in `align-content-multicol` varied on macOS. It failed at stages 882 and 887 in the larger run, then passed on all five builds in all three 18-URL repeat controls. It passed at both endpoints on Linux.

The [earlier Linux x86_64 pair](../results/batches/iteratorremoval-columnspanners-linux.json.gz) used the original five stages on stage 848 at `94adab9784ca`. It rose from 1,368 to 2,270 passes on the same 3,141 URLs and had the four losses above. The original Linux trial on stage 825 also checked 16,606 other pages. It gained four and lost two. Both losses were intermittent on repeat. The timings below are from that earlier trial.

The [column resize check](../bench/column-resize.html) and the [column fragment check](../bench/column-fragments.html) measure eight synchronous resizes. These are medians in milliseconds of 80 interleaved samples per build on Linux with nothing else running, with the five stages on top of stage 825. Block layout outside columns is unchanged within noise. Column layout costs 1.2 to 2.1 times as much. The totals of `#deep`, `#floats`, `#flex`, `#table` and `#nested` heights differ, so those builds don't do the same work.

| Fragment | Stage 825 | After `columnspanners` |
| --- | ---: | ---: |
| `#plain` | 5.21 | 5.47 |
| `#balanced` | 5.72 | 7.86 |
| `#fixed` | 5.82 | 7.03 |
| `#lines` | 13.11 | 15.82 |
| `#wrap` | 5.89 | 7.27 |
| `#text` | 23.06 | 29.40 |
| `#deep` | 8.12 | 14.16 |
| `#floats` | 25.09 | 48.78 |
| `#flex` | 30.64 | 42.39 |
| `#table` | 34.70 | 53.06 |
| `#nested` | 18.34 | 39.04 |

The splitter still has several limitations.

* Columns all have the same width, so nothing is laid out again after a break. Grid tracks and flexible sizes that depend on the break stay as they were.
* Containing blocks of positioned boxes don't follow columns in vertical writing modes, inline boxes or nested multicol containers.
* Nested multicol containers with spanners or wrapped rows stay whole.
* Collapsed table borders don't join at column edges, and collapsed cells that are themselves multicol containers stay whole.
* Gap decorations and ruby still ignore breaks. Trimming across column spanners is incomplete. The two spanner tests `text-box-trim-multicol-013` and `-014` still fail on both endpoint builds.
