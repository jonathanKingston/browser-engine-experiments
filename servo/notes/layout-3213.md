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
