# Reading the WPT comparison

[Full-run history](progress.md) · [Current results by area](areas.csv) · [Individual losses](losses.csv)

Each row compares the same URL variants at WPT `c154e12b61df783fb65da501f1b414c4a35db3bb`. A passing URL earns one point, regardless of assertion count. The gap is Blitz passes minus Ladybird passes. The two exclusive counts show where equal totals hide different support. A zero on both sides earns no credit for implementing a feature.

The first three builds use the historical table series from the [coverage experiment](../coverage/README.md). They predate the separate table and crash stacks. The `fixes` run includes **all six** coverage follow-ups through [counter descriptors](../coverage/fixes.csv). It recovers the five original losses, but introduces **14 other URL losses** and **two lost assertions**. Ten URL losses concern table layout, three involve counters or calculated integers, and one concerns forced colors. The two assertions are from the same table baseline test.

The [combined replay](controls/README.md) starts from that build and records each patch against its own control group. The [inline frame replay](inlineframes/README.md) adds completion events and lazy loading. The [table layout replay](tableboxes/README.md) adds a local Taffy override to the existing Stylo override. The [canvas replay](canvaspaths/README.md) compares both sides of every changed visual pass. The [image and filter replay](raster/README.md) checks the next 19 patches against the same canvas, resource and origin controls. The [image loading replay](loading/README.md) covers image events, decoding, orientation, intrinsic sizing and SVG viewports. The [anchor positioning replay](positioning/README.md) covers position areas, fallback, visibility and transformed geometry. The [activation replay](activation/README.md) checks scripted clicks, popovers, dialogs, details and their anchors. The [selector replay](matching/README.md) covers relative and filtered selectors, language, container queries, containment and fragment links. The [geometry replay](geometry/README.md) covers sticky positioning, client rectangles and 3D transforms. The [inline SVG replay](vector/README.md) covers user units, viewports, transform boxes, paint and attribute namespaces. The [writing modes replay](vertical/README.md) covers vertical text, bidirectional runs, CSSOM coordinates, form controls and flex sizing. The full runs retain the same inventory.

## Which failures to work on

The [pinned reports](browsers.json) for [Chrome Stable, Safari Stable, Firefox Stable and Ladybird](https://wpt.fyi/results/?run_id=5161845493858304&run_id=5139477975269376&run_id=4837850072481792&run_id=6220889671335936) cover every selected URL. The priority queue starts with URLs all three stable browsers pass, then the rest of Chrome and Safari’s shared passes. Next come pairs including Firefox, then passes in just one stable browser. A result in Ladybird alone never places a URL in the queue.

Of 1,677 reported URLs that Ladybird passes and both Chrome and Safari miss, Firefox passes 618. The remaining 1,059 stay out of the queue. Altogether, 6,639 reported URLs have no stable-browser pass. The full runs still include these controls so regressions remain visible. The [area results](areas.csv) include distinct columns for the Chrome and Safari overlap, the broader eligible set, and the full sample. A blank priority percentage means there are no such tests in that area.

## Scope

* Blitz uses the [pinned engine](../../pins.json), Vello CPU on macOS arm64 and eight Rayon threads. It reports PASS only for a full URL pass. Its normal filter and the [existing quarantine](../coverage/run.json) apply. Skips, timeouts and crashes stay in the denominator.
* Chrome 159.0.8154.59, Firefox 162.0 and Ladybird 1.0-37be42b5a8c ran on Linux. Safari 27.2 ran on macOS. A standalone result must be PASS. A harness must be OK with at least one assertion and every assertion passing. Each compressed list contains that browser’s passing URLs on the selected inventory. Import checks the download, build, revision, duplicates and complete coverage first.
* Of 68,140 selected URLs, 68,026 appear in the Blitz reports. The history and area counts use those 68,026. The all-selected row also counts the [114 omitted non-UTF-8 skips](../full/omitted.txt), including 105 Ladybird passes. The table sample uses `css/CSS2/tables/` and `css/css-tables/`. Area names use up to two directory components. Query variants count separately.
* These are results on the Blitz selection. Differences in fonts, test drivers, script support and timing can affect results. A matching reference image can also hide an error that affected both renderings. Inspect the individual comparisons before claiming support for an entire feature.

## Reproduce

From the repository root, check the tables offline and generate a working list. The replay needs the same engine and WPT caches as the coverage experiment.

```sh
python3 scripts/parity.py --check --queue /tmp/blitz-wpt.txt
python3 scripts/replay_coverage.py --out .runs/coverage-fixes --full-fixes
python3 scripts/replay_parity.py --out .runs/combined --focused --full
```

To rebuild any pass list, fetch the corresponding `raw_results_url` from [browsers.json](browsers.json). Run `python3 scripts/parity.py --import-browser safari /tmp/safari.json` with the product and download path. Imports accept JSON and gzip. The report hash covers uncompressed bytes.

The first two checkpoints reuse the [0020](../full/0020.json.gz) and [coverage](../coverage/full.json.gz) reports. Later checkpoints store only changed rows with all their ordered assertions. The [run list](runs.csv) records the engine tree and digest of the entire reconstructed report, ignoring timings and diagnostics. In the losses file, occurrence zero denotes the URL and positive indices distinguish duplicate assertion names. A blank status marks an absent assertion.

After testing a batch, `python3 scripts/parity.py --add STAGE TREE REPORT` checks the pins and URL set, appends the run and regenerates the tables. Use a full report here. Keep focused results with the patches they exercise.
