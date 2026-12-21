# Browser engine experiments

Small patches, the tests they change, and enough evidence to decide when to drop them.

[First-letter, embedded images and generated counters](blitz/results/coverage/README.md) lifted the 0020 candidate from 23,599 to **24,321 passing URLs** in Blitz’s full WPT run. All 674 survey cases passed. The five regressions now pass in a [separate replay](blitz/results/coverage/README.md#five-regression-controls). The full totals predate those fixes.

[Four Blitz crash fixes](blitz/results/crashes/README.md) took the 126-URL replay from **4 crashes to 0** and **16 passing URLs to 22** after 0020. Canvas fallback, WindowProxy and four lazy-image tests now pass. The scroll-timeline test runs and reports four failures. No passing URL or assertion regressed.

## Blitz WPT baseline

`python3 scripts/run.py --suite wpt` runs `css svg` with Vello CPU, matching [Blitz’s WPT workflow](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/.github/workflows/wpt.yml#L46-L51). The [pinned run](blitz/results/wpt/run.json) selected the same 38,117 URLs as [upstream CI](https://github.com/DioxusLabs/blitz/actions/runs/50364082362/job/155373471032). All three stages below ran on the same Mac.

| Passing | Upstream | + Column sizing | + Collapsed borders |
|---|---:|---:|---:|
| CSS URLs | 19,919 / 36,487 | 19,968 | 20,153 |
| SVG URLs | 479 / 1,626 | 479 | 479 |
| All reported URLs | 20,398 / 38,113 | 20,447 | 20,632 |
| Subtests run by Blitz | 130,464 / 221,483 | 130,633 | 130,821 |

Blitz skipped 391 URLs and omitted four non-UTF-8 skips from its JSON reports. Each stage had 69 timeouts and no crashes. The comparison counts every reported subtest, or one check per URL without subtests, including skips. That gives 221,881 checks. URL variants and repeated subtest names count separately.

The patches gained 234 passing URLs. Two border gains fell outside the table samples, [vertical-align-121.xht](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/CSS2/linebox/vertical-align-121.xht) and [block-formatting-contexts-003.xht](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/CSS2/normal-flow/block-formatting-contexts-003.xht). The known assertion loss below was the only regression.

[Results by area](blitz/results/wpt/areas.csv) · [Changed URLs](blitz/results/wpt/changes.csv) · [Compressed WPT reports](blitz/results/wpt)

## Blitz tables

| Passing | Upstream | + [Column sizing](blitz/patches/0001-servo-columns.patch) | + [Collapsed borders](blitz/patches/0002-collapsed-borders.patch) | + [Row sizing](blitz/patches/0003-servo-rows.patch) |
|---|---:|---:|---:|---:|
| Table files | 347 / 732 | 367 | 439 | 465 |
| Visual comparisons | 248 / 545 | 252 | 322 | 327 |
| Table checks | 883 / 1,640 | 1,024 | 1,097 | 1,205 |
| Related CSS files | 954 / 1,768 | 983 | 1,094 | 1,110 |

The three patches adapt [Servo’s table algorithms](https://github.com/servo/servo/blob/eeea6a92549526fd70a8550caf68e0695ec1256f/components/layout/table/layout.rs) to [Blitz](https://github.com/DioxusLabs/blitz/tree/f2062883f201ee434245fd75564cfbe7f25a4a79). Taffy Grid still places the cells. Apply the patches in [this order](blitz/pins.json).

No previously passing file failed. Column sizing lost one assertion in [calc-size-table.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-values/calc-size/calc-size-table.html), which already failed other checks. The comparison prints that known loss. Seven skips and one timeout in the related sample stayed unchanged.

[Changed files](blitz/results/changes.csv) · [Table reports](blitz/results/tables) · [Related reports](blitz/results/related) · [Screenshots](blitz/results/screenshots)

### What changed with row sizing

The third patch adds **26 passing table files** (60.0% to 63.5%) and **108 passing checks**. It also adds 16 files and 20 checks in the related CSS sample. No file or check regressed against the first two patches. [All five new visual passes](blitz/results/row-images.csv) matched unchanged reference images byte for byte.

Blitz measures cells at their final column widths, then applies [Servo’s rowspan and excess height rules](https://github.com/servo/servo/blob/eeea6a92549526fd70a8550caf68e0695ec1256f/components/layout/table/layout.rs#L1204-L1517). The Blitz integration also allocates height across sections, handles `visibility: collapse` on rows and sections, and exposes their sizes and offsets through CSSOM.

| Passing checks in three tentative WPT files | After borders | Geometry only | Full row patch |
|---|---:|---:|---:|
| Rowspan height redistribution | 2 / 24 | 6 / 24 | 24 / 24 |
| Table height redistribution | 4 / 31 | 20 / 31 | 31 / 31 |
| `tbody` height redistribution | 1 / 12 | 2 / 12 | 12 / 12 |

The [geometry control](blitz/results/row-control.csv) kept Grid’s row sizes and exposed them to CSSOM. It gained five files and lost two on collapsed rows, reaching 442 files and 1,131 checks. The full patch recovered both losses and added 21 more files. One check in `html5-table-formatting-3.html` passed only in the control. Servo gives the last empty row the full rowspan deficit, while that check expects an even split. Baseline alignment and percentage heights inside cells still have failures.

To reproduce the control, start after the borders patch. Apply only `round.rs`, `writing_mode.rs`, `table/rows.rs` and `node/node.rs` from the row patch and add `mod rows;` after `mod collapsed;` in `layout/table.rs`. The control tree is `e3f0493f2d5034d48aea307fc81378b7d025d1bf`. It is a diagnostic build outside the patch series.

## Run it

Use Python 3.9+, Git and stable Rust with rustfmt and Clippy. On Ubuntu install build-essential, pkg-config, libssl-dev and libfontconfig-dev.

```sh
python3 scripts/setup.py
python3 scripts/run.py
```

Setup caches a shallow Blitz checkout and a sparse WPT checkout for the table samples. The runner can do setup itself. It works in a fresh copy, reuses Cargo builds and writes logs, reports and a CSV under `.runs/`.

`--suite wpt` uses a separate, complete shallow WPT checkout so CSS and SVG tests can load resources from other directories. The first run downloads it automatically. A checkout supplied with `--wpt-dir` must also be complete for this suite. Each run writes `areas.csv` and `changes.csv` alongside the three raw reports in `reports/wpt/`. This suite replays the recorded CSS and SVG baseline through collapsed borders. Table runs continue through the remaining stages in `blitz/pins.json`.

The default and pull request runs cover 374 files. They include the 292 files whose results changed in the table samples and [82 controls](blitz/controls.txt). The controls include 61 files that passed at every saved stage but regressed in the WPT results for Blitz PRs [#783](https://github.com/DioxusLabs/blitz/pull/783), [#1370](https://github.com/DioxusLabs/blitz/actions/runs/49779344972/job/153358201905) or [#1700](https://github.com/DioxusLabs/blitz/pull/1700). Ten passing controls come from first-letter and generated counter proposals [#1740](https://github.com/DioxusLabs/blitz/pull/1740) and [#1949](https://github.com/DioxusLabs/blitz/pull/1949). Five more guard [regressions from the combined run](blitz/results/coverage/README.md#five-regression-controls). The sparse checkout includes the forced-colors directory for the control outside CSS and SVG.

Every Monday [CI](.github/workflows/blitz.yml) tracks Blitz main and runs both full table samples. At the pinned WPT revision these cover 732 table files and 1,768 related CSS files. The focused selection is deliberately biased. Use a manual workflow run with `wpt` selected to run CSS and SVG. Clear `track` to use the pinned Blitz revision.

| When | Command |
|---|---|
| Inspect saved results offline | `python3 scripts/compare.py` |
| Replay the four crash fixes | `python3 scripts/replay_crashes.py --out .runs/crashes` |
| Edit a patch | `python3 scripts/run.py --lint` |
| Change layout or painting | `python3 scripts/run.py --suite tables --images` |
| Reproduce the eight table sample reports | `python3 scripts/run.py --suite all --exact` |
| Reproduce the CSS and SVG baseline | `python3 scripts/run.py --suite wpt --exact` |
| Run CSS and SVG on current Blitz | `python3 scripts/run.py --track --suite wpt --lint` |
| Check for patch conflicts on current Blitz | `python3 scripts/run.py --track --apply-only` |
| Reassess all three patches on current Blitz | `python3 scripts/run.py --track --suite all --lint` |

Each patch must preserve earlier passes and reproduce its saved file and subtest gains, including assertions in files that still fail. A missing gain fails the run even if another test starts passing or a later patch recovers it. The comparison and CI summary list gains that already pass upstream. A patch that adds no passing files in the table, focused or WPT suite still needs review.

The saved runs used macOS on Apple silicon, Rust 1.99.1 and Vello CPU. Exact mode also compares every status and subtest name, ignoring timing. Fonts and platform differences can affect rendering. Check missing gains on the same host before attributing them to a patch.

## Keep the patches useful

Check current Blitz after upstream table changes and before rebasing. Add `--fixed-wpt` to a tracking run to isolate engine changes from WPT changes. Review gains that now pass upstream, new failures and missing tests. Shrink or retire a patch when upstream covers its behavior. A conflict alone tells you little about whether the fix still matters.

Use `--apply-only` to keep the staged checkout. The runner prints the Git tree after each patch and checks it against the pins. When intentionally refreshing a patch, review the new tree, update its pin and rerun both suites before replacing the evidence.

Check [both sides of visual changes](blitz/results/border-images.csv). Of 70 new visual passes from borders, 62 matched an unchanged reference. Eight references changed too. The related CSS sample comes from [a fixed list](blitz/related.txt) of tests mentioning tables outside the two table suites.
