# Blitz first-letter, embedded images and generated counters

The [five follow-up fixes](#five-regression-controls) were tested only on the five regressions. The full-suite figures below describe the earlier build through patch 0009.

The three changes and their supporting patches added **722 net passing URLs** versus [0020 with Stylo](../full/0020.json.gz). **43,819 of 68,140 selected URLs** still lack a pass. The original two-patch survey baseline passed 20,632 CSS and SVG URLs. The new result is 899 higher, including 182 gains already present at 0020.

| Scope | Pass / reported | Pass / selected | Gained / lost vs 0020 | Failed | Timed out | Crashed | Reported skips | Passing checks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Full at 0020 | 23,599 / 68,026 (34.69%) | 34.63% | 0 / 0 | 38,743 | 3,563 | 7 | 2,114 | 167,421 / 458,381 |
| Full with candidates | 24,321 / 68,026 (35.75%) | 35.69% | 727 / 5 | 38,023 | 3,560 | 7 | 2,115 | 168,949 / 459,024 |
| CSS and SVG at 0020 | 20,814 / 38,113 (54.61%) | 54.61% | 0 / 0 | 16,843 | 69 | 0 | 387 | 131,113 / 221,881 |
| CSS and SVG with candidates | 21,531 / 38,113 (56.49%) | 56.49% | 721 / 4 | 16,126 | 69 | 0 | 387 | 131,985 / 221,882 |

Both runs selected 68,140 URLs, including 38,117 under CSS and SVG. The final runner executed 65,911 and skipped 2,229. The JSON reports omit [114 non-UTF-8 skips](../full/omitted.txt), four under CSS. The selected rate includes every skip. The reported rate includes only those in the JSON. Checks count each named subtest or one result for a file without subtests. CSS and SVG are taken from the same full report.

[Run metadata](run.json) · [Compressed report](full.json.gz) · [URL and assertion changes](changes.csv) · [All areas](areas.csv)

### Largest gains

| Area | Gained | Lost |
|---|---:|---:|
| `css/CSS2` | 503 | 1 |
| `css/css-images` | 92 | 0 |
| `css/css-counter-styles` | 30 | 2 |
| `css/css-lists` | 30 | 0 |
| `css/css-pseudo` | 21 | 1 |
| `css/css-contain` | 20 | 0 |
| `html/semantics` | 6 | 0 |
| `css/css-sizing` | 4 | 0 |

## What passed

All [674 surveyed URLs](survey.csv) pass together. Of these, 662 were the predicted gains, two were partially failing files, and ten already passed. Those ten are in the [default controls](../../controls.txt). A control staying green contributes zero gains.

| Upstream work | Predicted gains passing | Partial files now passing | Passing controls retained |
|---|---:|---:|---:|
| [#1740](https://github.com/DioxusLabs/blitz/pull/1740) · `::first-letter` | 377 / 377 | 1 / 1 | 6 / 6 |
| [#1771](https://github.com/DioxusLabs/blitz/pull/1771) and [#1776](https://github.com/DioxusLabs/blitz/pull/1776) · image embedding and SVG sizing | 102 / 102 | 0 | 0 |
| [#1949](https://github.com/DioxusLabs/blitz/pull/1949) · `counter()` and `counters()` | 183 / 183 | 1 / 1 | 4 / 4 |

## Why each patch is here

This candidate series starts at [0020 and its Stylo override](../candidates/stages.csv). It uses the table patches at [9308f3d](https://github.com/jonathanKingston/browser-engine-experiments/commit/9308f3d6ee47477c13f52f996d8a025b25218ff6), the same versions used for the saved full 0020 run. It reuses 0022 and 0023 from the first-letter replay. The separate calc-size work, 0021 and the recovery patches are outside this comparison.

The [2,889 focused URLs](paths.txt) include the 674 surveyed cases, the 320 default cases and neighboring list, pseudo-element, image and HTML tests. On this set the series went from **1,213 to 1,921 passes**. It gained 712 and lost four. The [tree and score after each patch](stages.csv) and [all changed statuses](replay.csv) include transient regressions. Each row below compares against the previous row.

| Change | Gained | Lost | Behavior to check when retiring it |
|---|---:|---:|---|
| [Image embeddings](../../patches/coverage/0001-embedded-images.patch) | 102 | 1 | Load image resources on object and embed. Keep object fallback until decoding succeeds. Resolve SVGs with one or both dimensions absent. |
| [0022](../../patches/0022-font-synthesis-style.patch) | 0 | 0 | Respect disabled synthetic italics on the first letter. Recheck this control together with 0023. |
| [0023](../../patches/0023-first-letter.patch) | 389 | 2 | Style the original inline text by grapheme, including punctuation. Preserve source offsets, explicit line breaks and background updates. Floated drop caps remain incomplete. |
| [Embed lifecycle](../../patches/coverage/0002-embed-lifecycle.patch) | 1 | 0 | Keep hidden embeds hidden, invalidate an old image on navigation and dispatch load for completed resources. |
| [First-letter boundaries](../../patches/coverage/0003-first-letter-boundaries.patch) | 2 | 0 | Stop at initial typographic spaces and math. Preserve intervening punctuation and spaces. |
| [Generated counters](../../patches/coverage/0004-generated-counters.patch) | 177 | 1 | Resolve scoped counter text before constructing pseudo-elements. Share named styles and anonymous symbols with list markers while keeping marker affixes separate. |
| [Inside markers](../../patches/coverage/0005-inside-markers.patch) | 11 | 5 | Empty items still generate inside markers. Use the author’s marker font if specified. |
| [Stylo values](../../../stylo/patches/0002-content-visibility.patch) and [counter containment](../../patches/coverage/0006-counter-containment.patch) | 1 | 0 | Both auto and hidden imply style containment. This restores five lost assertions. General offscreen layout skipping remains out of scope. |
| [Embed source reflection](../../patches/coverage/0007-embed-src.patch) | 1 | 0 | Changing `embed.src` from script resets the previous SVG’s dimensions. |
| [Counter fallbacks](../../patches/coverage/0008-counter-fallbacks.patch) | 12 | 1 | Use decimal for an unknown style and negative CJK decimal values. Resolve simple extensions of built-in marker systems. |
| [List ordinals](../../patches/coverage/0009-list-ordinals.patch) | 22 | 0 | Reconcile HTML start, reversed and value with CSS counter operations, including negative numbers, nested lists and changes after initial layout. |

## Visual checks

[PNG comparisons](images.csv) cover the changed focused URLs and surveyed controls for which both runs wrote test and reference images. All ten controls match their final references byte for byte. Both sides changed for six controls. For example, `content-counter-004.xht` originally passed with no blue squares on either side. The final test and reference both paint twelve. Of 707 visual gains, 680 match an unchanged reference, 18 match a changed reference, and nine pass the runner’s comparison with different PNG bytes. Keep the latter separate when reviewing exact rendering.

The four focused losses were checked individually.

| Test | What changed |
|---|---|
| [Table caption](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/CSS2/lists/list-style-position-applies-to-015.xht) | Only the reference changed. Its empty item now paints a marker, exposing the missing result inside a caption. |
| [Calculated descriptors](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-counter-styles/counter-style-at-rule/descriptor-calc.html) | A computed range, pad, fixed start and additive weights are compared with literal descriptors. The marker fallback differs. |
| [HTML type mapping](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-counter-styles/counter-style-at-rule/redefine-attr-mapping.html) | Empty list items now reveal differences between HTML type hints and author rules that extend Japanese styles. |
| [Dynamic marker content](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-pseudo/marker-content-020.html) | Toggling a class that sets `::marker { content: none }` does not match the final static markup. |

## Review beyond the focused sample

The full run also lost [forced-colors-mode-19.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/forced-colors-mode/forced-colors-mode-19.html). Replaying this URL on either side of 0023 reproduced the change. Painting inline backgrounds exposes the missing distinction between forced color adjustment set to auto and none.

All previously passing named assertions still pass, and 816 more now pass. Three [SVG-in-object sizing tests](https://github.com/web-platform-tests/wpt/tree/c154e12b61df783fb65da501f1b414c4a35db3bb/html/rendering/replaced-elements/svg-embedded-sizing) now finish with failures instead of timing out. They reached 645 additional assertions, of which 600 passed and 45 failed.

Two other HTML tests need care when interpreting the totals.

* [Object image clicks](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/semantics/embedded-content/the-object-element/object-image-click.sub.html) changed from FAIL to SKIP. It used to report four failed clicks. The embedded image now lets the test reach an unsupported test-driver operation. It contributes no pass.
* [Allowed embed schemes](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/semantics/embedded-content/the-embed-element/embed-allowed-schemas.sub.window.js) still times out. The about case passes and execution reaches the data case, which now times out.

The original default run was independent of these experiments. The 320-URL replay matched the saved expectations at every stage. The ten new controls all passed on upstream, columns and borders. The candidate engine also passed 160 Rust library tests across the affected crates and 41 DOM integration tests.

## Five regression controls

All five passed on every one of ten runs at 0020, then failed on every one of ten runs after 0009. Each build produced a single, repeatable pair of test and reference images for each URL. After applying the fixes from a clean checkout, all five passed ten times each with byte-identical test and reference PNGs. See the [results and image hashes](repeats.csv) and [tree and status digests](fixes.csv).

| Follow-up patch | Passes out of five | What the image verifies |
|---|---:|---|
| [0010](../../patches/coverage/0010-marker-content-none.patch) | 1 | Toggling an ancestor class suppresses inside and outside markers, including images. |
| [0011](../../patches/coverage/0011-list-type-hints.patch) | 2 | HTML list types map to CSS names. Both sides still used decimal fallback for the Japanese styles at this step. |
| [0012](../../patches/coverage/0012-kana-counters.patch) | 2 | Both sides now show hiragana and katakana markers in the standard and iroha orders. |
| [0013](../../patches/coverage/0013-forced-colors.patch) and [Stylo 0003](../../../stylo/patches/0003-forced-colors.patch) | 3 | The forced-colors directory requests an active palette for both sides of each reftest. Only the text with `forced-color-adjust: none` retains its image. |
| [0014](../../patches/coverage/0014-table-captions.patch) | 4 | An in-flow table caption contains the orange block and its bullet. |
| [0015](../../patches/coverage/0015-counter-descriptors.patch) and [Stylo 0004](../../../stylo/patches/0004-calculated-counter-descriptors.patch) | 5 | Calculated ranges, padding, fixed offsets and additive weights produce the same markers as literal values. |

The test and reference both changed for the two counter-style tests and the dynamic marker test. For the caption and forced-colors tests the reference was unchanged. These patches cover the cases above. Full caption sizing, forced-colors media queries and arbitrary chains of custom counter styles remain outside this replay.

Two limits apply to every score in `forced-colors-mode/`. The runner turns the palette on by the directory name, for the test and its reference alike, as browsers configure this directory. `@media (forced-colors: active)` still does not match and `matchMedia` reports false, so a test and its reference can agree because both skip the rules in the query. Of the 31 URLs that pass after the [follow-ups](../parity/followups/README.md), four put rules in the query: `forced-colors-mode-09.html`, which also sets the colour outside it, `forced-colors-mode-58.html`, whose reference uses the same query, and `forced-colors-mode-57.html` and `59.html`, whose emoji look the same here without those rules. Frames did not inherit the palette until follow-up 33.

All five are [default controls](../../controls.txt), bringing the default suite to 325 URLs. The [three saved runs](default/run.json) cover only these five on upstream, columns and borders at the original table revision. The complete experimental series stays separate from the default engine pins.

Run the five URLs before the fixes and after each follow-up patch with

```sh
python3 scripts/replay_coverage.py --out .runs/five --regressions
```

## Replay

Run from the repository root with the pinned WPT checkout and Rust toolchain available. The [script](../../../scripts/replay_coverage.py) uses a fresh Blitz checkout and a local Stylo override. Git must have the historical table revision locally. Each invocation takes a new output directory. Omitting all suite flags checks that the patches apply without running WPT. The commands below reproduce the original survey through 0009.

```sh
python3 scripts/replay_coverage.py --out .runs/coverage-replay --focused --full
python3 -m unittest discover -s tests -p 'test_coverage.py'
```

The focused run filters Blitz’s manifest after its normal exclusions. The full run uses the original selection with the [same one-entry quarantine](run.json) as the baseline. Both use Vello CPU and eight Rayon threads. Replay compares URL status and ordered subtest names and statuses. Digests ignore timing and diagnostics. Repeated subtest names are numbered from one in the change files, with instance zero reserved for the URL. An empty status means the assertion was absent.
