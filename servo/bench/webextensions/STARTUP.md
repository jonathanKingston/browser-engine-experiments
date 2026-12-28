# Isolated worker script startup

Stack startup.patch immediately after owner.patch from #913. This is a standalone
test process. It takes the command path before desktop initialization and uses the
same Slot implementation as the browser owner in a new temporary in-memory slot.
It does not attach to a running browser profile or create a WebView.

The owner holds each launch until the last claim. Only the pinned echo.js bytes,
opaque registration principal and generation pass to the thread. No URL, storage
key, loader, client or routing channel is supplied. The principal is host metadata,
not a SpiderMonkey security principal. Each approved thread creates a fresh
SpiderMonkey runtime and simple global. A fixed startup shim supplies a per-boot
UUID and three registration slots. The check observes the script's boot value,
callable listener registrations, zero install and message counters and absence of
the listed web capabilities. The owner joins the thread before starting another.
Revocation, replacement with a newly approved install and disablement during the
hold each end the thread before JS initialization.

## Reproduce

Use stage 3211 and replay the worker review stack through #913 as in OWNER.md.
From the Servo checkout, set BENCH to this directory and run the following.

```sh
test "$(git write-tree)" = 56c524b149242ffdcca95d3ad2d60bd38846f28e
git apply --index --whitespace=error-all "$BENCH/startup.patch"
test "$(git write-tree)" = 9d44ab09a40db4081da7f7b28efb545cf382e771
```

Use the repository's pinned optimized build with dummy media, libwebrtc,
--locked and one job. Place the reviewed executable under target/release in
this checkout. Provide its independently recorded build digest to Python 3.11+.

```sh
python3 -B "$BENCH/check_startup.py" target/release/ownedstart \
  --reviewed-binary-sha256 "$REVIEWED_SHA256"
```

The driver checks the executable and both fixture file digests, uses disposable
directories and invokes only --check-owned-startup. Successful cases require
SERVO_TEST_WORKER_OWNER=reviewed. The recorded macOS arm64 run additionally
denied networking and confined writes to temporary scratch.

- Patch SHA-256 bdb0178d3e9791341a05c6444f798b2f36bf841b6e351195823d3eb40ebfef47
- Optimized executable SHA-256 c2ec8a7ae00ab2f98c2e03d2adb17f1916f7a184dcdb94437e0a19433e5fab3e
- All 28 input trees verified before and after build. Strict replay and four
  Rust formatting checks passed. No Crown or full WPT run.
- Six command gate refusals. Three fresh processes each joined two executions
  on generation 1 with a stable opaque principal. Six distinct UUIDs overall.
  All three held-start refusal cases passed in each process.

## Remaining integration

The ordinary service worker path builds ScopeThings from a web client, passes
resource and storage channels through WorkerGlobalScopeInit, and processes
response metadata even for cached bytes. Its event loop and promise queue
assume DOM globals. This test never constructs ServiceWorkerGlobalScope.
It exercises top-level evaluation only. The shim cannot deliver events or
provide timers, asynchronous responses or storage. A separate host-owned
event loop, promise scheduling, live profile binding and grant checks through
delivery and shutdown are still needed before testing extension wake.
