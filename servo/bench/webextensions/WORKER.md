# Service worker lifecycle control

This opt-in test runs the exact script named in one Manifest V3 fixture as
an **ordinary HTTP service worker**. It tests the worker machinery a future
extension event adapter would need. The test runner reads the manifest.
Servo sees only the normal service worker registration and message APIs.
There is no extension installer, extension origin or runtime event here.

From the repository root, point the test at a built stage in its replay
directory so the existing WebDriver runner can find the matching WPT prefs.

```sh
python3 -m unittest discover -s tests -p 'test_webextension*.py'
python3 servo/bench/webextensions/check_worker.py \
  .runs/servo/servo/target/release/blankframecanvas --allow-echo-fixture
```

The test pins both inputs by digest and serves their worker bytes from a
temporary loopback port only during the allowed interval. The client is
outside the registration scope so no controlled tab holds the registration
open. A fresh headless session uses the multiprocess flag and the tab
runner's experimental preferences, including service workers.

1. Check that registration fails while the server refuses the script.
2. Allow the fixture, register it, and send a fresh nonce over a message
   event with a reply port. Check the scope, worker and event interfaces,
   nonce, boot UUID and sequence. Close the first client and repeat from a
   new tab. The sequence advances under the same boot UUID.
3. Unregister, observe the redundant state and check that the registration
   is gone. Register the same script again. The old handle must not answer
   and the new worker must answer with a fresh UUID and sequence one.
4. Stop serving the script and explicitly unregister again. Check the old
   handle, require a refused registration request and verify the empty
   registration list. Each retired handle check accepts InvalidStateError
   or no reply within 500 ms. Silence alone cannot prove termination.

On stage 3211 (Servo tree `79c2be134807bbe7bfefa9ceffcfc7676ea7f3a6`),
three fresh optimized arm64 macOS runs each produced three correct echoes,
two distinct boots, two denied registrations, two retired handle checks
and zero registrations after disable.

## What is still missing

A fresh registration does **not** prove waking the same registration.
In the applied Servo tree, under `components/script/dom/serviceworker/`:

- `serviceworker_manager.rs` forwards client messages to an existing
  worker in `handle_message_from_constellation`. Its timeout arm does
  nothing. `terminate_worker` removes the worker. `update_serviceworker`
  creates a new worker ID for an update.
- `serviceworkerglobalscope.rs` starts the scope in
  `run_serviceworker_scope`, dispatches `ExtendableMessageEvent` and
  returns false from `has_timed_out`.

The next engine test needs an opt-in host hook to stop an idle execution
while retaining the registration and its installed script. On the next
authorized event, check the same registration identity, a new boot UUID,
and one reply after startup. Revocation must also cancel queued delivery.
Keep that hook out of page and ordinary worker bindings.
