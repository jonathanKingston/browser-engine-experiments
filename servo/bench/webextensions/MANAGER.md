# Service worker manager inputs before spawn

This experiment splits the constructor shared by ordinary worker update and
the retained restart control. It also tests what the pinned owner can do
without a view. **There is no viewless dispatch in this patch.**

## Boundary

PendingExecution owns the real script queue endpoints, shutdown endpoints,
interrupt-context handshake and closing flag for a single start. No worker
thread, registration publisher, storage connector, page identifier or
JavaScript engine is needed to prepare or cancel them.

WebWorkerHost bundles ScopeThings, the web manager sender, font context and
image cache. Both handle_update_job and wake_echo now use web_worker_host
for the view-dependent cache. Initial update still installs the manager's
storage connectors before forming this bundle. Restart retains its existing
web inputs. update_serviceworker requires both concrete values before it
can spawn. Neither path accepts an optional web host or builds a placeholder.

The standalone --check-owner-manager path returns before desktop startup,
Servo construction, WebView creation or JS initialization. It checks the
pinned slot before preparing any manager endpoints. After a successful claim
the check explicitly cancels the unbound pending execution. It verifies the
closing flag, failed sends to both dropped receivers and a disconnected
context reply channel. It never enters update_serviceworker. This measures
pre-spawn teardown only. It does not test an automatic rejection from a
running manager, a live worker's shutdown or an owner message listener.

## Why launch stops here

ServiceWorkerManagerFactory::create still requires web registration
publication, resource traffic, client queries, font service and paint.
ServiceWorkerGlobalScope::new still builds web registration objects.
WorkerGlobalScopeInit feeds GlobalScope::new_inherited real network and
storage channels. The constructor immediately builds a FetchGroup, and
tear_down assumes it exists. The view fallback in script_to_constellation_chan
would be inappropriate for a browser-owned worker.

A separate typed host would need a restricted global constructor, explicit
owner lifecycle messages with registration and execution generations, and
fallible acquisition of web-only services throughout the global's lifetime.
The closing flag and control receiver are usable independently. The
interrupt handle only becomes available after runtime construction. The
current web-side context handshake still uses recv().expect(). An owner
must treat early exit as a failed start and retire the execution before
retrying. See RETAINED.md for the remaining call sites.

## Reproduce

Apply manager.patch after RETAINED.md with git apply --index
--whitespace=error-all. The Servo index moves from
`5c6ea62e21d2aed7fee23e66cfc42a3ebdcdc933` to
`25a9d30adcdc2c2fa8546c21113c1f6c1a8334ed`.
Patch SHA-256 `6839be79655bb610882a2385ed22c3af7e1d0b8f9189997489566cdf48d6cbd0`.

Use the locked functional build from SCHEDULE.md with dummy media,
libwebrtc and one job. Set BINARY to that executable in target/release
and REVIEWED_SHA256 to its recorded digest. From this directory run

```sh
python3 check_startup.py "$BINARY" --reviewed-binary-sha256 "$REVIEWED_SHA256" --manager-only
```

Then run the seven separate headless web controls from RETAINED.md against
the same executable. Those controls use a web registration and real web
services. They cannot establish browser-owned dispatch.

## Recorded checks

- macOS arm64, offline cached functional build in 4m 20s. Only servo-script,
  servo-layout, servo and servoshell rebuilt with opt-level 0 and 64 codegen
  units. SHA-256 `6bd3894f7a5e07daca04678bb77e9f29f25916401b9a1068b84d5f193c116ce8`.
- All 28 source trees verified before and after build. Strict replay and
  four Rust formatting checks passed. No Crown, full WPT or performance run.
- Network-denied manager check with temporary directories. Six command
  gate refusals and three independent authorized cancellations passed.
  Each run rejected unapproved, revoked, stale and disabled states,
  checked the opaque principal has no web storage key and verified removal.
- Seven headless multiprocess web controls passed on the same binary.
  Each allowed variant observed one cold reply. Both revoke and both
  stale-token runs observed zero cold deliveries. Each restart had one
  startup task and zero repeat installs. The ordinary control had no
  fixture task. All checked unregister and browser shutdown.
