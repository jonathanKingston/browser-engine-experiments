# Finite offline audio rendering

`offlinechunks` follows [`areafocus`](areafocus.md). The original nine-stage comparison remains unchanged.

## Why a buffer never arrived

The incremental rendering test asks for 256 of 512 frames and schedules a suspension at frame 256. The original renderer ignored the argument to `startRendering()`. It stopped at the requested boundary with half the buffer still missing. Script was waiting for that buffer before it could resume the renderer.

Queue finite requests on the same audio graph. At a chunk boundary, finish the buffer and wait for demand before processing the next block. A pending suspension at that boundary takes effect when the next request arrives. Commit frame counts when queuing requests, preserve channel order, trim the last buffer and close only after resolving it. Deliver the first running-state event before the final buffer can overtake it.

## Matched results

These macOS arm64 builds used the dummy media backend and the same pinned WPT checkout. The table counts passing pages across selections that cover 213 distinct URLs. The selections overlap.

| Selection | `webcodecsaudiodecoder` | `areafocus` | `offlinechunks` |
| --- | ---: | ---: | ---: |
| 77 controls, including all 23 Web Audio rows changed in the Linux report | 41 | [60](../results/batches/webcodecsaudiodecoder-areafocus-controls.json.gz) | 61 |
| 130 additional offline rendering controls | 79 | [79](../results/batches/webcodecsaudiodecoder-areafocus-rendering.json.gz) | [79](../results/batches/areafocus-offlinechunks-rendering.json.gz) |
| 22 suspension and lifecycle controls | 4 | [9](../results/batches/webcodecsaudiodecoder-areafocus-focus.json.gz) | [10](../results/batches/areafocus-offlinechunks-focus.json.gz) |

The [direct baseline comparison](../results/batches/webcodecsaudiodecoder-offlinechunks-controls.json.gz) gains 20 pages and loses none. The 77-URL comparison saved with `offlinechunks` adds four assertion passes and one page pass, `startrendering-after-discard.html`, with no lost passes. The incremental page completes with four of eight assertions passing. The test now verifies a scheduled suspension at the boundary, rejection once all frames are committed and synchronous reentry from a promise getter. Three cases still require a null length and one requires a custom render quantum. Servo uses 128 frames. With the requested 256-frame hint, the test expects a 300-frame request to round to 512 frames. Servo returns 384.

In three repeats on the same three pages, the incremental page finished with eight failed assertions on the [baseline](../results/batches/webcodecsaudiodecoder-areafocus-smoke.json.gz), timed out on `areafocus` and completed on the [correction](../results/batches/areafocus-offlinechunks-smoke.json.gz). All three repeats produced identical status records per build, so each link stores one copy. The separate two-channel sample-integrity page still passes. The baseline also produced one unhandled rejection on the incremental page in the 22-URL run.

## Other diagnostics

* `the-delaynode-interface/no-dezippering.html` retains the original loss of a named success summary. All three tasks previously threw because `suspend()` was missing. Two now pass. The first builds its expected arrays from a detached channel view after `start()` has acquired the buffer. Those expected samples are NaNs, and the runner emits a new failure summary. This patch leaves acquisition and the pinned test unchanged.
* `audiocontext-suspend-resume-close.html` times out on all three builds. The baseline stalls in the first subtest. Both later builds deliver the running and closed events, fail on the unavailable `createScriptProcessor` operation and then time out in the real-time resume test.
* The Rust test `offline_chunks_wait_for_demand_and_keep_channel_order` checks the idle boundary, queued requests, two-channel sample order and a short final buffer.

These are focused measurements. No full run includes this change.
