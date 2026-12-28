# Retained response without a request client on the cold thread

This isolates the loader boundary in #915. It is a web service worker
control. The registration and initial fetch still come from a page. The
browser owner in #913 remains disconnected from this path.

## What crosses the thread boundary

Before spawning, run_serviceworker_scope separates the web load inputs
from the worker host. Only an already pinned classic execution omits the
RequestClient and referrer URL. Its manager still has ScopeThings.
No replacement request client, origin, storage key, view or URL is made.

start_retained_response requires the existing verified response, matching
worker script URL, enabled fixture and HTTP response policy. The original
pin check binds exact bytes, loopback URL, scope and selected package.
There is no fallback fetch on failure. WorkerGlobalScope reuses the same
response URL, CSP, embedder policy, referrer policy, connection allowlists,
integrity policy, cross-origin isolation and reporting endpoint steps.
Local URL inheritance and the dedicated-worker owner policy check remain
on the regular path. Service workers already skip client/controller setup.

The cold task checks closing and its execution flag. Evaluation must succeed
before the manager releases the queued event. The stale control substitutes
the old execution's spent token for the sole cold delivery. It does not
rearm the token. The real worker checks pointer identity before consuming
the current execution's grant or calling JS. The revoke control separately
drops the queued event at the manager. These checks cover execution lifetime
within a web registration, not install generations in the browser owner.

## Host requirements and stopping point

| Source | Current dependency | Required split |
| --- | --- | --- |
| serviceworkerglobalscope.rs, run_serviceworker_scope and run_until_closed | ScriptEventLoopId, ScriptEventLoopSender, Runtime, TaskQueue, control receiver, closing flag, interrupt sender, profiler and exit notifier | Keep the real queue, JS jobs, timers, profiling and termination. Report startup failure, evaluation and exit with the owner execution identity. A context handle alone does not mean ready. |
| serviceworker_manager.rs, wake_echo and update_serviceworker | ScopeThings, WebViewId for the image cache, PipelineId, page devtools routing and a web registration | Separate an owner-specific launch record before constructing these web services. Handle context-channel loss instead of relying on recv().expect(). |
| serviceworkerglobalscope.rs, new and new_inherited | BrowsingContextId, WebViewId, ImageCache and codec, FontContext, manager sender, ServiceWorkerRegistrationInfo and URL-based DOM objects | Separate web-only handles and registration object creation from the core global. The pinned script needs no image, font or page capability to handle the event. |
| workers/workerglobalscope.rs, new_inherited | WorkerGlobalScopeInit, origin, agent cluster, worker ID, inherited controller and claim URL, TaskManager using a PipelineId | Carry the actual opaque owner, install generation and a fresh execution identity. Keep scheduling independent of page routing. Deny inherited web capabilities. |
| globalscope/globalscope.rs, new_inherited, script_to_constellation_chan and tear_down | ResourceThreads immediately creates a FetchGroup. StorageThreads and embedder and constellation senders are mandatory. Missing view IDs can become TEST_WEBVIEW_ID. Teardown terminates the fetch group. | Make web service acquisition fallible and teardown conditional before permitting a viewless global. Reject access at each web API boundary. Never use the fallback ID for an owned worker. |

Merely omitting a view ID would leave network, storage and navigation
authority attached. The next safe constructor change must cover the typed
host services and their callers together. No new browser launch path,
standalone realm or default permission is introduced here.

## Reproduce

Apply retained.patch with git apply --index --whitespace=error-all after
SCHEDULE.md. Servo index `f6bf2d1547446974d1b3b1761734718ae1079d7e`
becomes `5c6ea62e21d2aed7fee23e66cfc42a3ebdcdc933`.
Patch SHA-256 `89e5e754956c94d44c582888cd041d973d89b8992be3f5d71d8cd1520aabf44c`.

Use the same locked functional build as SCHEDULE.md. Run from this directory
with BINARY pointing at the executable under target/release.

```sh
set -e
for variant in global cache; do
  python3 check_async.py "$BINARY" --install-test-package "$variant" --expect-retained-response
  python3 check_async.py "$BINARY" --install-test-package "$variant" --expect-retained-response --revoke
  python3 check_async.py "$BINARY" --install-test-package "$variant" --expect-retained-response --stale
done
python3 check_async.py "$BINARY" --install-test-package global --expect-retained-response --ordinary-control
```

## Recorded checks

macOS arm64, headless multiprocess WebDriver, temporary storage and a
fresh profile per run. Locked release build with dummy media, libwebrtc
and one offline job. Only servo-script, servo-layout, servo and servoshell
rebuilt with opt-level 0 and 64 codegen units. Build time 4m 21s.
Binary SHA-256 `2aa26ad6f865d79a29610f5d997b0c3c6b48716ef569ca4ea1fb5782d7dc27ac`.
All 28 trees verified before and after. Strict replay and formatting of
three Rust files passed. No Crown, full WPT or performance comparison.

Seven checks passed. Each of six paired runs observed a warm reply, stop,
one retained response and one startup task before readiness, a new boot ID
on the same registration and zero repeat installs. Both allowed runs got
one cold reply. Only the web cache control recovered the install value.
Both stale cases rejected the exact cold nonce at the worker. Both revoke
cases dropped it at the manager. All four refusal cases observed zero cold
messages. No restart fetched the script again. The ordinary control had
no fixture binding or startup markers. All seven checked unregister, denied
re-registration, absence of late fixture callbacks and browser shutdown.
