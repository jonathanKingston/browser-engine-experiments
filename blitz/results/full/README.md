# Blitz full WPT run

[Overall scores](../../../README.md#wpt-burndown) · [260 directories](coverage.md#directories) · [789 areas](coverage.md#areas) · [Counts by stage](areas.csv)

Blitz selected the same 68,140 URLs at every stage. It ran 65,912 and skipped 2,228. The JSON reports include 2,114 of the skips and omit [114 URLs with non-UTF-8 sources](omitted.txt). Rates use all 68,026 reported URLs. Each variant counts separately. The CSS and SVG comparison uses the same 38,113 reported URLs as [upstream CI’s selection](../wpt/run.json).

Blitz’s [`full` selection](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/wpt/runner/src/main.rs#L172-L190) excludes the `encoding` directory and its built-in blocklist. Its [manifest reader](https://github.com/DioxusLabs/blitz/blob/f2062883f201ee434245fd75564cfbe7f25a4a79/wpt/runner/src/manifest.rs#L84-L148) selects testharness tests, reference tests and crash tests. It omits worker, module and JS shell variants of JavaScript tests.

| Stage | Passed | Failed | Timed out | Crashed | Reported skips | URLs left |
|---|---:|---:|---:|---:|---:|---:|
| Upstream | 23,170 | 39,162 | 3,573 | 7 | 2,114 | 44,856 |
| 0001 | 23,220 | 39,112 | 3,573 | 7 | 2,114 | 44,806 |
| 0002 | 23,410 | 38,922 | 3,573 | 7 | 2,114 | 44,616 |
| 0015 | 23,528 | 38,814 | 3,563 | 7 | 2,114 | 44,498 |
| 0020 + Stylo | 23,600 | 38,742 | 3,563 | 7 | 2,114 | 44,426 |
| [0020 + regression fixes](recovery/README.md) | 23,607 | 38,743 | 3,559 | 3 | 2,114 | 44,419 |

The [126-URL follow-up](crashes/README.md) covers all three crashes in the last row and the seven preceding gains. Two crashing URLs now pass and the third reports four failures. The full table records the build before these three patches.

## One extra skip

The first two attempts stalled before Blitz could write its report. In the verbose run, [exceptions.html](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/webidl/ecmascript-binding/es-exceptions/exceptions.html) started and never returned. The rerun used Blitz’s timeout quarantine for that URL. The Web IDL and WebMCP check then completed with 136 URLs run and one skip. All 68,097 URLs that completed in the first 0015 attempt had the same status and pass count on replay.

The [runner](../../../scripts/run.py) adds that entry only while compiling the full suite, then restores the file. The URL stays in the denominator as `SKIP` at every stage. Revisit the entry when Blitz can complete the test. The separate CSS and SVG run uses Blitz’s original quarantine.

## What changed

[Changes through 0002](changes.csv) · [Changes after 0002](candidates.csv) · [Focused replay by patch](replay.csv)

The default series includes both [0000 sizing prerequisites](../../../README.md#blitz-tables) from 0001 onward and ends at 0002. The 0015 and 0020 snapshots use the [candidate trees](../candidates/stages.csv). The 0020 build also uses the [Stylo patch](../../../stylo/patches/0001-enable-counter-style.patch). The candidate CSV compares the same URL or named assertion at 0002, 0015 and 0020. Instance zero denotes a URL. Positive numbers distinguish repeated names. A blank status means the assertion did not appear in that report.

Check totals can change as tests reach new assertions. The sizing prerequisites enable five extra checks in `fixed-layout-2.html`. From 0001 onward, all 15 pass along with both identity checks and all four arithmetic checks in [calc-size-table.html](../calc-size.csv). At 0015, `relevant-mutations-lazy.html` went from a timeout with no named assertions to nine passes. At 0020, `animation-range-scroll-timeline.html` reported four failing assertions in place of a single file failure.

## Lost passes outside CSS and SVG

The candidate series recovered the [five earlier CSS losses](../candidates/README.md#five-recovered-passes). Four URLs outside CSS and SVG lost their pass. One additional file that already failed lost 34 assertions. The [six follow-up patches](recovery/README.md) recovered all four URLs and all 38 lost assertion passes across these files. The table records the original failures for comparison.

| First change | Test | Result at 0020 |
|---|---|---|
| 0008 | [Root scrollIntoView](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/dom/events/scrolling/scrollend-event-fired-for-scrollIntoView.html) | The `root-inline-end-block-end-behavior-auto` variant times out waiting for `scrollend`. Three other variants gained passes. |
| 0008 | [Focus centering](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/focus/focus-centers-element.html) | The inline scroll offset is 0. The test expects 824 ± 1. |
| 0014 | [Lazy loading after changing src](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/semantics/embedded-content/the-img-element/update-the-image-data/src-then-lazy-load.html) | Two `srcset` cases unexpectedly fire a load event. Six of eight assertions still pass. |
| 0014 | [DOMTokenList attribute coverage](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/dom/lists/DOMTokenList-coverage-for-attributes.html) | The file failed at both stages. Passing assertions fell from 132 to 98 because 34 checks found a `sizes` property where they expected `undefined`. |
| 0018 | [Image input with CSS content](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/html/rendering/replaced-elements/images/input-image-content.html) | At 0015, [test](input-image-content/0015-test.png) and [reference](input-image-content/0015-ref.png) both lacked the expected red dot. At 0020 the [test](input-image-content/0020-test.png) draws it and the [reference](input-image-content/0020-ref.png) is unchanged. The mismatch still counts as a failure. |

The updated replay included [41 URLs](focus.txt) and [nine more](follow-up.txt) in the same 5,650-URL selection at every stage. The replay CSV keeps the original comparison windows for these groups, starting upstream and at 0015 respectively. Those checks identify when each change first appeared. Every result matched the corresponding full run where both were available. The focused tests add nothing to the full totals.

## Reproduce

Run `python3 scripts/run.py --suite full` from the repository root for the [three pinned stages](run.json). Use `--exact` to check every status and subtest name against these reports. The runner uses a complete WPT checkout, Vello CPU and eight Rayon threads. The saved area CSV also includes 0015, 0020 and the regression fixes. A default replay writes just the pinned stages.

For the candidate snapshots, follow the [candidate replay](../candidates/README.md#reproduce) at 0015 and 0020. Before building, append the single entry from `quarantine` in [run.json](run.json) to `wpt/runner/timeout-quarantine.txt` in the disposable checkout. Keep the Stylo sizing override at both snapshots. Apply the additional Stylo counter patch after 0019, before 0020. Run the WPT binary with `--renderer vello-cpu full`, and copy each report before the next invocation. Add `--list` to inspect the selected URLs without running them.

Run `python3 scripts/replay_recovery.py --full` to replay the fixes after 0020. The [comparison](recovery/changes.csv) covers every changed URL and named assertion.

[Upstream](upstream.json.gz) · [0001](columns.json.gz) · [0002](borders.json.gz) · [0015](0015.json.gz) · [0020 with Stylo](0020-sizing.json.gz) · [0020 + regression fixes](recovered.json.gz)

The [original 0020 report](0020.json.gz) predates the sizing fix. It remains available for experiments based on the original Blitz tree `aa42d1beca64e9b9a5dd969a6324d50f1ae7b90f`.
