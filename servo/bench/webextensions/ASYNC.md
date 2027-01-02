# Top-level listener and asynchronous worker reply

Apply `async.patch` after the two test patches in WAKE.md and LISTENER.md.
Use `git apply --index --whitespace=error-all` in the isolated Servo checkout
and check `git write-tree` before and after.

* Before  cdc35fd0ba40221326dbfce69092fba0c97336d7
* After  37cee2f7fa219239b486de5900d1b0858e6e78ea
* Patch SHA-256  81069e7ea55ce410c44ee1d6f841b4450eaf309dad67a66568a21f1130af6bc5

From this directory run the following with the matching headless binary.

    for variant in global cache; do
        python3.11 check_async.py "$binary" --install-test-package "$variant"
        python3.11 check_async.py "$binary" --install-test-package "$variant" --revoke
    done
    python3.11 check_async.py "$binary" --install-test-package cache --ordinary-control

The driver checks a single MV3 manifest and two exact script digests. The
variants prepend one constant to async/echo.js. The patch embeds the same
body for byte comparison. The selected variant, port, scope, requested and
final script URL and body must match. Each run uses a new profile.

The binding runs separately before the package script. The package itself
registers top-level browser.runtime.onInstalled and onMessage listeners.
The host sends an install notification once on the first authorized dispatch
for this retained script map. A native Promise handler keeps the event active
through the asynchronous response. Revocation happens after evaluation while
the manager still holds the queue. A subsequent ordinary message reads the
new execution's counters without triggering a runtime listener.

The test uses an ordinary loopback registration, a fixed JavaScript binding
and a manager-generated event. The install switch selects a synthetic package
for this one run. There is no independent extension registry, persistent grant,
external sender or general installer. The cache variant uses origin Cache
Storage in the disposable profile. This provides no extension storage isolation.

## Focused results

On optimized arm64 macOS with dummy media, libwebrtc and site-per-process,
both variants failed registration on the preceding listener build. Each of
the four variant and revocation combinations passed twice on the candidate.
Both warm replies contained an install UUID. Across a verified stop and wake
of the same registration and version, only the cache variant recovered that
UUID. Both cold executions had zero installs and a new boot UUID. Revoked
executions remained responsive with zero message callbacks.

The page, dedicated worker and ordinary service worker isolation controls
passed, as did the previous wake and both listener cases. All 28 trees matched.
Both Rust changes passed the format check. No Crown or full WPT run.
