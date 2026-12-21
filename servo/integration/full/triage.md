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
