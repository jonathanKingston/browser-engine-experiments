# Linux crash investigations

The [16 exact URLs](crashes.tsv) retain their original CRASH classification.
All had a null message and zero subtests. Thirteen ran for 22.009–22.115 s.
The three long tests ran for 72.030–72.036 s. This uniform pattern makes the
runner's responsiveness check the first place to investigate. The original
cause of each stall remains open.

## WebDriver and teardown

The [timed executor](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/tools/wptrunner/wptrunner/executors/base.py#L217-L237)
waits for 10 or 60 seconds plus two five-second allowances.
[WebDriver then requests window handles](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/tools/wptrunner/wptrunner/executors/executorwebdriver.py#L1200-L1214)
with a two-second timeout. Failed liveness produces CRASH with no message.
A socket exception [can also produce CRASH](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/tools/wptrunner/wptrunner/executors/executorwebdriver.py#L1266-L1294)
but normally includes a traceback. The original stage 564 history panic
produced a different signature, with a traceback in under a second.

All 16 outcomes had forced runner termination warnings 10.01–10.11 s later.
Fifteen had hung-server warnings 16.03–16.45 s later. Six additional forced
terminations and one additional hung-server warning appeared outside those
windows. Timing in an interleaved log cannot establish worker identity.

The WebDriver source tree is identical on the two builds
(`dbd7d22a140c6fa84776c723cd7506f6be526fea`). In Servo's
`components/webdriver_server/lib.rs` lines 833–877 and 2755–2767, the
window-handles command can itself wait for navigation. Commands share a
serial dispatcher. The test runner adjusts the script timeout while the
default page load timeout is 300 s. The [Servo executor](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/tools/wptrunner/wptrunner/executors/executorservo.py#L101-L111)
defers cleanup. A timed testharness invocation can spend its deadline
[closing the previous windows](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/tools/wptrunner/wptrunner/executors/executorwebdriver.py#L1351-L1376)
before the named page starts. The crashtest path runs separately.

**Panic.** On shard 3 the WebGL CRASH at 24:35.57 preceded forced
termination at 24:45.58 and the hung-server warning at 24:51.64.
At 24:51.87 process 722694 reported `RecvError` in
`webdriver-0.54.0/src/server.rs:636`. The dispatcher was waiting for a
response when the sender disconnected. The stack includes the panic hook.
This is strong evidence of a teardown failure, 16.30 s after the result.
It cannot establish what stalled or whether WebGL owned that process.
See LF lines 366709–366713, 367901, 368243, 368380 and 368390–368400.

For isolated follow-up, record the worker PID, last command and response,
whether the named URL began navigation, and the preceding test on that same
worker. Preserve the default timeout, normal window cleanup and unmodified
WPT expectations on the comparison runs.

## Navigation, windows and embedded documents

The lines below use LF numbering in `zerometrics/shard-N.log`. Test labels
map to the complete query strings in [the crash table](crashes.tsv).
No case directly uses the #84 object getter. The iframe getter and removal
paths in [#83's loader](../patches/14-objectchild.patch#L1126-L1166)
overlap window properties and mutation during unload. Check those against
the baseline before attributing a regression.

| Test | Shard and lines | Nearby evidence |
|---|---|---|
| addFrame | 1 · 265035–265803 | Legacy frame source and window access are incomplete on both builds. addIframe and addObject passed. |
| Window properties | 1 · 269495–272545 | Exercises detached iframe access. Indexed versus named access passed 10/10 assertions. |
| Credentialless shared worker | 1 · 266205–272637 | All seven other variants passed. Compare the variant changing only window_dip to none. |
| Anonymous iframe service worker | 3 · 265233–269619 | Waits for a reply after registration. Service workers default off. Shared and dedicated variants each finished 2/3. |
| DOM mutation during unload | 4 · 398817–398864 | Includes iframe removal. The document variant passed. |
| Remote same-document navigation | 4 · 322964–323983 | Waits on fragment traversal and the remote executor. Navigation helpers and bfcache controls passed. |
| Location reporting | 5 · 387117–388500 | In this group 14/17 timed out, two finished and one crashed. Location get timed out. |
| Redirect reporting | 6 · 177936–181287 | The same-origin-allow-popups report-to sibling returned 1/4 passing assertions. |
| Scripted anchor download | 6 · 227141–232421 | CRASH on all 12 earlier attempts. The [download probe](../investigations/README.md#download-activation) isolates the failure to cancel, leaving the stall open. |

## Other cases

| Test | Shard and lines | Nearby evidence |
|---|---|---|
| Large Blob part | 3 · 164156–164800 | Eight other Blob constructor URLs passed. |
| Canvas globalAlpha | 3 · 267576–268550 | All 26 related element and offscreen controls passed. A long navigation timeout ended 10 ms before this start. |
| WebGL resize | 3 · 366713–367901 | The only later WebDriver panic is discussed above. |
| Editing insertAdjacentElement | 3 · 370475–370797 | The beforeBegin sibling passed in 109 ms. |
| Detached XPath | 5 · 365559–367079 | All 12 earlier attempts crashed in about 22 seconds. |
| Local storage quota | 5 · 515114–518253 | Session quota and both quota-independence pages passed. Forced termination without the hung-server warning. |
| Scoped view transition | 6 · 143986–150978 | A navigation timeout ended within 10 ms. Other element tests failed normally on missing startViewTransition. |

The preceding navigation errors justify a worker-reuse check. They do not
identify the previous test on a given worker. Integration owns all 16 cases
and has queued three paired attempts per URL after the matched full runs.
