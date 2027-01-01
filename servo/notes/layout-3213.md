# Focused layout check on stage 3213

On 31 December 2026, Skim passed 755 of 1,464 selected web-platform tests with three layout patches applied together. That was 49 more passes than the stage 3213 control. All 706 pages that passed before still passed. The selection includes 112 tentative pages, three of them among the gains.

| Pages | Tested | Stage 3213 | With the three patches | Gained | Lost |
| --- | ---: | ---: | ---: | ---: | ---: |
| CSS gap decorations | 681 | 84 | 121 | 37 | 0 |
| System font fallback | 49 | 40 | 46 | 6 | 0 |
| Ruby emphasis | 194 | 97 | 103 | 6 | 0 |
| Adjacent controls | 540 | 485 | 485 | 0 | 0 |
| All pages | 1,464 | 706 | 755 | 49 | 0 |

The 49 gains were 44 visual tests and five pages that now pass every assertion. Across the same 5,385 assertions, passes rose from 1,489 to 2,435. All 946 gains were in CSS gap tests. Fourteen pages gained assertions but still had failures. Neither run skipped a selected page, crashed or timed out.

This comparison used the dummy media backend. The [full macOS run](../results/full/runs.json) used GStreamer. The focused results leave both the settled and full scores unchanged.

## How this affects the dotted line

We matched the full WPT URLs, including query strings, against the individual
reports for [gap decorations](../pending/laneoccupancy/),
[font fallback](../pending/systemuicascade/) and [ruby emphasis](../pending/rubyemphasismarks/).
Their 37, 6 and 6 gains are exactly the same 49 as in the combined run.
The settled subset went from 645 to 691 passes on 1,352 pages. The estimate
already included those 46 gains. Three tentative gap tests fall outside the
chart. Repeating the gains together adds no further URLs.

The dotted line counts each URL change once against the active build.
A page already passing cannot add another pass. If two reports disagree,
a loss takes precedence. The solid line changes only with a full run.

## A separate check with newer fixtures

On 31 December 2026 we compared the same two Skim builds on macOS arm64.
Both used dummy media, libwebrtc, separate content processes and one WPT
worker. The runner stayed at [the pinned WPT revision](https://github.com/web-platform-tests/wpt/tree/c154e12b61df783fb65da501f1b414c4a35db3bb).
The last WPT row uses a separate manifest of fixtures from [a newer WPT revision](https://github.com/web-platform-tests/wpt/tree/eaa8989234cc62199c2f2b5a9ae71de15a7720ad).

| Selection | Stage 3213 | With the three layout patches |
| --- | ---: | ---: |
| Pinned WPT selection | 30/39 | 32/39 |
| Additional pinned controls | 21/27 | 21/27 |
| Newer WPT selection | 39/39 | 39/39 |
| Named assertions in the newer selection | 323/323 | 323/323 |
| Separate Ladybird-native fixtures run in Skim | 3/3 | 3/3 |

The two 39-page selections have different URLs. Sixteen of the newer paths
also appear among the 27 controls at the older revision. Compare across
columns within each row. All 66 outcomes on the pinned stage 3213 build matched the archive.
The negative and spanner gap-decoration tests already appear in the 49 gains
below. Each also passed with the gap patch alone. The newer pages and the
three independent fixtures contribute no extra passes to the chart.

For each WPT selection, sort the URL paths with their leading slash and
write one per line with a final newline. The SHA-256 digests are
`2f71d50c0573236dc23736d24daa38c19f17e57c8ac89fdbdd6000573390a1a1`
for the 39 pinned pages and
`d0f97a1d3218e2197d3f81f1ef305e9f9a5a76cc0cae0645c93a303f4d6b007d`
for the newer selection.

One preliminary worker failed before any test started. We also excluded
a separate table experiment that lacked confirmation of a content process.
Neither contributed a result to these rows.

## What ran

Both optimized builds used macOS 27.0.1 on arm64, libwebrtc and multiple processes. The control ran first. Each run used a fresh profile and three WPT workers. The selected rows matched the separate macOS comparisons from the same day, including assertion names and results. All 540 adjacent controls had identical results in the two builds.

* [Stage 3213 at the measured revision](https://github.com/jonathanKingston/skim-engine/blob/90365522508f9f802e06e6aa15b86ac615493d5e/servo/pins.json) ends at `texsuboffset` on [Servo `158dd1a988`](https://github.com/servo/servo/commit/158dd1a9887feeb86dae5d533e8e57273a1ee848).
* The changes were [CSS gap decorations, #965](https://github.com/jonathanKingston/skim-engine/pull/965), [system font fallback, #961](https://github.com/jonathanKingston/skim-engine/pull/961) and [ruby emphasis, #962](https://github.com/jonathanKingston/skim-engine/pull/962). The [patches at the measured revision](https://github.com/jonathanKingston/skim-engine/tree/90365522508f9f802e06e6aa15b86ac615493d5e/servo/pending) applied in all six orders with the same final source trees.
* [WPT revision `c154e12b61`](https://github.com/web-platform-tests/wpt/tree/c154e12b61df783fb65da501f1b414c4a35db3bb) and [saved comparison](../results/batches/layout-3213.json.gz). The uncompressed JSON has SHA-256 `7d01d4e0678709c984d377ba2f8c55645066e7133fb3b3bc03fd223ced793cab`. It records all control rows and the replacement rows for the 63 pages that changed.

| Tree | Stage 3213 | With the three patches |
| --- | --- | --- |
| Servo | `28a471ba170d6470b2769efa1d81f5dbeb0f7e8e` | `e9c185ccbdb7cb786ba5be9d974abc71b5c5a9b9` |
| Stylo | `2313c7a402918c9b15266d4639c7437ddcbc84ed` | `e86d17e340df156bc5d9b536e89c95c6c1ea4078` |

The other 26 component trees were unchanged. The label `combined3213` in the saved comparison identifies the trial build.

## What still fails

Among 643 visual tests that failed both times, 82 CSS gap tests changed their pixels. On 73 of these, fewer pixels differed from the reference. The count stayed the same on nine. Three of those nine painted black where the reference called for blue and gold, increasing the color error. The separate CSS gaps build showed the same behavior.

- [column-gap-decorations-list-fill-track-reverse.tentative.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-list-fill-track-reverse.tentative.html)
- [column-subgrid-opposite-direction-rule-colors.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-subgrid-opposite-direction-rule-colors.html)
- [column-subgrid-parent-rule-break-none.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-subgrid-parent-rule-break-none.html)

## Pages that began passing

### CSS gap decorations (37)

- [column-rule-inset-interpolation.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/animation/column-rule-inset-interpolation.html)
- [gap-decorations-inset-neutral-keyframe-002.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/animation/gap-decorations-inset-neutral-keyframe-002.html)
- [column-gap-decorations-001.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-001.html)
- [column-gap-decorations-002.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-002.html)
- [column-gap-decorations-029.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-029.html)
- [column-gap-decorations-coincident-item-spanner.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-coincident-item-spanner.html)
- [column-gap-decorations-inset-overlap-negative.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-inset-overlap-negative.html)
- [column-gap-decorations-inset-overlap-spanner.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-inset-overlap-spanner.html)
- [column-gap-decorations-rule-visibility-items-all-001.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-all-001.html)
- [column-gap-decorations-rule-visibility-items-around-003.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-around-003.html)
- [column-gap-decorations-rule-visibility-items-around-004.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-around-004.html)
- [column-gap-decorations-rule-visibility-items-around-005.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-around-005.html)
- [column-gap-decorations-rule-visibility-items-around-006.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-around-006.html)
- [column-gap-decorations-rule-visibility-items-around-007.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-around-007.html)
- [column-gap-decorations-rule-visibility-items-around-009.tentative.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-around-009.tentative.html)
- [column-gap-decorations-rule-visibility-items-around-010.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-around-010.html)
- [column-gap-decorations-rule-visibility-items-between-002.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-between-002.html)
- [column-gap-decorations-rule-visibility-items-between-003.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-between-003.html)
- [column-gap-decorations-rule-visibility-items-between-005.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-between-005.html)
- [column-gap-decorations-rule-visibility-items-between-007.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-between-007.html)
- [column-gap-decorations-rule-visibility-items-between-008.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-between-008.html)
- [column-gap-decorations-rule-visibility-items-between-009.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-between-009.html)
- [column-gap-decorations-rule-visibility-items-between-010.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-between-010.html)
- [column-gap-decorations-rule-visibility-items-between-011.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-between-011.html)
- [column-gap-decorations-rule-visibility-items-between-012.tentative.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-between-012.tentative.html)
- [column-gap-decorations-rule-visibility-items-between-013.tentative.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-between-013.tentative.html)
- [column-gap-decorations-rule-visibility-items-between-014.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-between-014.html)
- [column-gap-decorations-rule-visibility-items-between-015.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-between-015.html)
- [column-gap-decorations-rule-visibility-items-between-016.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-between-016.html)
- [column-gap-decorations-rule-visibility-items-between-018.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-between-018.html)
- [column-gap-decorations-rule-visibility-items-empty-all.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-rule-visibility-items-empty-all.html)
- [column-gap-decorations-spanner-after-empty-lanes.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-spanner-after-empty-lanes.html)
- [column-gap-decorations-spanner-collision-insets.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-spanner-collision-insets.html)
- [column-subgrid-parent-rule-break-normal.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-subgrid-parent-rule-break-normal.html)
- [rule-visibility-items-computed.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/parsing/rule-visibility-items-computed.html)
- [rule-visibility-items-shorthand.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/parsing/rule-visibility-items-shorthand.html)
- [rule-visibility-items-valid.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/parsing/rule-visibility-items-valid.html)

### System font fallback (6)

- [system-ui-ar.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-fonts/system-ui-ar.html)
- [system-ui-ja-vs-zh.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-fonts/system-ui-ja-vs-zh.html)
- [system-ui-ja.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-fonts/system-ui-ja.html)
- [system-ui-ur-vs-ar.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-fonts/system-ui-ur-vs-ar.html)
- [system-ui-ur.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-fonts/system-ui-ur.html)
- [system-ui-zh.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-fonts/system-ui-zh.html)

### Ruby emphasis (6)

- [text-emphasis-ruby-001.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-text-decor/text-emphasis-ruby-001.html)
- [text-emphasis-ruby-002.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-text-decor/text-emphasis-ruby-002.html)
- [text-emphasis-ruby-003.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-text-decor/text-emphasis-ruby-003.html)
- [text-emphasis-ruby-003a.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-text-decor/text-emphasis-ruby-003a.html)
- [text-emphasis-ruby-004.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-text-decor/text-emphasis-ruby-004.html)
- [text-emphasis-ruby-004a.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-text-decor/text-emphasis-ruby-004a.html)

## Tab wrapping with ruby and gaps

On 1 January 2027, Skim passed **305 of 956 selected pages** with three patches applied together, up from **261** on stage 3213. Every previously passing page and assertion still passed. Fourteen pages gained passing assertions but still had failures.

| Check | Tested | Stage 3213 | With the patches | Gained | Lost |
| --- | ---: | ---: | ---: | ---: | ---: |
| Visual comparisons | 862 | 229 | 268 | 39 | 0 |
| Pages passing every harness assertion | 94 | 32 | 37 | 5 | 0 |
| All selected pages | 956 | 261 | 305 | 44 | 0 |
| Individual assertions | 4,248 | 454 | 1,400 | 946 | 0 |

The [December comparison](https://github.com/jonathanKingston/skim-engine/pull/993) included system font fallback. This comparison included tab wrapping in its place. The two selections share 849 pages. On those pages the outcomes agreed for both builds, including 4,236 named assertion results per build.

The 37 gap decoration gains, six ruby gains and all 946 assertion gains were already in the December report. The remaining gain, [pre-tab-001.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-text/white-space/pre-tab-001.html), was already in the individual tab report. Three of the 44 gains are tentative. The comparison adds no URLs to the estimate and leaves the full score unchanged.

### Where rendering still falls short

Of 82 visual tests that still failed and changed pixels, 73 had fewer mismatched pixels and nine had the same count. The patches preserved every pixel that previously matched. On seven Grid Lanes pages, however, the sum of squared color differences grew because some rules were black instead of the expected colors.

- [column-gap-decorations-list-fill-track-reverse.tentative.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-list-fill-track-reverse.tentative.html)
- [column-gap-decorations-list-grid-axis.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-list-grid-axis.html)
- [column-gap-decorations-list-rtl-track-reverse.tentative.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-list-rtl-track-reverse.tentative.html)
- [column-gap-decorations-list-rtl.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-list-rtl.html)
- [column-gap-decorations-list-track-reverse.tentative.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-gap-decorations-list-track-reverse.tentative.html)
- [column-subgrid-opposite-direction-rule-colors.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-subgrid-opposite-direction-rule-colors.html)
- [column-subgrid-parent-rule-break-none.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-gaps/grid-lanes/column-subgrid-parent-rule-break-none.html)

All 23 Grid Lanes fragmentation tests in the sample still failed. The patched build also logged 78 more graphics warnings on Grid Lanes pages. The patches remain under review.

### Build and selection

We used [stage 3213](https://github.com/jonathanKingston/skim-engine/blob/cc715d197d4cb37926b885afc510c25b1c3ca272/servo/pins.json), then applied [ruby emphasis](https://github.com/jonathanKingston/skim-engine/pull/962), [preserved tabs](https://github.com/jonathanKingston/skim-engine/pull/964) and [gap decorations](https://github.com/jonathanKingston/skim-engine/pull/965) in that order.

| Component | Stage 3213 | With the patches |
| --- | --- | --- |
| Servo | `28a471ba170d6470b2769efa1d81f5dbeb0f7e8e` | `7988543962042c7082fd615eed8e210b9c9ef006` |
| Stylo | `2313c7a402918c9b15266d4639c7437ddcbc84ed` | `e86d17e340df156bc5d9b536e89c95c6c1ea4078` |

Both optimized macOS arm64 builds ran headless with separate content processes, dummy media, libwebrtc and an in-memory clipboard. We alternated which build ran first at 800 × 600 CSS pixels and a device pixel ratio of 1. Each visual test had a separate reference capture on each build.

We matched full URLs at [the pinned WPT revision](https://github.com/web-platform-tests/wpt/tree/c154e12b61df783fb65da501f1b414c4a35db3bb). Of the 982 distinct pages in the three individual reports, we excluded 25 crash tests and [one pointer test](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/css-ui/resize-interactive.html) with ten assertions. The figures cover the 956 pages that ran. The full macOS run used GStreamer and remains at 115,113 passes out of 128,648 pages.

To check the overlap, take the union of the passing URL gains in the three [individual reports](https://github.com/jonathanKingston/skim-engine/tree/cc715d197d4cb37926b885afc510c25b1c3ca272/servo/pending). Keep query strings, prefix each URL with a slash, sort and append a line feed to each. The 44 lines have SHA-256 `a9247eac097c8f55013e0dd5d969d0689ddaa25f30288dcadc183b5239c273b5`, the same as the gains in this comparison.
