# Linux full-run triage

## Integrated shard 1

All three [crash URLs](priority.tsv) had no result message, zero returned
assertions and no Servo panic trace. Each was followed by a forced runner
shutdown and a hung-server warning. The table references the preserved
`zerometrics/shard-1.log` and `zerometrics/shard-1.json`.

| Test | Duration | Start and end lines | Termination and hung-server lines |
|---|---:|---|---|
| Remote context addFrame | 22,030 ms | 265035, 265803 | 266525, 266989 |
| Window properties | 22,115 ms | 269495, 272545 | 272895, 273221 |
| Credentialless shared worker, cross-origin variant | 72,030 ms | 266205, 272637 | 273149, 273410 |

The first two durations cluster just over 22 seconds. The third test
declares a long timeout and ran 50 seconds longer. The [timed runner](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/tools/wptrunner/wptrunner/executors/base.py#L215-L242)
can emit CRASH with no message if the browser stops responding. This is
consistent with a hang. A process exit is also possible. Keep the original
CRASH status for all three until paired repeats establish the failure mode.
The interleaved log establishes timing, not worker identity.

The priority queue retains the exact URL variants and the two stage hashes
from the [build manifest](../linux/builds.json). It waits on the WPT lock.
Each round runs the same selection in new runner sessions on stage 564 and
the integrated binary. Additional matched losses are deduplicated before
batching. Raw JSON, logs and per-round ledgers stay in the run directory.

## Integrated shard 2

All 21,334 URLs completed with no panic or crash. Two earlier controls
need matched repeats. Both are in the priority queue.

* History 002 timed out after 28/29 assertions passed. Lines 244336–244342
  of `zerometrics/shard-2.log` show the known traversal failure. The fragment
  was empty where the test expected `test5`. The four-worker stage 564 result
  was CRASH. The [prior investigation](../linux/README.md#history-and-popups)
  records the same timeout on both later builds.
* The touch variant of pointer capture in a same-origin frame returned
  0/6 passing assertions in 10,164 ms. Lines 267705–267711 show a wait for
  `lostpointercapture` timing out, then an extra event of that type in the
  next test. The inner release case timed out and the outer release case
  never ran. Three earlier passes became two failures and one NOTRUN.
  All three four-worker builds previously passed 3/6. Check event ordering
  in the matched repeats before attributing these changes. The pen variant
  has its own [earlier results](../linux/regressions.tsv).

## Integrated shard 3

Five CRASH outcomes have runner termination and hung-server warnings.
The [priority ledger](priority.tsv) preserves the query variant. The Blob,
canvas, worker, WebGL and editing test endings are at lines 164800,
268550, 269619, 367901 and 370797 of `zerometrics/shard-3.log` using LF
line numbering. The anonymous iframe worker is the long-timeout variant.

The WebDriver server for process 722694 logged `RecvError` in
`webdriver-0.54.0/src/server.rs:636` at 24:51.87, after a hung-server
warning at 24:51.64. The backtrace includes Servo's panic hook. The nearest
preceding crash was WebGL resize at 24:35.57. The shutdown panic alone
cannot establish its cause. Keep both signals open. The raw log uses
mixed line endings. The inspector counts universal newlines.

Four variable font assertions lost passes against the earlier selection.
These exact descriptors had passed nine focused attempts per binary.
Failures include a measured width of 532 where 487 was expected. The
prior variability on other descriptors does not resolve these four.
The 12 missing media-query assertions include six passes. They match
the [earlier #73 color-branch investigation](../linux/README.md#subtests-and-rendering).
All losses remain listed individually. No full comparison is available yet.

## Integrated shard 4

The download referrer-policy page timed out again without returning an
assertion. See `zerometrics/shard-4.log` lines 718539–718540 and the
[resume reproduction](../investigations/README.md#download-activation).

The one provisional URL loss was the popup replacement test. Its assertion
failed with a Location SecurityError at line 715329. In the earlier focused
runs the URL failed on 3/9 baseline, 3/9 intermediate and 1/9 integrated
attempts. Retain both the URL and assertion records and repeat them under
the matched configuration.

Remote same-document navigation and DOM mutation in unload ended in CRASH
after approximately 22 seconds each. Both had subsequent hung-server
warnings, with no panic trace. The HLS precondition failure in the
observations ledger reports that playback support is required. These builds
use the dummy media stack.

## Integrated shard 5

The outer SVG test again measured 100 instead of 200 pixels initially
(`zerometrics/shard-5.log` lines 1042944–1042946). The embedded SVG draft
is separate from this full run.

The input picker test returned ERROR with an unexpected alert at line
941724. No assertion results were returned. The [priority ledger](priority.tsv)
records the provisional URL loss and all 22 missing passes. Earlier focused
attempts hit this error on 3/4 baseline, 3/4 intermediate and 1/4 final
runs. Retain it as a variable WebDriver failure until the matched comparison.

Three tests reported CRASH after approximately 22 seconds. Detached XPath
nodes previously crashed on all three builds in every focused attempt.
Location reporting and local storage quota have no such paired evidence
in this selection. Each crash was followed by forced runner termination.
There was no panic trace.

## Integrated shard 6

The invalid PNG case fired the error handler and failed the expected
`pagehide` check at line 468953. The redirect timing test failed
`fetchStart >= redirectEnd` at line 512760. Both are consistent with the
[isolated object controls](../investigations/README.md#83-document-loader).

The scripted anchor download again returned CRASH (line 499699), following
a 22-second wait and subsequent runner shutdown warnings. The earlier
focused series recorded the same outcome in 4/4 trials on each binary.
The scoped view-transition and redirect-reporting cases also ended in
CRASH. These three URLs remain in the repeat queue. No new panic was logged.

## Integrated run complete

All 128,648 URLs were distinct and matched the pinned inventory, including
query strings. The original binary passed 99,673 URLs, including 16,353
on this last shard. The six reports contained 16 crash outcomes and one
WebDriver panic line. The 3,167-URL screen against the earlier four-process
baseline had 83 gains, two losses, 260 assertion gains, 36 assertion losses
and 34 missing assertions. These are provisional. They are independent of
both the original focused comparison and the paired full-run totals.

## Matched shard 1

This 12-worker pair has 21 gains and four lost URLs. All 423 flags on
13 URLs are in [the matched ledger](regressions.tsv). Keep each failure
open for the three paired repeats.

| Lost URL | Evidence |
|---|---|
| CSS2 replaced-intrinsic-002 | Reftest mismatch at integrated log lines 672251–672253. The unsized SVG object follows #83's shared iframe path. See the [separate reduction](../investigations/intrinsic.html). |
| Subgrid baseline 011 | The first item is one pixel too low, 13 instead of 12. See lines 542695–542698. Repeat with Ahem and the same font setup. |
| Credentialless shared worker | The exact cross-origin variant passed on stage 564 and returned CRASH on the integrated build. Seven neighboring variants passed. |
| Test262 regress-610026 | The single assertion became NOTRUN at timeout. The source builds a very large script. Check resource sensitivity on both binaries. |

The window properties test changed from OK with failed subtests to CRASH,
losing 173 passing assertions. The remote legacy frame control changed
from TIMEOUT to CRASH. The three stage 564 crashes occurred on different
URLs. Four additional lost assertions involved resource popups. The
remainder includes missing and newly skipped assertions on already failing
pages. No change is dismissed based on the net gain.

## Matched shard 2

32 URL gains and three losses. There were six lost passing assertions.

* The sandboxed window-open download test lost all three passing checks
  (integrated log line 597141 onward). Hold for matched repeats. This test
  uses the server's request record. It is distinct from the referrer-policy
  callback error and the scripted anchor hang.
* The SVG object-view-box cover reftest failed at lines 617113–617115.
  Both pages instantiate the same three SVG objects but use different
  clipping and scaling. The earlier builds can render fallback on both
  sides. Review object fitting independently of the fixed-root sizing draft.
* The document-write iframe test timed out at lines 532084–532086.
  The image bitmap test also lost two passes among three missing assertions.

Stage 564 reproduced the history 002 structured-clone panic at
`clampbutton/shard-2.log` line 225012, 810 ms after test start. The
integrated build returned 28 passes then timed out. Touch pointer capture
timed out on both builds. The earlier three provisional touch assertion
losses are absent from this matching pair and remain in the repeat queue.

## Matched shard 3

Stage 564 also returned CRASH for the large Blob and WebGL resize cases,
without a WebDriver panic. Canvas globalAlpha and editing insertAdjacentElement
went from PASS to CRASH. The anonymous iframe service-worker variant went
from TIMEOUT to CRASH. Preserve the shutdown panic in the evidence even
though the corresponding WebGL URL crashed on both binaries.

The two other URL losses were an abort test timeout and a WebSocket
pagehide assertion. The latter concerns back-forward cache traversal,
a different path from the PNG replacement. See integrated lines
689868–689869 and 684665–684666 respectively.

Of the 14 lost passing assertions, four were the font descriptors above
and six were the #73 media-query names. The remaining four involved
the service worker, canvas, WebSocket closure and a WebDriver fractional
touch movement. Repeat all 12 flagged URLs. The panic is separately
recorded at its exact log location.
