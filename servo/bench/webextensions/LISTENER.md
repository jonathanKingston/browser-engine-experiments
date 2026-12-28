# One host event per execution

This is an opt-in experiment for the pinned loopback fixture. Apply
`fixture.patch` with `git apply --index --whitespace=error-all` **after**
`wake.patch` in an isolated stage 3211 Servo checkout. Check `git write-tree`.

* Before 03bb6028a0fd3f9c9b9e04b48773c168e3a95614
* After cdc35fd0ba40221326dbfce69092fba0c97336d7
* Incremental patch SHA-256 9b24ebe56a32a12bbde816e1dcbf3b0fdd393ce3d55b1524710adb132d71aa43

Use the same dependencies and resources as the wake control. From here run

    python3.11 check_listener.py "$binary" --allow-echo-fixture
    python3.11 check_listener.py "$binary" --allow-echo-fixture --revoke
    python3.11 check_wake.py "$binary" --allow-echo-fixture

The driver checks the original manifest and script digests. In the two
listener cases it sets SERVO_TEST_ECHO_PORT and SERVO_TEST_FIXTURE_ROUTE.
The engine appends a fixed test companion to the pinned script at execution
time. The companion registers a synchronous listener with a lexical adapter.
The sender label is fixed in that adapter. No runtime namespace is put on
the global object. This does not implement an extension API or an installer.

The manager generates one typed message on activation. After acknowledgement
and exit it queues a second message and restarts the retained version. The
registration ID, worker ID and process-local single-use execution handle stay
in Rust. Only the nonce enters the listener as payload. This adapts the
offline routing experiment to the worker channel. There is no external event
source or profile permission store.

With revocation enabled the manager withdraws its test grant after evaluation
while the queue is held, just before release. The subsequent ordinary echo
checks that the new execution is alive. The harness checks the same DOM
objects, only one script request before removal, no duplicate receipt through
unregister and a refused registration afterward.

On optimized arm64 macOS with dummy media, libwebrtc and site-per-process,
the unmodified wake build produced no listener markers. The candidate passed
three fresh runs per listener case and one original wake control. All 28 trees
matched the expected set. The three Rust changes passed the format check.
No Crown or full WPT run was performed.
