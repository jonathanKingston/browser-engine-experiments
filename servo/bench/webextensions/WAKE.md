# Restart one registered classic service worker

This opt-in experiment depends on the echo fixture in #908. It changes no stage.
The client sits outside the worker scope. Neither side receives extension APIs.

Apply `git apply --index --whitespace=error-all /path/to/wake.patch` in an isolated
stage 3211 Servo checkout. Check `git write-tree` before and after.

* Servo pin 158dd1a9887feeb86dae5d533e8e57273a1ee848
* Before 79c2be134807bbe7bfefa9ceffcfc7676ea7f3a6
* After 03bb6028a0fd3f9c9b9e04b48773c168e3a95614

Build each with matching resources and dependencies. The focused run used
optimized arm64 macOS builds with dummy media, libwebrtc and site-per-process.
Run from this directory with Python 3.11 and the WebDriver harness dependencies.

    python3.11 check_wake.py "$binary" --allow-echo-fixture --control
    python3.11 check_wake.py "$binary" --allow-echo-fixture --control --uninstall-before-wake
    python3.11 check_wake.py "$binary" --allow-echo-fixture
    python3.11 check_wake.py "$binary" --allow-echo-fixture --uninstall-before-wake

Each command starts a fresh profile. Controls clear SERVO_TEST_ECHO_PORT.
Otherwise the driver sets it to its ephemeral loopback port. Only the exact
fixture URL and bytes qualify for a one-time shutdown after the first echo.
Wait for the exit notification before posting the next message. The manager
starts a new global from retained script resources and checks active membership
before forwarding the queued message. No pre-stop event is replayed.

Both controls passed on each build. The third command failed on the baseline
with "no verified stop". All four commands passed once on the candidate.
The recorded transitions were

    stopped (5,1) (5,2)
    wake (5,1) (5,2)
    ready (5,2) queued 1

The registration and active worker objects survived. The boot UUID changed,
and echo sequences were 1, 1, 2. Only one script request occurred before
removal. The second request was the intentionally refused registration after
removal. Unregistering while stopped produced only the stop marker and no
stale echo during the 500 ms observation window.

This tests ordinary service worker execution only. It does not cover automatic
eviction, extension startup, storage, or revocation during startup. No full
WPT or Crown run was performed.
