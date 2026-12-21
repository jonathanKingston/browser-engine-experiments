# Browser engine experiments

Small patches, the tests they change, and enough evidence to decide when to drop them.

## Blitz tables

| Passing | Upstream | + [Column sizing](blitz/patches/0001-servo-columns.patch) | + [Collapsed borders](blitz/patches/0002-collapsed-borders.patch) | + [Row sizing](blitz/patches/0003-servo-rows.patch) | + [Anonymous tables](blitz/patches/0004-anonymous-tables.patch) | + [Track and cell fixes](#track-and-cell-fixes) |
|---|---:|---:|---:|---:|---:|---:|
| Table files | 347 / 732 | 367 | 439 | 465 | 610 | 641 |
| Visual comparisons | 248 / 545 | 252 | 322 | 327 | 470 | 497 |
| Table checks | 883 / 1,640 | 1,024 | 1,097 | 1,205 | 1,371 | 1,440 |
| Related CSS files | 954 / 1,768 | 983 | 1,094 | 1,110 | 1,199 | 1,229 |

This series adapts [Servo’s table algorithms](https://github.com/servo/servo/blob/eeea6a92549526fd70a8550caf68e0695ec1256f/components/layout/table/layout.rs) to [Blitz](https://github.com/DioxusLabs/blitz/tree/f2062883f201ee434245fd75564cfbe7f25a4a79). Taffy Grid still places the cells. Apply the patches in [this order](blitz/pins.json).

No previously passing table file failed. The fourth patch loses three files in the related CSS sample. Column sizing lost one assertion in [calc-size-table.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-values/calc-size/calc-size-table.html), which already failed other checks. The comparison prints that known loss. Seven skips and one timeout in the related sample stayed unchanged.

[Changed files](blitz/results/changes.csv) · [Table reports](blitz/results/tables) · [Related reports](blitz/results/related) · [Screenshots](blitz/results/screenshots)

### Track and cell fixes

Patches 5–10 add **31 passing table files** (83.3% to 87.6%), **69 passing table checks** and **30 passing related CSS files**. Every file and named subtest that passed after anonymous table construction kept passing at each step. The related sample reached 1,895 of 2,832 checks. The earlier losses remain visible in the full comparison.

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

Run `python3 -m unittest discover -s tests` to verify the saved gains and check every step for new regressions. The full comparison still exits with status 1 for the [three earlier related failures](#related-css-regressions).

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

#### Related CSS regressions

The related sample gained 92 files and lost three, for a net gain of 89 files and 127 checks. The comparison still reports these three losses and exits with status 1, including on an exact replay. The multicolumn assertion also appears as a separate subtest loss.

| Test | Observed result |
|---|---|
| [Break before second row](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-break/table/break-before-second-row.html) | The table overflows the second column and exposes red below the green square. |
| [Balance a fractional row](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-multicol/table/balance-table-with-fractional-height-row.html) | The column is 105px tall. The test expects 100px with a break between the two rows. |
| [Wrap inside an inline table](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-text/wrap-inside/wrap-inside-avoid-inline-table-child.html) | Both images used to be blank. Text now renders, but the line breaks after XX instead of keeping XX and YY together. |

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

Setup caches a shallow Blitz checkout and a sparse WPT checkout. The runner can do setup itself. It works in a fresh copy, reuses Cargo builds and writes logs, reports and a CSV under `.runs/`. The default runs 596 files whose results changed and six controls. This selection is deliberately biased. Use the full suites for pass rates.

| When | Command |
|---|---|
| Inspect saved results offline | `python3 scripts/compare.py` |
| Edit a patch | `python3 scripts/run.py --lint` |
| Change layout or painting | `python3 scripts/run.py --suite tables --images` |
| Reproduce all 22 reports | `python3 scripts/run.py --suite all --exact` |
| Check for patch conflicts on current Blitz | `python3 scripts/run.py --track --apply-only` |
| Reassess all ten patches on current Blitz | `python3 scripts/run.py --track --suite all --lint` |

The saved runs used macOS on Apple silicon, Rust 1.99.1 and Vello CPU. Exact mode compares every status and subtest name, ignoring timing. Fonts and platform differences can affect rendering. For other machines, omit `--exact` to compare builds on the same host.

## Keep the patches useful

Check current Blitz after upstream table changes and before rebasing. Add `--fixed-wpt` to a tracking run to isolate engine changes from WPT changes. Review gains that now pass upstream, new failures and missing tests. Shrink or retire a patch when upstream covers its behavior. A conflict alone tells you little about whether the fix still matters.

Use `--apply-only` to keep the staged checkout. The runner prints the Git tree after each patch and checks it against the pins. When intentionally refreshing a patch, review the new tree, update its pin and rerun both suites before replacing the evidence.

Check [both sides of visual changes](blitz/results/border-images.csv). Of 70 new visual passes from borders, 62 matched an unchanged reference. Eight references changed too. The related CSS sample comes from [a fixed list](blitz/related.txt) of tests mentioning tables outside the two table suites.
