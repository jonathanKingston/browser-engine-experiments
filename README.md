# Browser engine experiments

Small patches, the tests they change, and enough evidence to decide when to drop them.

[Where Blitz could gain WPT coverage](blitz/results/interop/README.md) examines failures that at least two of Chrome, Firefox, Servo and Ladybird pass in full. It includes six CSS and SVG experiments and [a separate look at Canvas, HTML and DOM](blitz/results/interop/outside.md).

[The detached stylesheet and first-letter replay](blitz/results/interop/replay/README.md) gained **414 passing URLs and 1,074 named assertions** with no lost passes across 53,222 qualifying URLs. All four visual regressions from the trial now match their reference images exactly.

[First-letter, embedded images and generated counters](blitz/results/coverage/README.md) lifted the 0020 candidate from 23,599 to **24,321 passing URLs** in Blitz’s full WPT run. All 674 survey cases passed. The five regressions now pass in a [separate replay](blitz/results/coverage/README.md#five-regression-controls). The full totals predate those fixes.

## WPT burndown

Blitz ran **65,912 of 68,140 selected URLs (96.73%)** across [260 directories](blitz/results/full/coverage.md#directories). The [full run](blitz/results/full/README.md) covers the tests Blitz selects with `full`. Its runner excludes `encoding`, blocked tests and unsupported test types.

| Blitz stage | Passing URLs | Pass rate | Gained / lost | URLs left | Passing checks |
|---|---:|---:|---:|---:|---:|
| Upstream | 23,170 / 68,026 | 34.06% | — | 44,856 | 166,518 / 458,370 (36.33%) |
| 0001 · Column sizing | 23,220 / 68,026 | 34.13% | 50 / 0 | 44,806 | 167,032 / 458,375 (36.44%) |
| 0002 · Collapsed borders | 23,410 / 68,026 | 34.41% | 190 / 0 | 44,616 | 167,231 / 458,375 (36.48%) |
| [0003–0015 · Initial candidates](blitz/results/candidates/README.md) | 23,528 / 68,026 | 34.59% | 126 / 8 | 44,498 | 167,609 / 458,383 (36.57%) |
| [0016–0020 + Stylo](blitz/results/candidates/README.md#five-recovered-passes) | 23,600 / 68,026 | 34.69% | 73 / 1 | 44,426 | 167,765 / 458,386 (36.60%) |
| [0020 + regression fixes](blitz/results/full/recovery/README.md) | 23,607 / 68,026 | 34.70% | 7 / 0 | 44,419 | 167,886 / 458,557 (36.61%) |

Each row includes all earlier patches. Gains and losses compare passing URLs with the preceding row. The two table patches and their sizing prerequisites gained **240 passes** over upstream, including five HTML table tests. Compared with 0002, the candidates through 0020 gained 194 passes and [lost four outside CSS and SVG](blitz/results/full/README.md#lost-passes-outside-css-and-svg). The [scroll and image fixes](blitz/results/full/recovery/README.md) restored all four, recovered 38 lost assertion passes and added three more passing URLs. That brings the total gain over upstream to **437 URLs**.

The [focused crash replay](blitz/results/full/crashes/README.md) reduced crashes from three to zero across 126 URLs. Canvas fallback and WindowProxy now pass. The scroll-timeline test runs but fails four assertions. These results are separate from the full scores above.

**URLs left** includes failures, skips, timeouts and crashes in the JSON reports. Blitz omitted [114 non-UTF-8 skips](blitz/results/full/omitted.txt), leaving 68,026 URLs to score. [One extra Web IDL skip](blitz/results/full/README.md#one-extra-skip) kept the run from stalling and counts in every row.

[Coverage across 789 areas](blitz/results/full/coverage.md#areas) · [Status counts](blitz/results/full/areas.csv) · [Pinned changes](blitz/results/full/changes.csv) · [Candidate changes](blitz/results/full/candidates.csv)

### CSS and SVG for upstream comparison

Blitz ran **37,726 of 38,117 selected URLs (98.97%)** in this subset. Four non-UTF-8 skips were absent from the reports. The updated CSS and SVG scores come from the full reports above. Their URL lists match the separate CSS and SVG baseline.

| Blitz stage | Passing URLs | Pass rate | Gained / lost | URLs left | Passing checks |
|---|---:|---:|---:|---:|---:|
| Upstream | 20,398 / 38,113 | 53.52% | — | 17,715 | 130,464 / 221,881 (58.80%) |
| 0001 · Column sizing | 20,448 / 38,113 | 53.65% | 50 / 0 | 17,665 | 130,977 / 221,886 (59.03%) |
| 0002 · Collapsed borders | 20,633 / 38,113 | 54.14% | 185 / 0 | 17,480 | 131,165 / 221,886 (59.11%) |
| [0003–0015 · Initial candidates](blitz/results/candidates/README.md) | 20,747 / 38,113 | 54.44% | 119 / 5 | 17,366 | 131,307 / 221,886 (59.18%) |
| [0016–0020 + Stylo](blitz/results/candidates/README.md#five-recovered-passes) | 20,815 / 38,113 | 54.61% | 68 / 0 | 17,298 | 131,457 / 221,886 (59.25%) |
| [0020 + regression fixes](blitz/results/full/recovery/README.md) | 20,815 / 38,113 | 54.61% | 0 / 0 | 17,298 | 131,457 / 221,886 (59.25%) |

[Coverage across 114 areas](blitz/results/wpt/coverage.md) · [Changed URLs](blitz/results/wpt/changes.csv) · [Candidate changes](blitz/results/candidates/css-svg-changes.csv)

## Blitz patch candidates

In CSS and SVG, [Blitz patches 0003–0020](blitz/results/candidates/README.md) and the [Stylo counter patch](stylo/patches/0001-enable-counter-style.patch) gained 182 passing URLs over 0002, with no lost passes or assertions. The last five Blitz patches and the parser change recovered all five earlier CSS regressions. [Replay both projects](blitz/results/candidates/README.md#reproduce) to test the candidates. The default table replay applies both 0000 prerequisites and ends at 0002.

## Blitz WPT baseline

`python3 scripts/run.py --suite wpt` runs `css svg` with Vello CPU, matching [Blitz’s WPT workflow](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/.github/workflows/wpt.yml#L46-L51). The [pinned comparison](blitz/results/wpt/run.json) uses the same selection of 38,117 URLs as [upstream CI](https://github.com/DioxusLabs/blitz/actions/runs/50364082362/job/155373471032). All three pinned stages ran on the same Mac.

| Coverage after 0002 | Reported URLs | Passing | Pass rate | Failing | Skipped | Timed out | URLs left |
|---|---:|---:|---:|---:|---:|---:|---:|
| [CSS · 90 areas](blitz/results/wpt/coverage.md#css) | 36,487 | 20,154 | 55.24% | 15,914 | 381 | 38 | 16,333 |
| [SVG · 24 areas](blitz/results/wpt/coverage.md#svg) | 1,626 | 479 | 29.46% | 1,110 | 6 | 31 | 1,147 |
| **Total** | **38,113** | **20,633** | **54.14%** | **17,024** | **387** | **69** | **17,480** |

Each stage had 391 skips (387 reported), 69 timeouts and no crashes. The comparison counts every reported subtest, or one check per URL without subtests, including skips. Upstream reported 191,956 named subtests and 29,925 URLs without subtests. The sizing changes enable five more assertions, bringing the total from 221,881 to 221,886 checks. URL variants and repeated subtest names count separately.

The pinned patches gained 235 passing CSS and SVG URLs. Two border gains fell outside the table samples, [vertical-align-121.xht](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/CSS2/linebox/vertical-align-121.xht) and [block-formatting-contexts-003.xht](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/CSS2/normal-flow/block-formatting-contexts-003.xht). Both table stages retained every previously passing URL and named assertion.

[Results by area](blitz/results/wpt/areas.csv) · [Changed URLs](blitz/results/wpt/changes.csv) · [Compressed WPT reports](blitz/results/wpt)

## Blitz tables

| Passing | Upstream | + [Column sizing](blitz/patches/0001-servo-columns.patch) | + [Collapsed borders](blitz/patches/0002-collapsed-borders.patch) |
|---|---:|---:|---:|
| Table files | 347 / 732 | 367 | 439 |
| Visual comparisons | 248 / 545 | 252 | 322 |
| Table checks | 883 / 1,640 | 1,029 / 1,645 | 1,102 / 1,645 |
| Related CSS files | 954 / 1,768 | 984 | 1,095 |

The two table patches adapt [Servo’s table algorithms](https://github.com/servo/servo/blob/eeea6a92549526fd70a8550caf68e0695ec1256f/components/layout/table/layout.rs) to [Blitz](https://github.com/DioxusLabs/blitz/tree/f2062883f201ee434245fd75564cfbe7f25a4a79). Taffy Grid still places the cells. Apply the patches in [this order](blitz/pins.json).

Apply the [Stylo parser](stylo/patches/0000-calc-size.patch) and [Blitz conversion](blitz/patches/0000-calc-size.patch) together before 0001. Stylo parses the calculation with its CSS math parser and keeps `size` symbolic. Blitz passes the basis keyword to Taffy. The table solver in 0001 evaluates the expression once it has measured the intrinsic width, before applying width constraints and distributing space to columns.

All six assertions in [calc-size-table.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-values/calc-size/calc-size-table.html) pass from 0001 onward. The empty cell gives a 60px maximum and a 0px minimum. Doubling the maximum gives 120px. Adding 25px gives 85px or 25px depending on the basis. A constant 90px calculation replaces the basis. Both identity checks still pass, as do all 15 assertions in [fixed-layout-2.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-tables/fixed-layout-2.html).

The [sizing comparison](blitz/results/calc-size.csv) uses the previous 0001 tree `761e15f02aeec6b31fb27f4eb0cff42908b75f6f` for `previous_columns`. The `calc_size` columns show the two 0000 patches alone. Compared with the previous 0001, the new series passes 26 more assertions across four files. One parsing check and 21 checks in the width and height interpolation tests pass at 0000. The four table arithmetic checks pass at 0001.

Arithmetic accepts `min-content` and `max-content` on preferred sizes. Only table inline sizing evaluates it during layout. Other layout paths use the keyword basis, and other supported keywords, min/max properties and flex bases only accept the identity calculation. General interpolation remains open. Retire the 0000 pair when the locked Stylo and Blitz versions preserve these expressions. Drop the table handling once upstream passes all six sizing and 15 fixed-layout checks. The comparison rejects lost checks even in failing files.

[Changed files](blitz/results/changes.csv) · [Table reports](blitz/results/tables) · [Related reports](blitz/results/related) · [Screenshots](blitz/results/screenshots)

## Run it

Use Python 3.9+, Git and stable Rust with rustfmt and Clippy. On Ubuntu install build-essential, pkg-config, libssl-dev and libfontconfig-dev.

```sh
python3 scripts/setup.py
python3 scripts/run.py
```

Setup caches a shallow Blitz checkout and a sparse WPT checkout for the table samples. The runner can do setup itself. It works in a fresh copy, reuses Cargo builds and writes logs, reports and a CSV under `.runs/`.

`--suite full` runs Blitz’s full WPT selection. `--suite wpt` keeps the CSS and SVG selection used by upstream CI. Both use a complete shallow WPT checkout so tests can load resources from other directories. The first run downloads it automatically. A checkout supplied with `--wpt-dir` must also be complete for these suites. Each run writes `areas.csv` and `changes.csv` alongside the three raw reports in `reports/full/` or `reports/wpt/`.

The default and pull request runs cover 325 files. They include the 243 files whose results changed in the table samples and [82 controls](blitz/controls.txt). The changed files include all six assertions in `calc-size-table.html`. The controls include 61 files that passed at every saved stage but regressed in the WPT results for Blitz PRs [#783](https://github.com/DioxusLabs/blitz/pull/783), [#1370](https://github.com/DioxusLabs/blitz/actions/runs/49779344972/job/153358201905) or [#1700](https://github.com/DioxusLabs/blitz/pull/1700). Ten passing controls come from first-letter and generated counter proposals [#1740](https://github.com/DioxusLabs/blitz/pull/1740) and [#1949](https://github.com/DioxusLabs/blitz/pull/1949). Five more guard [regressions from the combined run](blitz/results/coverage/README.md#five-regression-controls). The sparse checkout includes the forced-colors directory for the control outside CSS and SVG.

Every Monday [CI](.github/workflows/blitz.yml) tracks Blitz main and runs both full table samples. At the pinned WPT revision these cover 732 table files and 1,768 related CSS files. The focused selection is deliberately biased. Use a manual workflow run with `wpt` selected to run CSS and SVG. Clear `track` to use the pinned Blitz revision.

| When | Command |
|---|---|
| Inspect saved results offline | `python3 scripts/compare.py` |
| Replay the fixes after 0020 and run full WPT | `python3 scripts/replay_recovery.py --full` |
| Replay the three crash fixes and nearby tests | `python3 scripts/replay_recovery.py --crashes` |
| Refresh full coverage from saved area counts | `python3 scripts/burndown.py --suite full > blitz/results/full/coverage.md` |
| Refresh CSS and SVG coverage | `python3 scripts/burndown.py > blitz/results/wpt/coverage.md` |
| Edit a patch | `python3 scripts/run.py --lint` |
| Change layout or painting | `python3 scripts/run.py --suite tables --images` |
| Reproduce the six table sample reports | `python3 scripts/run.py --suite all --exact` |
| Run Blitz’s full WPT selection | `python3 scripts/run.py --suite full` |
| Reproduce the CSS and SVG baseline | `python3 scripts/run.py --suite wpt --exact` |
| Run CSS and SVG on current Blitz | `python3 scripts/run.py --track --suite wpt --lint` |
| Check for patch conflicts on current Blitz | `python3 scripts/run.py --track --apply-only` |
| Reassess both patches on current Blitz | `python3 scripts/run.py --track --suite all --lint` |

Each patch must preserve earlier passes and reproduce its saved file and subtest gains, including assertions in files that still fail. A missing gain fails the run even if another test starts passing or a later patch recovers it. The comparison and CI summary list gains that already pass upstream. A patch that adds no passing files in the table, focused or WPT suite still needs review.

The saved runs used macOS on Apple silicon, Rust 1.99.1 and Vello CPU. Exact mode also compares every status and subtest name, ignoring timing. Fonts and platform differences can affect rendering. Check missing gains on the same host before attributing them to a patch.

## Keep the patches useful

Check current Blitz after upstream table changes and before rebasing. Add `--fixed-wpt` to a tracking run to isolate engine changes from WPT changes. Review gains that now pass upstream, new failures and missing tests. Shrink or retire a patch when upstream covers its behavior. A conflict alone tells you little about whether the fix still matters.

Run `python3 scripts/run.py --apply-only` to keep the staged Blitz checkout, the patched Stylo crate and the Cargo override in the output directory. Run Cargo from that Blitz checkout so it picks up the override. The runner prints the Git tree after each patch and checks it against the pins. When intentionally refreshing a patch, review the new tree, update its pin and rerun both suites before replacing the evidence.

Check [both sides of visual changes](blitz/results/border-images.csv). Of 70 new visual passes from borders, 62 matched an unchanged reference. Eight references changed too. The related CSS sample comes from [a fixed list](blitz/related.txt) of tests mentioning tables outside the two table suites.
