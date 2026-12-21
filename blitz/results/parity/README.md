# Reading the WPT comparison

[Full-run history](progress.md) · [Current results by area](areas.csv) · [Individual losses](losses.csv)

Each row compares the same URL variants at WPT `c154e12b61df783fb65da501f1b414c4a35db3bb`. A passing URL earns one point, regardless of assertion count. The gap is Blitz passes minus Ladybird passes. The two exclusive counts show where equal totals hide different support. A zero on both sides earns no credit for implementing a feature.

The first three builds use the historical table series from the [coverage experiment](../coverage/README.md). They predate the separate table and crash stacks. The `fixes` run includes **all six** coverage follow-ups through [counter descriptors](../coverage/fixes.csv). It recovers the five original losses, but introduces **14 other URL losses** and **two lost assertions**. Ten URL losses concern table layout, three involve counters or calculated integers, and one concerns forced colors. The two assertions are from the same table baseline test.

## Scope

* Blitz uses the [pinned engine](../../pins.json), Vello CPU on macOS arm64 and eight Rayon threads. It reports PASS only for a full URL pass. Its normal filter and the [existing quarantine](../coverage/run.json) apply. Skips, timeouts and crashes stay in the denominator.
* The comparison uses [Ladybird on Linux at wpt.fyi](https://wpt.fyi/results/?run_id=6220889671335936), version `1.0-37be42b5a8c`. A standalone result must be PASS. A harness must be OK with at least one assertion and every assertion passing. The [compressed list](ladybird.txt.gz) contains those passing URLs after intersecting with the Blitz selection. Import checks the download, build, revision, duplicates and complete coverage first.
* Of 68,140 selected URLs, 68,026 appear in the Blitz reports. The history and area counts use those 68,026. The all-selected row also counts the [114 omitted non-UTF-8 skips](../full/omitted.txt), including 105 Ladybird passes. The table sample uses `css/CSS2/tables/` and `css/css-tables/`. Area names use up to two directory components. Query variants count separately.
* These are results on the Blitz selection. Differences in fonts, test drivers, script support and timing can affect results. A matching reference image can also hide an error that affected both renderings. Inspect the individual comparisons before claiming support for an entire feature.

## Reproduce

From the repository root, check the tables offline or rebuild the reference from the original gzip bytes. The SHA-256 of the download is `7eb83ae9fc71f2ff5c587b1ed3b9f8da3f11d6d411c4dc317cf5c9c6cbf8e004`.

```sh
python3 scripts/parity.py --check
curl -fL 'https://storage.googleapis.com/wptd-results/c154e12b61df783fb65da501f1b414c4a35db3bb/ladybird-1.0-37be42b5a8c-linux-26.04-f7af3dcbae/report.json' -o /tmp/ladybird-wpt.json.gz
python3 scripts/parity.py --import-ladybird /tmp/ladybird-wpt.json.gz
python3 scripts/replay_coverage.py --out .runs/coverage-fixes --full-fixes
```

The first two checkpoints reuse the [0020](../full/0020.json.gz) and [coverage](../coverage/full.json.gz) reports. Later checkpoints store only changed rows with all their ordered assertions. The [run list](runs.csv) records the engine tree and digest of the entire reconstructed report, ignoring timings and diagnostics. In the losses file, occurrence zero denotes the URL and positive indices distinguish duplicate assertion names. A blank status marks an absent assertion.

After testing a batch, `python3 scripts/parity.py --add STAGE TREE REPORT` checks the pins and URL set, appends the run and regenerates the tables. Use a full report here. Keep focused results with the patches they exercise.
