# Replaying the Linux changes after the Mac series

Use this material in the private experiments repository. The [manifest](manifest.json) and [table](manifest.csv) describe sixteen ordered source patches from fifteen private reviews. Apply the Acid3 changes first, then layout. All names are unnumbered. Leave stages 567 through 790 and later Mac work in their current order. Coordinate new numbers after identifying the final integrated parent.

The reference input is the [formatted stage 566 series](https://github.com/jonathanKingston/browser-engine-experiments/tree/2018185026d2f8703ef176528ae52c1ac648260b), including the stage 531 historical results. The object loader uses the existing raster path. The parent already supplies URL reflection and animated rectangles. Omit the superseded #76 and the temporary SVG carries. Use both parts of #83 in sequence. The #91 implementation precedes the independent zero-font change. The original private review branches have different predecessors.

| Patch | Private review | Scope | Acid3 or layout |
| --- | ---: | --- | --- |
| [screenmedia](servo/acid3-local/screenmedia.patch) | [#73](https://github.com/jonathanKingston/browser-engine-experiments/pull/73) | Evaluate screen color depth and ranges | 46 |
| [iteratorremoval](servo/acid3-local/iteratorremoval.patch) | [#74](https://github.com/jonathanKingston/browser-engine-experiments/pull/74) | Move NodeIterator references on subtree removal | 2 |
| [xmlbytes](servo/acid3-local/xmlbytes.patch) | [#78](https://github.com/jonathanKingston/browser-engine-experiments/pull/78) | Stop XML parsing on invalid encoded input | 70 |
| [iframesvg](servo/acid3-local/iframesvg.patch) | [#80](https://github.com/jonathanKingston/browser-engine-experiments/pull/80) | Expose same-origin SVG documents in frames | 74 |
| [htmlpop](servo/acid3-local/htmlpop.patch) | [#83](https://github.com/jonathanKingston/browser-engine-experiments/pull/83) | Observe parser removal of object elements | 69 |
| [objectchild](servo/acid3-local/objectchild.patch) | [#83](https://github.com/jonathanKingston/browser-engine-experiments/pull/83) | Create document navigables without replacing raster handling | 69 |
| [objectdocs](servo/acid3-local/objectdocs.patch) | [#84](https://github.com/jonathanKingston/browser-engine-experiments/pull/84) | Return accessible object windows and documents | 74 79 |
| [xmlmatch](servo/acid3-local/xmlmatch.patch) | [#86](https://github.com/jonathanKingston/browser-engine-experiments/pull/86) | Report unmatched XML end tags before running scripts | 80 |
| [textcount](servo/acid3-local/textcount.patch) | [#91](https://github.com/jonathanKingston/browser-engine-experiments/pull/91) | Count addressable SVG text before text transforms | 77 |
| [zerometrics](servo/acid3-local/zerometrics.patch) | [#87](https://github.com/jonathanKingston/browser-engine-experiments/pull/87) | Use zero font metrics at zero font size | visual |
| [flexbreaks](servo/layout-local/flexbreaks.patch) | [#64](https://github.com/jonathanKingston/browser-engine-experiments/pull/64) | Honor forced flex line breaks in columns | layout |
| [columnrepaint](servo/layout-local/columnrepaint.patch) | [#65](https://github.com/jonathanKingston/browser-engine-experiments/pull/65) | Repaint changed multicolumn fragments | layout |
| [columnslice](servo/layout-local/columnslice.patch) | [#66](https://github.com/jonathanKingston/browser-engine-experiments/pull/66) | Slice backgrounds and shadows across columns | layout |
| [rootgroup](servo/layout-local/rootgroup.patch) | [#69](https://github.com/jonathanKingston/browser-engine-experiments/pull/69) | Group root filter effects | layout |
| [areainset](servo/layout-local/areainset.patch) | [#70](https://github.com/jonathanKingston/browser-engine-experiments/pull/70) | Resolve single-area anchor insets | layout |
| [nooverflow](servo/layout-local/nooverflow.patch) | [#72](https://github.com/jonathanKingston/browser-engine-experiments/pull/72) | Re-evaluate anchor fallback overflow | layout |

## Generate an isolated source tracker

Use absolute paths. Set `payload` to this directory, `tracker` to the clean numbered experiments checkout, `sources` to the directory of existing pinned Git repositories and `proposed` to a new directory. The html5ever repository must contain `d7232d746d3112f08926d169591576bd12fe2fdf`. Keep it separate from the xml5ever checkout. The tool uses local objects offline.

```sh
(cd "$payload" && shasum -a 256 -c SHA256SUMS)
python3 -B "$payload/rebase.py" --payload "$payload" --tracker "$tracker" \
  --sources "$sources" --through zerometrics --out "$proposed"
(cd "$proposed" && shasum -a 256 -c SHA256SUMS)
```

For the six layout patches use `--through nooverflow` and a fresh output directory. To reuse a clean applied base, replace `--sources "$sources"` with `--replay "$base_replay"` and supply `--html5ever "$sources/html5ever"` if necessary. Review `source.json` and `prefixes.json` in the output. The script checks application and reversal. Review source conflicts manually. Repeat the Rust formatting guard. A new base requires fresh measurements even if all patches apply unchanged.

## Validate on macOS

Keep one build queue. Set `replay` to a dedicated build directory, `wpt` to the clean pinned suite and `evidence` to a fresh directory outside both checkouts. The Acid3 target is `zerometrics`. For the complete series, repeat both confirmations at `nooverflow` and keep the two sets distinct.

```sh
(cd "$wpt" && shasum -a 256 -c "$payload/WPT-SHA256SUMS")
target=$(cat "$proposed/target.txt")
python3 -B "$proposed/scripts/replay_servo.py" --out "$replay" \
  --sources "$sources" --through "$target" --build --jobs 4
python3 -B "$proposed/scripts/servo_acid3.py" --out "$replay" \
  --stage "$target" --wpt "$wpt" --evidence "$evidence"
```

Require two fresh 100/100 runs on an identical binary with unchanged resources and WPT checkout. Retain the SHA-256, original reports and logs. Compare the separate visual page with its own reference on the same host and viewport. Save both PNGs and count different pixels. Preserve history privacy, tests, timeouts, expectations and references.

The [429 URLs](urls/acid-controls.txt) cover the Acid3 comparison. Use [261 controls](urls/child-controls.txt) through `objectchild`, the same [21 controls](urls/object.txt) at `objectchild` and `objectdocs`, then [207 controls](urls/getters-tail-controls.txt) at `objectdocs` and `zerometrics`. Reuse reports from the identical binary. Repeat the invalid-image fallback and outer SVG resize twice more per side. Inspect raw failures, missing subtests, errors and crashes.

Keep the [86 layout controls](urls/layout-smoke.txt), [earlier Mac selection](urls/layout-mac.txt) and [1,998 layout URLs](urls/layout.txt) separate from numbered confirmation. Compare against the exact Mac parent. Store paired results by platform. Leave full-run totals unchanged. Coordinate before merging any series.
