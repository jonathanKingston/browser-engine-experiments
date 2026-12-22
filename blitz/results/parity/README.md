# Reading the WPT comparison

[Full-run history](progress.md) · [Current results by area](areas.csv) · [Individual losses](losses.csv)

Each row compares the same URL variants at WPT `c154e12b61df783fb65da501f1b414c4a35db3bb`. A passing URL earns one point, regardless of assertion count. The Chrome, Safari, Firefox and Ladybird columns count each browser’s passes on the same URLs.

## Patch batches

The [0020 candidate](../candidates/stages.csv) uses the original column sizing and collapsed border patches. The [coverage experiment](../coverage/README.md) adds first-letter styling, embedded images and generated counters. The `fixes` run includes [all six follow-ups](../coverage/fixes.csv) through counter descriptors.

Those follow-ups recover the five original losses but lose **14 other URLs** and **two assertions**. Ten URL losses concern table layout, three involve counters or calculated integers, and one concerns forced colors. Both assertions come from the same table baseline test.

The combined replay starts at `fixes` and applies the batches below in [run order](runs.csv). Each step has its own focused tests. Full runs keep the same URLs throughout. Batches in [pending.csv](pending.csv) come last and have no full run yet.

| Batch | What the report covers |
|---|---|
| [controls](controls/README.md) | Combining CSSOM changes with the separate [crash fixes](../crashes/README.md) and [table series](../tables/README.md) |
| [inlineframes](inlineframes/README.md) | Frame load events and lazy loading |
| [tableboxes](tableboxes/README.md) | Table wrappers, track visibility and sizing with local Taffy and Stylo changes |
| [canvaspaths](canvaspaths/README.md) | Canvas 2D, hidden content and both sides of changed visual comparisons |
| [raster](raster/README.md) | 19 image and filter patches tested against the same canvas, resource and origin controls |
| [loading](loading/README.md) | Image events, decoding, orientation, intrinsic sizing and SVG viewports |
| [positioning](positioning/README.md) | CSS anchors, position areas, fallback, visibility and transformed geometry |
| [activation](activation/README.md) | Scripted clicks, popovers, dialogs, details and their anchors |
| [matching](matching/README.md) | Relative and filtered selectors, language, container queries, containment and fragment links |
| [geometry](geometry/README.md) | Sticky positioning, client rectangles and 3D transforms |
| [vector](vector/README.md) | Inline SVG units, viewports, transform boxes, paint and attribute namespaces |
| [vertical](vertical/README.md) | Vertical text, bidirectional runs, CSSOM coordinates, form controls and flex sizing |
| [panics](panics/README.md) | Panics in hidden subtrees, wide tables, canvas blurs and anchors. Focused runs only. |
| [followups](followups/README.md) | Corrections to earlier patches, with focused results only |

## Which failures to work on

The [pinned reports](browsers.json) for [Chrome Stable, Safari Stable, Firefox Stable and Ladybird](https://wpt.fyi/results/?run_id=5161845493858304&run_id=5139477975269376&run_id=4837850072481792&run_id=6220889671335936) cover every selected URL. The priority queue starts with URLs all three stable browsers pass, then the rest of Chrome and Safari’s shared passes. Next come pairs including Firefox, then passes in just one stable browser. A result in Ladybird alone never places a URL in the queue.

Of 1,677 reported URLs that Ladybird passes and both Chrome and Safari miss, Firefox passes 618. The remaining 1,059 stay out of the queue. Altogether, 6,639 reported URLs have no stable-browser pass. The full runs still include these controls so regressions remain visible. The [area results](areas.csv) include distinct columns for the Chrome and Safari overlap, the broader eligible set, and the full sample. A blank priority percentage means there are no such tests in that area.

## Scope

* Blitz uses the [pinned engine](../../pins.json), Vello CPU on macOS arm64 and eight Rayon threads. It reports PASS only for a full URL pass. Its normal filter and the [existing quarantine](../coverage/run.json) apply. Skips, timeouts and crashes stay in the denominator.
* Chrome 159.0.8154.59, Firefox 162.0 and Ladybird 1.0-37be42b5a8c ran on Linux. Safari 27.2 ran on macOS. A standalone result must be PASS. A harness must be OK with at least one assertion and every assertion passing. Each compressed list contains that browser’s passing URLs on the selected inventory. Import checks the download, build, revision, duplicates and complete coverage first.
* Of 68,140 selected URLs, 68,026 appear in the Blitz reports. The history and area counts use those 68,026. The all-selected row also counts the [114 omitted non-UTF-8 skips](../full/omitted.txt), including 105 Ladybird passes. The table sample uses `css/CSS2/tables/` and `css/css-tables/`. Area names use up to two directory components. Query variants count separately.
* These are results on the Blitz selection. Differences in fonts, test drivers, script support and timing can affect results. A matching reference image can also hide an error that affected both renderings. Inspect the individual comparisons before claiming support for an entire feature.

## Reproduce

From the repository root, check the scores offline and generate a list of failing URLs. The replay needs the same engine and WPT caches as the [coverage experiment](../coverage/README.md#replay). Use a fresh output directory for each replay. Add `--through` with a batch name from the [list above](#patch-batches) to stop the combined replay at that batch.

```sh
python3 scripts/parity.py --check --queue /tmp/blitz-wpt.txt
python3 scripts/replay_coverage.py --out .runs/coverage-fixes --full-fixes
python3 scripts/replay_parity.py --out .runs/combined --focused --full
```

To rebuild any pass list, fetch the corresponding `raw_results_url` from [browsers.json](browsers.json). Run `python3 scripts/parity.py --import-browser safari /tmp/safari.json` with the product and download path. Imports accept JSON and gzip. The report hash covers uncompressed bytes.

The first two checkpoints reuse the [0020](../full/0020.json.gz) and [coverage](../coverage/full.json.gz) reports. Later checkpoints store only changed rows with all their ordered assertions. The [run list](runs.csv) records the engine tree and digest of the entire reconstructed report, ignoring timings and diagnostics. In the losses file, occurrence zero denotes the URL and positive indices distinguish duplicate assertion names. A blank status marks an absent assertion.

After testing a batch, `python3 scripts/parity.py --add STAGE TREE REPORT` checks the pins and URL set, appends the run and regenerates the tables. If the batch was in [pending.csv](pending.csv), delete its row there. Use a full report here. Keep focused results with the patches they exercise.
