# Browser engine experiments

Small patches, the tests they change, and enough evidence to decide when to drop them.

[Servo WPT support](servo/results/progress.md) compares Servo and Ladybird across all 128,648 shared URLs. [Scores by area](servo/results/areas.csv) identify gaps where Chrome and Safari both pass. [Reproduce the comparison](servo/README.md).

[Blitz WPT support](blitz/results/parity/progress.md) tracks the URLs that Chrome and Safari both pass, the broader Chrome, Safari and Firefox sample, and full results against Ladybird. [Scores by area](blitz/results/parity/areas.csv) show wins unique to each engine. [Losses](blitz/results/parity/losses.csv) include individual assertions.

The [shared results by area](blitz/results/servo.md) track Servo on 2,267 URLs that Blitz, Chrome and Safari passed and Servo nightly missed.

[Scripted activation and the top layer](blitz/results/parity/activation/README.md) brought Blitz to **26,914 of 68,026 URLs (39.56%)** and **52.18%** on the Chrome and Safari overlap. Blitz now leads Ladybird on anchor positioning by seven passes overall and one on the overlap. The full run gained 97 URLs and lost two, with 133 more timeouts.

[CSS anchor positioning](blitz/results/parity/positioning/README.md) brought Blitz to **26,819 of 68,026 URLs (39.42%)** and **51.98%** on the Chrome and Safari overlap. The 306 gains include 297 anchor tests. No URL stopped passing.

[Image loading and sizing](blitz/results/parity/loading/README.md) brought Blitz to **26,513 of 68,026 URLs (38.97%)** and **51.36%** on the Chrome and Safari overlap. The overlap gained 122 URLs and lost none. The full run gained 158 URLs, lost 17 visual matches and recorded 32 fewer timeouts.

[Canvas images and filters](blitz/results/parity/raster/README.md) brought Blitz to **26,372 of 68,026 URLs (38.77%)** and **51.09%** on the Chrome and Safari overlap. All 333 new shared passes were retained, with one loss outside that set in a proxy test.

[Canvas 2D and hidden contents](blitz/results/parity/canvaspaths/README.md) brought Blitz to **26,020 of 68,026 URLs (38.25%)** and **50.36%** on the Chrome and Safari overlap. This batch gained 1,538 URLs and lost 379 visual comparisons.

[Table wrappers, track visibility and sizing](blitz/results/parity/tableboxes/README.md) brought Blitz to **688 of 732 table URLs (93.99%)**, compared with 663 (90.57%) for Ladybird. Blitz also leads on the 597 table URLs shared by Chrome and Safari. The full build gained 57 URLs and lost none.

[Inline frame loading](blitz/results/parity/inlineframes/README.md) reduced timeouts by 418. One more URL passed, bringing Blitz to **24,804 passes** with no lost passes or crashes.

[Combining the coverage, crash and table changes](blitz/results/parity/controls/README.md) reached **24,803 passing URLs** with no reported crashes. The full run gained 383 URLs and lost two compared with the six coverage follow-ups.

[First-letter, embedded images and generated counters](blitz/results/coverage/README.md) lifted the 0020 candidate from 23,599 to **24,321 passing URLs** in Blitz’s full WPT run. All 674 survey cases passed. The five regressions now pass in a [separate replay](blitz/results/coverage/README.md#five-regression-controls). The full totals predate those fixes.

[Four Blitz crash fixes](blitz/results/crashes/README.md) took the 127-URL replay from **4 crashes to 0** and **17 passing URLs to 24** after 0020. Canvas fallback, both WindowProxy tests and four lazy-image tests now pass. The scroll-timeline test runs and reports four failures. No passing URL or assertion regressed.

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

| Passing | Upstream | + [Column sizing](blitz/patches/0001-servo-columns.patch) | + [Collapsed borders](blitz/patches/0002-collapsed-borders.patch) | + [Row sizing](blitz/patches/0003-servo-rows.patch) | + [Anonymous tables](blitz/patches/0004-anonymous-tables.patch) | + [Track and cell fixes](#track-and-cell-fixes) |
|---|---:|---:|---:|---:|---:|---:|
| Table files | 347 / 732 | 367 | 439 | 465 | 610 | 641 |
| Visual comparisons | 248 / 545 | 252 | 322 | 327 | 470 | 497 |
| Table checks | 883 / 1,640 | 1,024 | 1,097 | 1,205 | 1,371 | 1,440 |
| Related CSS files | 954 / 1,768 | 983 | 1,094 | 1,110 | 1,203 | 1,233 |

This series adapts [Servo’s table algorithms](https://github.com/servo/servo/blob/eeea6a92549526fd70a8550caf68e0695ec1256f/components/layout/table/layout.rs) to [Blitz](https://github.com/DioxusLabs/blitz/tree/f2062883f201ee434245fd75564cfbe7f25a4a79). Taffy Grid still places the cells. Apply the patches in [this order](blitz/pins.json).

The table and related samples retain every previously passing file. Column sizing lost one assertion in [calc-size-table.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-values/calc-size/calc-size-table.html), which already failed other checks. The comparison prints that known loss. Seven skips and one timeout in the related sample stayed unchanged.

[Changed files](blitz/results/changes.csv) · [Table reports](blitz/results/tables) · [Related reports](blitz/results/related) · [Screenshots](blitz/results/screenshots)

### Track and cell fixes

Patches 5–10 add **31 passing table files** (83.3% to 87.6%), **69 passing table checks** and **30 passing related CSS files**. Every file and named subtest that passed after anonymous table construction kept passing at each step. The related sample reached 1,899 of 2,832 checks. The comparison still reports the earlier column-sizing assertion loss.

| Patch, in application order | Table files passing | New table checks | New related files |
|---|---:|---:|---:|
| [5. Expose column and group bounds, size empty rows and count outer spacing once](blitz/patches/0005-table-geometry.patch) | 618 (+8) | +46 | +1 |
| [6. Extend repeated and spaced images to the clip edge](blitz/patches/0006-raster-repeat.patch) | 622 (+4) | +4 | 0 |
| [7. Position images on table tracks and clip them to each cell](blitz/patches/0007-track-backgrounds.patch) | 630 (+8) | +8 | +29 |
| [8. Align in-flow block children to the row baseline](blitz/patches/0008-cell-baselines.patch) | 636 (+6) | +6 | 0 |
| [9. Inherit text styles through `display: contents`](blitz/patches/0009-contents-inheritance.patch) | 639 (+3) | +3 | 0 |
| [10. Extend `rowspan="0"` to the end of the row group](blitz/patches/0010-zero-rowspan.patch) | 641 (+2) | +2 | 0 |

The [PNG hashes](blitz/results/track-images.csv) cover all 27 new table visual passes and 30 related visual passes. Every new test rendering matched its reference byte for byte. All 57 reference images stayed unchanged. The other four table wins come from geometry assertions. The [empty-row test](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-tables/tentative/table-rows-with-zero-columns.html) also gained six checks but still fails six.

Blitz uses [Servo’s column geometry](https://github.com/servo/servo/blob/eeea6a92549526fd70a8550caf68e0695ec1256f/components/layout/table/layout.rs#L2121) to position backgrounds across cells. Baseline offsets are applied during final placement to avoid accumulating shifts on cached layouts. Inline baseline alignment and runs of text from multiple style parents still need work. The series leaves caption layout and column collapse for separate experiments.

Patch 6 applies outside tables too. A separate run of `css/CSS2/backgrounds` and `css/css-backgrounds` went from 774 to 806 of 1,010 files with no losses. The two directories share 102 files with the related sample. Check [spacing under a translucent border](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-backgrounds/background-repeat-space-8.html) when changing this code. Both `repeat` and `space` must cover the clip box while keeping their positions relative to the origin box.

Run `python3 -m unittest discover -s tests` to verify the saved gains and check every step for new regressions. The table regression controls remain green through all six additional stages.

### What changed with anonymous tables

The fourth patch adds **145 passing table files** (63.5% to 83.3%) and **166 passing checks**. Every previously passing table check still passes. The CSS2 `table-anonymous-objects-*` cases went from 43 to **162 of 162**. The two table model fixup files went from 27 to 49 of 51 assertions. File inputs and images with `display: table` still fail two assertions. Caption sizing remains incomplete.

Blitz now groups adjacent [orphan table parts](https://github.com/servo/servo/blob/eeea6a92549526fd70a8550caf68e0695ec1256f/components/layout/flow/construct.rs#L326) and generates [missing rows and cells](https://github.com/servo/servo/blob/eeea6a92549526fd70a8550caf68e0695ec1256f/components/layout/table/construct.rs#L715) before grid sizing. These boxes inherit styles through Stylo and never become DOM children. For example, [removing an intervening span](blitz/results/screenshots/css/css-tables/fixup-dynamic-anonymous-inline-table-001.html) now joins two row groups into one inline table.

#### How much depends on width rounding?

| Build after row sizing | Passing table files | Passing visual comparisons | Passing table checks |
|---|---:|---:|---:|
| Row sizing alone | 465 | 327 | 1,205 |
| Width fix alone | 465 | 327 | 1,205 |
| Fourth patch without the width fix | 520 | 380 | 1,281 |
| Full fourth patch | 610 | 470 | 1,371 |

[All 143 new visual passes](blitz/results/anonymous-images.csv) have byte-identical test and reference PNGs. In 53 cases the reference stayed unchanged. The other 90 use two shared monospace references. Rounding an exact shrink-to-fit width twice wrapped the last digit in [the reference table](blitz/results/screenshots/css/CSS2/tables/table-anonymous-objects-059.xht). Preserving the natural width fixed those references. The width fix alone changed no test PNG and gained no files. With the width fix held constant, all 143 wins have unchanged references.

To reproduce the controls, start at the rows tree and apply patch four with `git apply --index` using either `--include='*/servo_columns.rs'` (width fix only, tree `794a173c8d153d69ef8d910f852ccc16fcb29e80`) or `--exclude='*/servo_columns.rs'` (everything else, tree `1d8415a9deb194cbeab719de4c448b5cca277a68`). Run the two table suites after each build.

#### Table regression controls

The initial fourth patch exposed three failures in the related CSS sample. They all pass after two follow-ups at the anonymous stage. The [recheck](blitz/results/table-fixes.csv) records each outcome and both PNG hashes for visual tests. Replaying all 1,768 related files at each stage uncovered another gain in [table-border-006.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-break/table/table-border-006.html). The two rows fit in the first column only if the bottom border is ignored. After fragmentation the test image matches the unchanged reference byte for byte. The related sample gained 93 files and 131 checks over row sizing.

* [Inline wrapping](blitz/patches/tables/0004a-avoid-inline-breaks.patch) uses a [non-inherited Stylo property](stylo/patches/0002-wrap-inside.patch). An inline table starts a new formatting context, so the outer avoidance ends there. The inner span keeps XX and YY together. The test and reference now show two lines and match byte for byte. A span at the start of the formatting context keeps normal breaks as a last resort. A change to the property rebuilds the inline runs. Parley’s no-wrap mode still limits emergency wrapping of oversized spans following other text and priorities between nested spans.
* [Column breaks](blitz/patches/tables/0004b-fragment-table-rows.patch) use whole row boundaries when balancing columns and painting table fragments. The fractional row case now measures 100px instead of 105px, and the second row in the visual test moves to the next column. Its green square matches the reference pixel for pixel. This covers horizontal tables with independent rows. Splitting spanning cells, repeated headers and fragment-specific hit testing remain open.

The runner applies both fixes before measuring the anonymous stage. It copies the locked Stylo 0.26.0 source to the scratch directory, checks the tree of patched files and configures Cargo there. Builds and Clippy use the same copy. CSS and SVG baseline runs end at borders and do not use the override.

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

The default and pull request runs cover 679 files. They include the 594 files whose results changed in the table samples and [85 controls](blitz/controls.txt). The controls include 61 files that passed at every saved stage but regressed in the WPT results for Blitz PRs [#783](https://github.com/DioxusLabs/blitz/pull/783), [#1370](https://github.com/DioxusLabs/blitz/actions/runs/49779344972/job/153358201905) or [#1700](https://github.com/DioxusLabs/blitz/pull/1700). Ten passing controls come from first-letter and generated counter proposals [#1740](https://github.com/DioxusLabs/blitz/pull/1740) and [#1949](https://github.com/DioxusLabs/blitz/pull/1949). Five more guard [regressions from the combined run](blitz/results/coverage/README.md#five-regression-controls). Three controls exercise last-resort wrapping and dynamic style changes. The sparse checkout includes the forced-colors directory for the control outside CSS and SVG.

Every Monday [CI](.github/workflows/blitz.yml) tracks Blitz main and runs both full table samples. At the pinned WPT revision these cover 732 table files and 1,768 related CSS files. The focused selection is deliberately biased. Use a manual workflow run with `wpt` selected to run CSS and SVG. Clear `track` to use the pinned Blitz revision.

| When | Command |
|---|---|
| Inspect saved results offline | `python3 scripts/compare.py` |
| Replay the four crash fixes | `python3 scripts/replay_crashes.py --out .runs/crashes` |
| Edit a patch | `python3 scripts/run.py --lint` |
| Change layout or painting | `python3 scripts/run.py --suite tables --images` |
| Reproduce the 22 table sample reports | `python3 scripts/run.py --suite all --exact` |
| Reproduce the CSS and SVG baseline | `python3 scripts/run.py --suite wpt --exact` |
| Run CSS and SVG on current Blitz | `python3 scripts/run.py --track --suite wpt --lint` |
| Check for patch conflicts on current Blitz | `python3 scripts/run.py --track --apply-only` |
| Reassess all ten stages on current Blitz | `python3 scripts/run.py --track --suite all --lint` |

Each patch must preserve earlier passes and reproduce its saved file and subtest gains, including assertions in files that still fail. A missing gain fails the run even if another test starts passing or a later patch recovers it. The comparison and CI summary list gains that already pass upstream. A patch that adds no passing files in the table, focused or WPT suite still needs review.

The saved runs used macOS on Apple silicon, Rust 1.99.1 and Vello CPU. Exact mode also compares every status and subtest name, ignoring timing. Fonts and platform differences can affect rendering. Check missing gains on the same host before attributing them to a patch.

## Keep the patches useful

Before recording a Servo or Stylo patch, format the changed Rust files in the source checkout. Use Servo's arguments from `python/servo/testing_commands.py` for Servo and the pinned Stylo `rustfmt.toml` for Stylo. Regenerate the diff from the formatted source so the hunk lengths, blob IDs and tree pins agree.

```sh
rustup toolchain install 1.99.1 --profile minimal --component rustfmt
RUSTUP_TOOLCHAIN=1.99.1 python3 scripts/check_patch_format.py
```

The check fetches pinned sources into `.cache` and applies each patch to a private Git index. It runs rustfmt on Rust files after each step, including both Blitz Stylo sequences. Existing formatting differences are allowed only on the original unchanged lines. The check leaves the working files and normal index alone and needs no build or WPT run. For an offline Servo check use `--project servo --sources .runs/servo-pair` with the two local source clones. For Blitz use `--project blitz` and a `blitz-stylo` clone at the revision published in Stylo 0.26.0.

Check current Blitz after upstream table changes and before rebasing. Add `--fixed-wpt` to a tracking run to isolate engine changes from WPT changes. Review gains that now pass upstream, new failures and missing tests. Shrink or retire a patch when upstream covers its behavior. A conflict alone tells you little about whether the fix still matters.

Use `--apply-only` to keep the staged checkout. The runner prints the Git tree after each patch and checks it against the pins. When intentionally refreshing a patch, review the new tree, update its pin and rerun both suites before replacing the evidence.

Check [both sides of visual changes](blitz/results/border-images.csv). Of 70 new visual passes from borders, 62 matched an unchanged reference. Eight references changed too. The related CSS sample comes from [a fixed list](blitz/related.txt) of tests mentioning tables outside the two table suites.
