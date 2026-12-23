# Detached stylesheets and first-letter layout in Blitz

**414 more URLs and 1,074 more named assertions passed. No passes were lost.** The four first-letter regressions from the trial now match their reference PNGs exactly. The pass rate rose from 42.05% to 42.83% of reported URLs.

| Cumulative Blitz build | Passing URLs | URLs gained / lost | Named assertions gained / lost |
|---|---:|---:|---:|
| 0020 + Stylo | 22,332 | — | — |
| 0021 · Detached stylesheets | 22,358 | 26 / 0 | 1,029 / 0 |
| 0022 · Font synthesis | 22,360 | 2 / 0 | 0 / 0 |
| 0023 · First-letter layout and paint | 22,746 | 386 / 0 | 45 / 0 |

All [1,488 changes](changes.csv) were failures that became passes. Instance zero denotes the URL. Positive numbers identify repeated occurrences of the same assertion name. A passing URL can also have passing named assertions, so the columns overlap. Of the 414 gained URLs, 362 pass in all four comparison browsers, 51 in three and one in two. The stylesheet patch also improved assertions in 12 URLs that still fail. [Stage totals and Git trees](stages.csv) include a digest of every reported status.

The [exploratory runs](../README.md) used separate samples after 0015. This replay starts at the [0020 candidate](../../candidates/README.md) with its Stylo override. Each stage includes the preceding changes. The default table replay is separate.

## Standalone patches on Blitz main

[Private review #6](https://github.com/jonathanKingston/browser-engine-experiments/pull/6) shows only 0022 against a temporary base because the patch is already on the experiments repo's main branch. On [Blitz main at f2062883](https://github.com/DioxusLabs/blitz/commit/f2062883f201ee434245fd75564cfbe7f25a4a79), the two font cases raised the targeted pass count from 291 to 293 of 895 with no losses.

[Private draft #5](https://github.com/jonathanKingston/browser-engine-experiments/pull/5) contains [0021](../../../patches/0021-detached-stylesheets.patch), which applies directly to that same commit. The [290 targeted URLs](detached-main.csv) include all 38 URLs that changed in the original stylesheet run and 252 controls. Each URL passed in at least two comparison browsers. Both runs used the same Vello CPU settings, the pinned WPT revision and the unmodified dependency versions. Neither run included 0022 or any other candidate.

| Build | Pass | Fail | Timeout | Skip |
|---|---:|---:|---:|---:|
| Main | 105 | 157 | 16 | 12 |
| Main + detached stylesheets | 131 | 131 | 16 | 12 |

The 26 URL gains and 1,029 named gains exactly match the [0021 rows](changes.csv), including repeated names. Every control kept its result. The native removal and reinsertion test failed on main and passed with 0021. The other three `cssom_` tests passed in both runs.

The standalone patch produces tree `d993ad62aa00132cdfbe3d99f916d79639c3188b`. Only the cumulative replay needs the [extra descriptor setter changes](../../../patches/interop/0021-counter-descriptors.patch) for the local counter-style code introduced by 0020. The replay applies both pieces at stage 0021 to preserve the original tree.

## Selection

Each URL needed a full pass from at least two distinct products among Chrome, Firefox, Servo and Ladybird. The [four browser reports](../runs.json) use the same [WPT revision](../../../pins.json) as Blitz. A standalone pass qualifies. A harness must finish with `OK`, report at least one assertion and pass all of them. Query strings stay distinct. A named change needs two votes for that name and occurrence within the same URL. The script stops for review if a changed name lacks those votes.

Of 68,140 URLs in Blitz’s `full` inventory, **53,222 qualified**. Exactly two products passed 7,415 URLs, three passed 13,388 and four passed 32,419. This includes the earlier [31,747 CSS and SVG URLs](../urls.csv.gz), [21,471 other URLs](../other.csv.gz) and four CSS charset variants missing from the earlier CSS inventory.

At each stage the runner logged 113 [non-UTF-8 skips](omitted.csv) without JSON rows. Of 53,109 reported URLs, 1,195 were skips, leaving **51,914 executed**. The 2,815 timeouts and five crashes remain in the denominator. A clean 0020 replay exactly reproduced all statuses and named subtests from the saved full report on this subset.

## What changed

* [0021 · Detached stylesheets](../../../patches/0021-detached-stylesheets.patch) lets a script retain the original Stylo sheet. Its owner becomes null on removal. Rule lists and declarations stay usable, and a detached edit no longer notifies the old document's stylist. A reinserted owner can acquire a different sheet. Weak wrapper caching and a live `document.styleSheets` keep the list current. The native DOM check retains the sheet, its rules and a declaration across removal and reinsertion. Constructed stylesheets and `replaceSync()` remain separate work.
* [0022 · Font synthesis](../../../patches/0022-font-synthesis-style.patch) carries the computed style-synthesis policy into glyph and shadow painting. This allows matching a real italic face while suppressing artificial skew when synthesis is disabled. It independently improves [style](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-fonts/font-synthesis-style.html) and [binary font](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-fonts/font-synthesis-style-binary.html) coverage.
* [0023 · First letter](../../../patches/0023-first-letter.patch) adapts the pseudo node idea from @bahadirdogru’s [Blitz #1740](https://github.com/DioxusLabs/blitz/pull/1740). It reuses the existing pseudo lifecycle for image loads and restyles. Parley scans grapheme clusters in each source node, carrying the punctuation search across inline boundaries. List markers precede the search. A preserved break or an in-flow atomic box ends it. Adjacent fragments from one text node share a UTF-8 source range so selection offsets survive a length-changing text transform.

All 339 qualifying CSS2 punctuation URLs passed after 0023. The [punctuation and spacing test](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-pseudo/first-letter-punctuation-and-space.html) passed all 43 assertions, up from 35 in the trial. A grid item accounts for the other two new named passes.

Of the 384 visual gains at 0023, [383 matched the previous, unchanged reference PNG byte for byte](images.csv). The [floated first letter](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-pseudo/first-letter-002.html) passed within the runner’s tolerance. Floated drop caps remain unsupported. Both visual gains at 0022 matched the unchanged references exactly.

The [comparison with #1740](../first-letter-split/README.md) isolates the text offset fix and measures the letter selection changes separately.

## Four regressions from the trial

All four were passing at 0020 and stayed passing through 0023. They add zero to the gains. On 0023 the four test PNGs exactly match their respective references.

| Test | What the comparison shows |
|---|---|
| [Static image](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-pseudo/first-letter-background-image.html) | Both sides changed. A tiled lime PNG on the letter now matches the solid lime reference. |
| [Dynamic image](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-pseudo/first-letter-background-image-dynamic.html) | Both sides changed. Adding the class after a style flush also paints the image. |
| [Preserved newline](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-pseudo/first-letter-with-preceding-new-line.html) | Neither side changed. The empty first line prevents styling text on the next line. |
| [Disabled font synthesis](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-fonts/font-synthesis-style-first-letter.html) | Neither side changed. The first letter uses the upright glyph when the font lacks an italic face. |

Three more controls caught issues while developing the image path. The [cat image](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-backgrounds/background-image-first-letter.html) now appears on both the pseudo and the reference span. A glyph rectangle provides a local background box for borderless text. A trial that used it for arbitrary backgrounds broke [fixed positioning](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-backgrounds/background-attachment-fixed-inline-scrolled.html) and [border clipping](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-backgrounds/background-clip/clip-border-area-box-decoration-break.html). The final patch leaves those cases on the existing paint path. Both controls keep their original output. These passes do not establish support for viewport attachment, border painting or slicing backgrounds across fragments.

## Reproduce

Use the [download instructions](../README.md#reproduce-the-analysis) to put the four original compressed reports in `.runs/interop`. The [replay](../../../../scripts/replay_interop.py) checks the recorded hashes, builds and WPT revision. Run these commands from the repository root with the locked Rust dependencies available.

```sh
python3 scripts/replay_interop.py .runs/interop-patches
python3 -m unittest discover -s tests -p 'test_interop*.py'
```

The script uses the original 0001 and 0002 from this repository at commit `9308f3d6`, the candidate series through 0020 and [the Stylo counter-style patch](../../../../stylo/patches/0001-enable-counter-style.patch). This keeps the table changes in the comparison identical to the [full 0020 run](../../full/README.md). Each cumulative tree must match the recorded Git tree. Recheck or drop each patch when upstream covers its cases, including retained rule mutation, reinsertion, dynamic background images and the original four controls.

The runner filters Blitz’s normal `full` selection by exact manifest URL before executing tests. It keeps [the existing Web IDL quarantine](../../full/README.md#one-extra-skip), Vello CPU and eight Rayon threads. The build-only runner changes are restored before the next patch. The output contains logs, JSON reports, PNGs and the same CSVs as this directory. Add `--summarize` to reuse the reports. The test suite reconstructs the four normalized reports from the historical 0020 results and the saved per-occurrence changes, then checks their SHA-256 digests.
