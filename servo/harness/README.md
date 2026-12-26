# Optional Servo runner cleanup

`servoprocess.patch` fixes process cleanup in WPT's Servo browser adapter. A failed HTTP liveness check does not prove that the browser process has exited. The adapter now honors forced shutdown, falls back to the existing process cleanup after connection errors, finalizes output after graceful exit, and refuses to replace a process handle while that process is still running. It retains the failed-spawn guard for a process with no child. The changes run only during browser startup and shutdown.

This is a harness patch, separate from the numbered engine series. It changes only `tools/wptrunner/wptrunner/browsers/servo.py` and adds Python lifecycle tests. WPT test pages, engine sources, default runner behavior and saved support scores are unchanged. WPT's [BSD license](LICENSE.wpt) and contributor credits apply.

The [manifest](pins.json) pins WPT to `c154e12b61df783fb65da501f1b414c4a35db3bb`, the same revision as the engine experiment. The unchanged patch has SHA-256 `3a533c6dfe720e624c0a0a418ce50f230ff8bbc2dd55477ea3c8494150f51ddc`. Its staged tree is `02d5da20af537f5be693951ca9a4c8221e6df407`. The replay checks both the digest and tree before accepting a checkout. It never resets an existing checkout.

## Paired lifecycle evidence

The same 11 mocked tests pass **3/11 before and 11/11 after**. The [named outcomes](evidence/outcomes.csv), [before log](evidence/before.log.gz), [after log](evidence/after.log.gz) and [provenance record](evidence/servoprocess.json) retain the original evidence. The record hashes the patch, source, tests, selection, original driver and uncompressed logs. The logs are stored as gzip without changing their contents. The original driver is preserved under `evidence/`; the portable driver below takes an explicit checkout path. Replaying the packaged commands reproduced all 11 outcomes on both sides.

The tests cover forced shutdown and kill escalation, inaccessible HTTP, shutdown connection errors, timeout fallback, graceful output finalization, final cleanup, restart ordering, retention of an unstoppable process handle, initial startup and failed spawning. All process, HTTP and sleep operations are mocked. There were no Servo builds, WPT URL runs or engine pass gains in this check. An optional existing socket-based control did not complete in the sandbox and is excluded from these counts.

Use the Python environment prepared by Servo's WPT tooling. The recorded run used Python 3.11.16 and WPT's vendored pytest 8.2.1. The driver selects only the browser tests and excludes unrelated global fixtures.

```sh
python=.runs/servo-pair/servo/.venv/bin/python
harness=.runs/servo-harness/wpt
"$python" scripts/replay_servo_harness.py --out "$harness" --through base --test
"$python" scripts/replay_servo_harness.py --out "$harness" --through servoprocess --test
```

The first command intentionally exits with eight failures. Its `base` stage adds only the new tests to the pinned source. The second applies the adapter fix, retaining identical test bytes. Use a new directory to repeat the earlier stage. Add `--source PATH` to fetch the exact pin from a local WPT clone instead of the upstream repository. Existing active runner clones need not be modified.

## Opt-in WPT use

The ordinary `servo_wpt.py` command still requires a pristine WPT checkout. To use the fixed adapter, prepare a separate full checkout as above and explicitly pass `--harness servoprocess`:

```sh
"$python" scripts/servo_wpt.py --out .runs/servo-pair --wpt "$harness" \
  --harness servoprocess --stage selectors --urls .runs/servo-pair/urls.txt \
  --report .runs/servo-pair/selectors-servoprocess.json
```

The opt-in path checks the WPT revision, exact staged tree, absence of other changes and full resource inventory. It rejects sparse checkouts. Keep the harness revision and configuration identical across an engine before/after pair, and record its manifest with new run evidence. This package does not rerun or revise any existing score.

## Incident and limits

In the interrupted 6,379-URL focused run, the original fifth browser process never completed the 300-second TCP readiness wait. This happened before it received a test. The runner requested forced cleanup, but the Servo adapter returned after an HTTP connection failure while the process still existed. The next startup replaced its handle and reused the occupied port. Five replacement processes then failed to bind. Those failures belong to one startup cascade; they are not five independent engine regressions.

The report retained 5,694 completed URLs and zero CRASH results, leaving 685 URLs to resume. The orphan's sample showed idle dispatcher and script threads; it did not establish why initial TCP readiness failed. This fix addresses process ownership and cleanup, not that unproven cause. When the pinned WPT adapter incorporates equivalent cleanup, drop the patch after replaying these same lifecycle tests.

## HTTP/2 uploads that stall

`h2flow.patch` fixes WPT's test server, not Servo. An HTTP/2 client may send 65,535 bytes on a stream, and on a whole connection, until the server sends a `WINDOW_UPDATE`. WPT's server never sends one. A page that uploads more than that times out, and so can a later page that shares its connection. The patch hands the space back, keeps request bodies in a temporary file and turns off the TCP delay that held the small window updates back.

It has its own [manifest](h2flow.json) at the same WPT pin. It changes `tools/wptserve/wptserve/server.py` and adds two tests to `tools/wptserve/tests/functional/test_server.py`. No test page changes. WPT's [BSD license](LICENSE.wpt) applies.

On 219 pages, mostly the `?wpt_flags=h2` ones, a Linux build of the series through stage 1031 with the pending WebSockets over HTTP/2 entries passed 150 on the unmodified server and 182 on the patched one. Timeouts fell from 31 to none, and no page or assertion was lost. Two runs on each server gave the same counts.

```sh
wpt=.runs/servo-wpt-tests
python3 scripts/replay_servo_harness.py --harness h2flow --out "$wpt"
"$python" scripts/servo_wpt.py --out .runs/servo-pair --wpt "$wpt" --harness h2flow \
  --stage selectors --urls .runs/servo-pair/urls.txt --report .runs/servo-pair/selectors.json
```

`--test` runs the two new tests, which need `httpx[http2]` and `hypothesis`. With `--through base`, which adds only the tests, both time out.

Use it for both sides of a comparison. Reports record the harness, and `servo_results.py` and `servo_full.py` refuse to mix them. Pages gained by changing the server aren't engine gains. Drop the patch when the WPT pin includes a fix.

## Input state left by crashtests

`releaseactions.patch` fixes WPT's runner, not Servo. WebDriver keeps a pressed key or button, and the type of each input source, until Release Actions. The runner releases them before each testharness test. Crashtests share a window and never get a release, so one test's input reaches the next. testdriver.js numbers its sources, and a pointer in one test can have the same ID as the keyboard in the next. Since [stage 890](../patches/actionsource.patch) Servo rejects that with `invalid argument`, as the specification requires. The second test then waits until it times out.

It has its own [manifest](releaseactions.json) at the same WPT pin. It changes `tools/wptrunner/wptrunner/executors/executorwebdriver.py` and adds a test to `tools/wptrunner/wptrunner/tests/test_executors.py`. No test page changes. WPT's [BSD license](LICENSE.wpt) applies.

```sh
wpt=.runs/servo-wpt-release
"$python" scripts/replay_servo_harness.py --harness releaseactions --out "$wpt" --test
"$python" scripts/servo_wpt.py --out .runs/servo-pair --wpt "$wpt" --harness releaseactions \
  --stage actionsource --urls .runs/servo-pair/urls.txt --report .runs/servo-pair/actionsource.json
```

With `--through base`, which adds only the test, it fails and the other 11 pass.

On Linux at stage 1504, `svgcsstransform`, all 2,236 crashtests ran twice on each runner with four processes. Passes rose from 2,188 to 2,190 both times and nothing was lost. Both runners recorded the same two crashes. The gains differ between rounds because the order decides which page inherits an ID:

| Page | Pinned runner, rounds 1 and 2 | `releaseactions`, both rounds |
|---|---|---|
| `moveBefore-range-iframe-crash.html` | `TIMEOUT`, `TIMEOUT` | `PASS` |
| `multiple-pickers-crash.html` | `TIMEOUT`, `PASS` | `PASS` |
| `scroll-marker-focus-scroll-crash.html` | `PASS`, `TIMEOUT` | `PASS` |

The 32 crashtests that use testdriver, run in one process, went from 23 passes to 25. `scroll-marker-in-display-none-column-crash.html` was the second gain there. `moveBefore-range-iframe-crash.html` sends only pointer input, so its ID doesn't conflict. It passes alone and times out straight after `moveBefore-legend-input-crash.html`, which leaves the mouse button pressed.

Two [page pairs](../notes/webdriver-input-sources.md#reused-ids-between-crashtests) show the effect with and without the Servo fix.

This patch also applies on top of `h2flow`, but `--harness` takes one patch at a time. Use it for both sides of a comparison. Pages gained by changing the runner aren't engine gains. Drop the patch when the WPT pin includes a fix.

## Input state between reftests

One page can hold a mouse button down for its screenshot. If the next document uses the same pointer ID, WebDriver can ignore its button press. [reftestactions.patch](reftestactions.patch) calls Release Actions before the Servo executor loads each test or reference for a screenshot. This costs a WebDriver command per uncached screenshot. A failed release stops that navigation.

The [manifest](reftestactions.json) keeps this separate from `releaseactions` and the default runner. [The saved cases and local controls](../notes/wpt-repeat-evidence.md) distinguish a lost click from a page that still paints the wrong pixels. Use the same harness on both builds of a comparison. Drop this patch once the pinned runner isolates reftest input.

Use a separate WPT checkout, an existing Servo binary and its WPT Python environment. The first two checks intentionally exit nonzero. Two of the 13 executor tests fail and the second document misses a click. With the patch all 13 pass and both clicks work. The red page must still fail against green.

```sh
python=.runs/servo-pair/servo/.venv/bin/python
binary=.runs/servo-pair/servo/target/release/base
wpt=.runs/reftest-actions
"$python" scripts/replay_servo_harness.py --harness reftestactions --out "$wpt" --through base --test
"$python" servo/harness/check_reftest_actions.py "$wpt" "$binary"
"$python" scripts/replay_servo_harness.py --harness reftestactions --out "$wpt" --test
"$python" servo/harness/check_reftest_actions.py "$wpt" "$binary"
```

Pass `--source PATH` on the first command to use a local WPT clone. For a focused run, use the patched checkout with `servo_wpt.py --harness reftestactions`. The local check serves only its fixtures on loopback and writes no WPT report.

## Unhandled rejections in test262

`unhandledrejections.patch` fixes WPT's wrapper for test262, not Servo. The wrapper fails a page on `unhandledrejection`, unless the page's `load` event has already ended the test. test262's [rules for hosts](https://github.com/tc39/test262/blob/main/INTERPRETING.md) only make an uncaught exception a failure, and some tests leave a rejected promise unhandled on purpose. HTML queues the rejection before the end of parsing, on the same task source, so a browser that follows it fails those tests. The patch removes the listener.

It has its own [manifest](unhandledrejections.json) at the same WPT pin. It changes `resources/test262/test262-reporter.js` and the README beside it, and adds `infrastructure/test262/unhandled-rejection.js`. WPT's [BSD license](LICENSE.wpt) applies.

```sh
wpt=.runs/servo-wpt-test262
python3 scripts/replay_servo_harness.py --harness unhandledrejections --out "$wpt"
"$python" scripts/servo_wpt.py --out .runs/servo-pair --wpt "$wpt" --harness unhandledrejections \
  --stage selectors --urls .runs/servo-pair/urls.txt --report .runs/servo-pair/selectors.json
```

The test is a page, so there is no `--test`. It passes with the patch. With only the test added, it fails with "This rejection is unhandled on purpose". WPT's 20 other pages about its wrapper, in `infrastructure/test262`, give the results that WPT expects.

On Linux with the pending batch `bitmapcolorconversion`, 5,378 test262 pages went from 5,053 passes to 5,105. Nothing was lost. The recorded runs, on the unmodified wrapper, show how uneven those 52 pages are: Safari passes 37, Chrome 9, and Firefox and Ladybird none. A test with the `async` flag that never finishes, because of an unhandled rejection, now times out instead of failing.

The full score and the recorded runs of the other browsers use the unmodified wrapper, so this doesn't change them. Pages gained by changing the wrapper aren't engine gains. Drop the patch when the WPT pin includes a fix.
