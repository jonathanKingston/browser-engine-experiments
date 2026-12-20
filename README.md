# Browser engine experiments

Small patches, the tests they change, and enough evidence to decide when to drop them.

## Blitz tables

| Passing | Upstream | + [Column sizing](blitz/patches/0001-servo-columns.patch) | + [Collapsed borders](blitz/patches/0002-collapsed-borders.patch) |
|---|---:|---:|---:|
| Table files | 347 / 732 | 367 | 439 |
| Visual comparisons | 248 / 545 | 252 | 322 |
| Table checks | 883 / 1,640 | 1,024 | 1,097 |
| Related CSS files | 954 / 1,768 | 983 | 1,094 |

The two patches adapt [Servo’s table algorithms](https://github.com/servo/servo/blob/eeea6a92549526fd70a8550caf68e0695ec1256f/components/layout/table/layout.rs) to [Blitz](https://github.com/DioxusLabs/blitz/tree/f2062883f201ee434245fd75564cfbe7f25a4a79). Taffy Grid still places the cells. Apply the patches in [this order](blitz/pins.json).

No previously passing file failed. Column sizing lost one assertion in [calc-size-table.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-values/calc-size/calc-size-table.html), which already failed other checks. The comparison prints that known loss. Seven skips and one timeout in the related sample stayed unchanged.

[Changed files](blitz/results/changes.csv) · [Table reports](blitz/results/tables) · [Related reports](blitz/results/related) · [Screenshots](blitz/results/screenshots)

## Run it

Use Python 3.9+, Git and stable Rust with rustfmt and Clippy. On Ubuntu install build-essential, pkg-config, libssl-dev and libfontconfig-dev.

```sh
python3 scripts/setup.py
python3 scripts/run.py
```

Setup caches a shallow Blitz checkout and a sparse WPT checkout. The runner can do setup itself. It works in a fresh copy, reuses Cargo builds and writes logs, reports and a CSV under `.runs/`.

The default and pull request runs cover 310 files. They include the 243 files whose results changed and [67 controls](blitz/controls.txt). The controls include 61 files that passed at every saved stage but regressed in the WPT results for Blitz PRs [#783](https://github.com/DioxusLabs/blitz/pull/783), [#1370](https://github.com/DioxusLabs/blitz/actions/runs/49779344972/job/153358201905) or [#1700](https://github.com/DioxusLabs/blitz/pull/1700).

Every Monday [CI](.github/workflows/blitz.yml) tracks Blitz main and runs both full samples. At the pinned WPT revision these cover 732 table files and 1,768 related CSS files. Use those samples for pass rates. The focused selection is deliberately biased.

| When | Command |
|---|---|
| Inspect saved results offline | `python3 scripts/compare.py` |
| Edit a patch | `python3 scripts/run.py --lint` |
| Change layout or painting | `python3 scripts/run.py --suite tables --images` |
| Reproduce all six reports | `python3 scripts/run.py --suite all --exact` |
| Check for patch conflicts on current Blitz | `python3 scripts/run.py --track --apply-only` |
| Reassess both patches on current Blitz | `python3 scripts/run.py --track --suite all --lint` |

Each patch must preserve earlier passes and reproduce its saved file and subtest gains, including assertions in files that still fail. A missing gain fails the run even if another test starts passing or a later patch recovers it. The comparison and CI summary list gains that already pass upstream. A patch that adds no passing files in the table or focused suite still needs review.

The saved runs used macOS on Apple silicon, Rust 1.99.1 and Vello CPU. Exact mode also compares every status and subtest name, ignoring timing. Fonts and platform differences can affect rendering. Check missing gains on the same host before attributing them to a patch.

## Keep the patches useful

Check current Blitz after upstream table changes and before rebasing. Add `--fixed-wpt` to a tracking run to isolate engine changes from WPT changes. Review gains that now pass upstream, new failures and missing tests. Shrink or retire a patch when upstream covers its behavior. A conflict alone tells you little about whether the fix still matters.

Use `--apply-only` to keep the staged checkout. The runner prints the Git tree after each patch and checks it against the pins. When intentionally refreshing a patch, review the new tree, update its pin and rerun both suites before replacing the evidence.

Check [both sides of visual changes](blitz/results/border-images.csv). Of 70 new visual passes from borders, 62 matched an unchanged reference. Eight references changed too. The related CSS sample comes from [a fixed list](blitz/related.txt) of tests mentioning tables outside the two table suites.
