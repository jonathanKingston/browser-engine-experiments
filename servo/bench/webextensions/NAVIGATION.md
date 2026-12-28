# A single isolated start in a test WebView

This opt-in experiment applies to stage 3211 (`blankframecanvas`, Servo tree
`79c2be134807bbe7bfefa9ceffcfc7676ea7f3a6`). It lives outside the replay
series. Use a dedicated checkout with normal Servo build prerequisites,
the pinned Rust toolchain, Python 3.11+ and the published x86_64 Linux
SpiderMonkey archive. The runner checks its digest, the indexed Servo
test tree and dependency trees, and refuses tracked working tree changes.
Use free loopback ports 43197 and 43198.

From the experiments repository root, with a fresh output directory, run

```sh
out="$PWD/.runs/isolated-navigation"
python3 scripts/replay_servo.py --out "$out" --through blankframecanvas
git -C "$out/servo" apply --index "$PWD/servo/bench/webextensions/navigation.patch"
python3 servo/bench/webextensions/check_navigation.py --out "$out"
```

The last command builds just the integration test with the replay's local
Cargo overrides, starts both loopback servers and runs the named test.
It expects 14 loads, two successful starts and 12 empty results. Rust
checks the result for each load and the page's first inline observation.

The test reads the unpacked manifest and script from the patched source.
A WebView accepts only those exact bytes. The host must explicitly grant
the fixed origin and arm each start. A top-level HTML response must match
the exact requested and final URL, origin and fixture header. Either CSP
header disqualifies the response. This is a test-specific exact match,
including the port, with no general match-pattern parsing.

Before parsing, a separate thread runs the fixed script and one probe in a
new non-system SpiderMonkey realm. Only integers return to the script
thread. Success requires teardown and the principal and realm destruction
callbacks. No DOM, user scripts, extension bindings or arbitrary source
are provided to that realm. The test covers denial, revocation and
disablement before loading, plus a fresh start following denial. It does
not establish cancellation of in-flight script, multiprocess behavior,
browser installation, persistent worlds or WebExtensions API support.
