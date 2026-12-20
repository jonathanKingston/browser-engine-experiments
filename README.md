# Browser engine experiments

Small patches, the tests they change, and enough evidence to decide when to drop them.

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

Setup caches a shallow Blitz checkout and a sparse WPT checkout. The runner can do setup itself. It works in a fresh copy, reuses Cargo builds and writes logs, reports and a CSV under `.runs/`. The default runs 292 files whose results changed and six controls. This selection is deliberately biased. Use the full suites for pass rates.

| When | Command |
|---|---|
| Inspect saved results offline | `python3 scripts/compare.py` |
| Edit a patch | `python3 scripts/run.py --lint` |
| Change layout or painting | `python3 scripts/run.py --suite tables --images` |
| Reproduce all eight reports | `python3 scripts/run.py --suite all --exact` |
| Check for patch conflicts on current Blitz | `python3 scripts/run.py --track --apply-only` |
| Reassess all three patches on current Blitz | `python3 scripts/run.py --track --suite all --lint` |

The saved runs used macOS on Apple silicon, Rust 1.99.1 and Vello CPU. Exact mode compares every status and subtest name, ignoring timing. Fonts and platform differences can affect rendering. For other machines, omit `--exact` to compare builds on the same host.

## Keep the patches useful

Check current Blitz after upstream table changes and before rebasing. Add `--fixed-wpt` to a tracking run to isolate engine changes from WPT changes. Review gains that now pass upstream, new failures and missing tests. Shrink or retire a patch when upstream covers its behavior. A conflict alone tells you little about whether the fix still matters.

Use `--apply-only` to keep the staged checkout. The runner prints the Git tree after each patch and checks it against the pins. When intentionally refreshing a patch, review the new tree, update its pin and rerun both suites before replacing the evidence.

Check [both sides of visual changes](blitz/results/border-images.csv). Of 70 new visual passes from borders, 62 matched an unchanged reference. Eight references changed too. The related CSS sample comes from [a fixed list](blitz/related.txt) of tests mentioning tables outside the two table suites.
