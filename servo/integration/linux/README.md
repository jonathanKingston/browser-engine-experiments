# Linux integration results

Across **3,167 Linux URLs**, the final build gained **82 passes** and lost **2**, moving from **1,617 to 1,697**. Both URL losses also occurred on the baseline during repeats. The 3,079 original controls accounted for 81 gains and both losses. The 88 later controls contributed one additional gain.

The [numbered Acid3 check](acid3/summary.json) passed 100/100 twice. Both visual runs failed with identical image hashes. The main DOM batch had 92, 95 and 100 numbered passes in build order and a visual failure on every build.

The [79-row ledger](regressions.tsv) covers the main comparison, intermediate-only losses, the earlier source reports, repeat-only failures and shared crashes. The run directory contains 104 verified WPT reports plus the two independent Acid3 reports. The 104 comprise 27 selection runs, 75 repeat runs and two initial probes.

## What ran

| Build | Input commit | Role |
|---|---|---|
| clampbutton | [`bba90744e38a`](https://github.com/jonathanKingston/browser-engine-experiments/commit/bba90744e38a870e90d584217381d63a2ef18bdb) | Stage 564 baseline |
| iframesvg | [`66798e731875`](https://github.com/jonathanKingston/browser-engine-experiments/commit/66798e7318759e3b91185c198592756d8a595859) | History fixes and ten Linux changes |
| zerometrics | [`11b76409a7b6`](https://github.com/jonathanKingston/browser-engine-experiments/commit/11b76409a7b684064456a94c22ce340c6057dc02) | All 18 patches including the loader and SVG text fix |

See the [ordered inputs](../series.json), [source trees and binary hashes](builds.json) and [replay instructions](../README.md). The original branch tips and saved full scores were left alone. This is a focused Linux comparison and gives no cross-platform clearance.

## Matched results

| Selection | URLs | Passes before | Passes after | URL gains | URL losses | Net | Assertion gains | Assertion losses | Missing assertions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| objects | 160 | 120 | 127 | 7 | 0 | +7 | 20 | 0 | 0 |
| dom | 243 | 162 | 175 | 15 | 2 | +13 | 111 | 13 | 16 |
| fontxml | 70 | 59 | 59 | 0 | 0 | +0 | 7 | 0 | 0 |
| parsing | 214 | 118 | 119 | 1 | 0 | +1 | 8 | 0 | 0 |
| raster | 394 | 209 | 226 | 17 | 0 | +17 | 71 | 0 | 0 |
| paint | 663 | 417 | 434 | 17 | 0 | +17 | 0 | 0 | 0 |
| columns1 | 445 | 168 | 177 | 9 | 0 | +9 | 0 | 0 | 0 |
| columns2 | 445 | 163 | 170 | 7 | 0 | +7 | 0 | 0 | 0 |
| columns3 | 445 | 175 | 183 | 8 | 0 | +8 | 6 | 0 | 0 |
| **Original total** | 3,079 | 1,591 | 1,670 | 81 | 2 | +79 | 223 | 13 | 16 |
| Follow-up | 88 | 26 | 27 | 1 | 0 | +1 | 40 | 2 | 0 |
| **All controls** | 3,167 | 1,617 | 1,697 | 82 | 2 | +80 | 263 | 15 | 16 |
| Baseline to intermediate | 2,489 | 1,231 | 1,282 | 53 | 2 | +51 | 103 | 31 | 34 |
| Intermediate to final | 2,489 | 1,282 | 1,293 | 14 | 3 | +11 | 99 | 9 | 4 |

The last two rows use the subset run on all three builds. Missing assertions overlap with assertion losses. In the original run six passing media-query names disappeared, history 009 lost four passing assertions when it crashed, the popup lost one and two font-matching assertions failed. The other six missing names had previously failed. The additional controls lost two passing pen assertions.

## Review and holds

No repeatable candidate-only loss was established in this comparison. Keep #83 and #84 on hold for the unresolved event and SVG sizing questions. Review the elevated download harness error rate before accepting the combined stack. The pen deadline also occurred on stage 564. Its shared capture failure remains open. These findings do not clear other platform gates.

### Repeat rates

Each entry includes the first observation. The exact URL and assertion outcomes are in the ledger. `OK` is a completed harness with one or more non-passing assertions.

| Case | Stage 564 | Intermediate | Final |
|---|---|---|
| History 009 with other tests | 1 CRASH, 8 PASS | 1 CRASH, 8 PASS | 1 CRASH, 8 PASS |
| Popup navigation | 3 OK, 6 PASS | 3 OK, 6 PASS | 1 OK, 8 PASS |
| History 002 | 4 CRASH | 4 TIMEOUT | 4 TIMEOUT |
| Invalid PNG | 4 TIMEOUT | 4 TIMEOUT | 4 OK |
| Outer SVG | 4 TIMEOUT | 4 TIMEOUT | 4 OK |
| Flex 001a | 1 FAIL, 8 PASS | 9 PASS | 1 FAIL, 8 PASS |
| Flex 001b | 9 PASS | 1 FAIL, 8 PASS | 9 PASS |
| Digital credentials | 2 OK, 2 TIMEOUT | 3 OK, 1 TIMEOUT | 2 OK, 2 TIMEOUT |
| Input picker | 3 ERROR, 1 PASS | 3 ERROR, 1 PASS | 1 ERROR, 3 PASS |
| Download navigation | 4 CRASH | 4 CRASH | 4 CRASH |
| Download referrer | 1 ERROR, 6 TIMEOUT | 1 ERROR, 6 TIMEOUT | 5 ERROR, 2 TIMEOUT |
| Pen capture | 11 OK, 1 TIMEOUT | 10 OK, 2 TIMEOUT | 10 OK, 2 TIMEOUT |

All nine additional isolated history 009 checks passed, three per executable. The four mixed runs of the follow-up cases include the first attempt and three repeats. Download referrer received three additional single-URL checks per executable and pen capture received eight. Only the repeat table and ledger include reruns. The headline counts use each URL once.

### Follow-up checks

The intermediate picker test ended before all 22 assertions could be returned. The driver reported an unexpected prompt. That same harness error appeared in repeats on every build, and the final build completed all 22 assertions in the original follow-up. The navigation anchor download test recorded CRASH on every build without a panic trace.

The download referrer check changed from TIMEOUT to ERROR. The pinned [WebDriver resume script](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/tools/wptrunner/wptrunner/executors/testharness_webdriver_resume.js#L5) attempted to call a missing `window.__wptrunner_process_next_event`. No assertion was returned in either state. The same error occurred in one of seven baseline runs, one of seven intermediate runs and five of seven final runs. The higher rate remains open. No test was discarded or recast as a pass.

The pen variant lost two passing subtests on the original follow-up, including a wait for `lostpointercapture`. Preserve the query string when repeating the [frame test](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/pointerevents/pointerevent_pointercapture_in_frame.html). The last mixed rerun timed out on the final binary and left one assertion NOTRUN. Three isolated checks per binary were followed by a fixed block of five more after the candidate timeouts recurred. The baseline showed the same timeout at the fifth assertion in `clampbutton/pen7.log`.

[The ledger](regressions.tsv) keeps one row per URL and assertion occurrence or harness issue. It includes intermediate-only flags, earlier [source cases](../input-regressions.tsv) and repeat-only losses. Counts include the first run plus the listed matched repeats. The four-URL `initial` probe is separate from measured rates. A dash means that stage was outside the original comparison.

[Normalized reports](reports.json.gz) retain every status and ordered assertion in each matched batch. [Raw file hashes](evidence.json), [all pairwise comparisons](batches.json), [aggregate counts](summaries.json) and [reduction results](probes.json) accompany the ledger. The same-named JSON and log paths are relative to the run’s evidence directory. Run `python3 -m unittest discover -s tests -p test_servo_integration.py` to check the data.

## Investigations

### History and popups

The baseline panicked at `components/script/dom/bindings/structuredclone.rs:191`
when history 002 restored an `ImageData`. The stack includes
`structuredclone::read_object<ImageData>` in `clampbutton/initial.log` lines
8 and 18 and the panic recurs in `clampbutton/dom.log` line 5064. The history
patches from #54 removed this panic on both candidates. All four measured runs
on each candidate still timed out with 28 of 29 assertions passing. The
remaining assertion expected the replaced URL fragment after going forward.

In the independent [history probe](../reductions/history.html), all three builds
returned the replacement state with the stale `#second` fragment three times
each. The HTML [traversal steps](https://html.spec.whatwg.org/multipage/#traverse-the-history-by-a-delta)
are queued. Servo sends a traversal message immediately in
`components/script/dom/window/history.rs` before a synchronous replacement
can update the entry. Review the ordering against
`SessionHistory::replace_history_state` independently of the clone fix.

For history 009, [the run order](history-order.tsv) links each occurrence to
the corresponding log lines. A popup failure raised a `SecurityError` on
reading the location after traversing back. On all three binaries we saw
that failure immediately followed by history 009 reporting CRASH after
about 22 seconds with all four assertions missing. The reports contain no
panic for this case. [The pinned WebDriver executor](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/tools/wptrunner/wptrunner/executors/executorwebdriver.py#L1266-L1288)
also reports socket timeouts as CRASH. The order suggests a runner or browser
state issue. Preserve the crash classification pending a causal diagnosis.

The detached-node XPath test recorded CRASH on the baseline and both candidates
in the DOM batch and all three urgent repeats. This remains a shared failure.

### Embedded content

The #84 source comparison lost harness completion on the invalid PNG.
On both earlier builds here the test timed out. On the combined build it
completed in the main run and all three repeats, with the same failed
`pagehide` assertion. Three independent [replacement probes](../reductions/objects.html)
showed a live child through synchronous replacement, then a null child and
visible fallback at the image error. No child `pagehide` was observed.

Servo takes the raster path from stages 502 and 530 and destroys the old
child before the image error. HTML's [object algorithm](https://html.spec.whatwg.org/multipage/iframe-embed-object.html#the-object-element)
calls [child destruction](https://html.spec.whatwg.org/multipage/#destroy-a-child-navigable).
The [destruction steps](https://html.spec.whatwg.org/multipage/#destroy-a-document)
and [unload steps](https://html.spec.whatwg.org/multipage/#unload-a-document)
are distinct. The latter dispatches `pagehide`. Keep the expectation conflict
open. A synthetic event would need separate standards justification.

SVG resize now completes with two of three assertions passing. The getter
works. The [test](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/svg/coordinate-systems/outer-svg-resize-001o.html)
expects an initial width of 200. The [resource](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/images/green.svg)
specifies 100 by 50. In each probe the viewport followed the parent from
200 by 100 to 160 by 80. A viewBox-only SVG tracked that change, while the
fixed root stayed at 100 by 50. Review [SVG sizing](https://svgwg.org/svg2-draft/coords.html#SizingSVGInCSS)
before treating the fixed-size case as solved.

### Subtests and rendering

* #73 changes the color depth used to construct [media-query assertion names](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/css/mediaqueries/test_media_queries.html#L391-L429).
  Twelve old names disappear, including six passes. Twelve replacements pass
  and eighteen retained names improve. The ledger preserves the exact six
  assertion losses even though the color branch is expected.
* The [flex probe](../reductions/flex.html) checked normal and reversed wrapping
  with first and last baseline alignment. All 27 measurements across initial
  layout, font readiness and settled layout matched on the three builds.
  The original intermediate reftest mismatch remains recorded.
* The variable font selection test builds two font faces per case and measures
  the chosen face after loading. The failing descriptors change across runs.
  Preserve each distinct assertion in the ledger. Variability at page level
  does not establish that every one-off assertion failure is a flake.
* The digital-credentials cases await iframe replies in sequence. A timeout
  at different positions left later assertions NOTRUN. The baseline and
  final build each timed out twice in four attempts. The intermediate build
  timed out once. Preserve the missing passes at each position.

### Pen capture across a frame

The [independent pen probe](../reductions/pen.html) used fresh WebDriver
sessions, three per binary. Each held-capture run pressed inside the frame,
moved within it, crossed into the parent, then released the pen. We used
both consecutive actions and 150 ms pauses between actions. In all 18
held-capture cases the child reported capture, the parent received
`pointerup` and the child missed `lostpointercapture`. Explicit release
on the first move produced `lostpointercapture` in all 18 controls.

The [Pointer Events targeting rule](https://w3c.github.io/pointerevents/#dfn-fire-a-pointer-event)
directs events to the capture target. [Implicit release](https://w3c.github.io/pointerevents/#implicit-release-of-pointer-capture)
follows pointerup. The handler stores capture targets per document at
`components/script/dom/document/document_event_handler.rs:294`. That
file is unchanged between the baseline and final trees. Investigate routing
across document boundaries before changing the getter or layout patches.

The pinned frame test waits up to four seconds at several points. The first
and third subtests sometimes exhausted their event waits. The fifth could
then reach the harness deadline, leaving the sixth NOTRUN. The reduced
event-routing failure is shared across the three builds. The whole-page
deadline is tracked separately. Neither the timeout nor the test was changed.
