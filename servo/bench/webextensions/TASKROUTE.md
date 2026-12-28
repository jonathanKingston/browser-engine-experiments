# Service worker task routing

Apply taskroute.patch with git apply --index --whitespace=error-all after
MANAGER.md. Servo index `25a9d30adcdc2c2fa8546c21113c1f6c1a8334ed`
becomes `ea29a8d65a26896d906e3286512b47995858c411`.
Patch SHA-256 `d845cfaa049209359c35d5fb220fb70ccca1424d596cd821f3cfeb6bafe46d82`.

## Why this is local to scheduling

ServiceWorkerScriptMsg::pipeline_id already returns None. TaskQueue uses
that value to decide whether a document is active. WorkerGlobalScope
executes a common task in the worker realm and ignores the optional
pipeline field. The execution's sender selects the queue and its shared
canceller uses the closing flag.

TaskManager::for_service_worker takes the concrete service worker sender
and canceller without a pipeline argument. Both borrowed and sendable task
sources propagate the optional route to the existing CommonScriptMsg::Task
field. Document, worklet, shared and dedicated worker managers keep Some.
Synchronous XHR constructs a separate sendable source and keeps its ID.
No queue message format, global identity, worker initialization inputs,
client registration or web permissions change. This does not eliminate
the global's separate pipeline or WebView dependencies.

## Ordinary web control

Run from this directory with the Python harness dependencies in place.
The baseline option checks behavior only. Build the candidate with SERVO_TEST_TASK_ROUTES=1 in the build environment.
This compiles in an observation at service-worker dispatch. It only records
the task source and whether a pipeline is present. Runtime environment
variables cannot enable it on a normal build. The release profile filters
out debug logs, and the worker process does not install the page logger.

```sh
set -e
for mode in single multi; do
  python3 check_task_route.py "$BASELINE" --baseline --mode "$mode"
  python3 check_task_route.py "$BINARY" --mode "$mode"
done
```

The loopback script runs without fixture routes. Another tab sends one
message before closing the registering tab and two afterward. Each reply
depends on a same-origin fetch, timer, microtask and transferred message
port. The test checks continuity of the JS counter, one script fetch,
absence of a pipeline in observed tasks after tab closure,
unregister reaching redundant, removal of the registration and shutdown.

## Recorded checks

macOS arm64 headless WebDriver with fresh temporary profiles. Both builds
used the locked functional configuration in MANAGER.md, dummy media,
libwebrtc, one job and opt-level 0 with 64 codegen units for servo-script,
servo-layout, servo and servoshell. The candidate also had the build-time
task trace enabled. Strict replay, formatting of five Rust files and all
28 source trees before and after the build passed.

- Baseline SHA-256 `6bd3894f7a5e07daca04678bb77e9f29f25916401b9a1068b84d5f193c116ce8`
- Candidate SHA-256 `2f741a7dc6cf4a1308c0900caec669aa21f5c5d14644f31f65e0af9ecce95f4b`

Both builds delivered three ordered replies from one script request and
reached redundant after unregister in both modes. No browser panic was
observed. The baseline has no routing trace. This is a structural change,
with no claim of a prior functional failure or performance gain.

| Candidate mode | PortMessage | Networking | PerformanceTimeline | Timer | With pipeline |
| --- | ---: | ---: | ---: | ---: | ---: |
| Single | 10 | 10 | 2 | 2 | 0 |
| Multi | 10 | 10 | 2 | 2 | 0 |

Counts describe the observation interval, not required totals. All seven
multiprocess controls from RETAINED.md also passed on the candidate.
Allowed restarts each delivered one reply, stale and revoked cases delivered
none, and the ordinary control scheduled no fixture task. No Crown or full
WPT run. The build without the observation flag was not separately tested
on this final tree.
