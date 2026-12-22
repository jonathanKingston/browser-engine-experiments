# Recursive column layout

Apply stages 883–889 together. Stage 883 replaces the earlier placement of flex lines and floats from stages 857 and 868–870. The five original changes from #229 run through stage 887. During integration, stage 883 was adjusted to keep the stage 858 restyle and stage 859 painting behavior. Split backgrounds now use the unbroken rectangle once. Stages 888 and 889 address the four remaining losses.

The [macOS comparison](../results/focused/columnedges.json.gz) and [Linux comparison](../results/batches/actionsource-columnedges-linux.json.gz) use the same 3,141 WPT URLs from CSS Break, CSS Multicolumn and other tests that use columns. The corresponding builds used identical source trees across platforms.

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
