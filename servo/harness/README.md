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
