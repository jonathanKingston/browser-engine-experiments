# Cold startup on the service worker task queue

This opt-in experiment isolates a scheduling dependency for an eventual
browser-owned worker. It still uses the ordinary web registration in the
async fixture. It never calls the standalone JS harness from #914.

## Boundaries

- The existing service worker thread creates the runtime, sends its interrupt
  context to the manager and constructs the DOM global. An interrupt handle
  says nothing about listener readiness.
- For a retained pinned classic response, the existing response policy check
  still runs first. The queued task takes only a Trusted handle to that actual
  ServiceWorkerGlobalScope. It does not accept a script argument or capture
  a RequestClient. The scope itself still has web resources.
- The networking task source is Servo's normal worker queue. It schedules
  local work without issuing a request. The task checks closing, pinned
  status, retained bytes and the execution flag before running the classic
  script. It leaves the single-use delivery flag for dispatch. That flag
  belongs to the test route, independently of the browser owner in #913.
- WorkerGlobalScope::on_complete marks the environment execution-ready
  **before** evaluating JS. The manager waits for ScriptEvaluated instead.
  Missing input, a failed policy check or a failed binding uses the existing
  failure path. Failed evaluation does not release queued events. The
  revocation control acts after evaluation and before message delivery.
- run_until_closed takes the initialized scope and JS context. It preserves
  memory reporting, run_worker_event_loop, microtask checkpoints, closing
  and teardown. ExitNotifier reports WorkerExited on thread exit, including
  unwind. This signal is distinct from a successful join. The manager keeps
  terminated handles for cleanup. A canceled task need not produce an
  evaluation result. A future owner must also handle channel loss, exit
  before readiness and a failed context handshake (currently an expect).

## Remaining dependencies

1. Replace the web-keyed manager lookup and ScopeThings factory for the
   owner path only. Carry an opaque profile, registration and execution
   generation across startup, readiness, errors and exit. Revalidate the
   grant at handoff and delivery. Existing manager reports use worker ID.
2. Separate WorkerGlobalScopeInit, image cache creation and debugger setup
   from mandatory web resource, storage, pipeline, browsing context and
   WebView inputs. Deny web-only APIs on the owned global. Do not invent
   identifiers or borrow a page's channels.
3. Provide an immutable owner package source and explicit restricted policy
   without web response processing. The current pinned_runtime check still
   requires a verified loopback response. Route that separate source through
   the same scheduling and evaluation machinery only after authorization.
4. Repeat warm, cold, revoke, disable and exit-before-ready checks from a
   real owner profile without a page. This experiment establishes neither
   browser-owned execution nor MV3 conformance.

## Reproduce

Apply schedule.patch with git apply --index --whitespace=error-all after
STARTUP.md. The Servo index must move from
`9d44ab09a40db4081da7f7b28efb545cf382e771` to
`f6bf2d1547446974d1b3b1761734718ae1079d7e`.
Patch SHA-256 `af12c8635016b872e9e0d69a5ff3451918c57210e2ad6066873636daa0accf4a`.

Use the locked release build with dummy media, libwebrtc and one job.
For the recorded functional build only, the temporary Cargo config sets
opt-level = 0 and codegen-units = 64 under profile.release.package for
servo-script, servo-layout, servo and servoshell. Other dependencies retain
their release settings. This build is unsuitable for performance comparisons.

From this directory with BINARY pointing at that build in target/release:

```sh
set -e
for variant in global cache; do
  python3 check_async.py "$BINARY" --install-test-package "$variant" --expect-scheduled-start
  python3 check_async.py "$BINARY" --install-test-package "$variant" --expect-scheduled-start --revoke
done
python3 check_async.py "$BINARY" --install-test-package global --expect-scheduled-start --ordinary-control
```

## Recorded functional checks

macOS arm64 headless multiprocess WebDriver with temporary storage, fresh
profile per case. Executable SHA-256
`8b50799c250605d06c668dbdf8a3a1cf6eb6f7aaa85b69d235f1adb3d8a9a638`. The four crates above rebuilt in 4m 28s.
All 28 input trees verified before and after. Strict replay and Rust
formatting passed. No Crown, full WPT, performance or forced failure runs.

| Variant | Cold startup tasks | Cold messages | Cold installs | Outcome |
| --- | ---: | ---: | ---: | --- |
| Global | 1 | 1 | 0 | Async reply with missing value |
| Cache | 1 | 1 | 0 | Async reply with original value |
| Global, revoke | 1 | 0 | 0 | Queued nonce discarded |
| Cache, revoke | 1 | 0 | 0 | Queued nonce discarded |
| Ordinary control | 0 | — | — | No fixture binding or markers |

Each paired case saw a warm asynchronous reply, a stop receipt, a new
execution UUID on the same registration and worker, and one task between
wake and ready. There was one script request through restart. A separate
denied registration check after unregister made the final request count two.
The cache result uses ordinary web CacheStorage and is only a control.
