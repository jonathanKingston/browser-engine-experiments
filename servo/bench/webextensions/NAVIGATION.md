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

## Optional live root attribute regression

Use a separate disposable replay with `navigation.patch` already applied
and indexed. From the experiments root run

```sh
git -C "$out/servo" apply --index "$PWD/servo/bench/webextensions/root-attribute.patch"
python3 servo/bench/webextensions/check_navigation.py --out "$out" --root-attribute
```

This changes the fixed package and response opt-in for this replay only.
It moves the one-shot start to insertion of the document element, before
the first inline page script. The top-level check binds a pending lease to
the view and pipeline. The parser checks the active document, origin,
URL, scripting state and CSP again and keeps the actual root on Servo's
script thread.

The isolated realm gets a fixture-specific JavaScript wrapper for
`document.documentElement`. Its only operations read `data-fixture` and
mark it as `seen`. Each call synchronously reaches the same rooted Servo
element via an operation and an integer reply. The script thread accepts
one mark after a read of `page`. Only three known values have codes. No
JS object, page string, native node or general DOM interface crosses
threads. The probe checks wrapper identity, an expando and a live reread.
The first inline page script checks the changed attribute and the absence
of the fixture expando, global and prototype property. Page code runs after
the fixture realm has been torn down, so this cannot test a later page
expando against a still-running fixture.

Expect 16 loads. Two read, mark and read back the attribute. One reads
`other` twice without changing it. Thirteen have no start or probe attempts,
including wrong port, disabled, revoked, missing opt-in and CSP cases.
The test is synchronous and limited to the bundled bytes. It demonstrates
one shared DOM operation, with no general WebIDL wrapper support or
cancellation of a script already running.

## Optional manifest API regression

Use a dedicated stage 3211 replay with only `navigation.patch` applied
and indexed. The manifest and root-attribute patches are alternative
experiments. From the experiments root run

```sh
git -C "$out/servo" apply --index "$PWD/servo/bench/webextensions/manifest.patch"
python3 servo/bench/webextensions/check_navigation.py --out "$out" --manifest
```

The test WebView accepts two byte-exact manifests with different names
and versions and one shared script. Registration copies the selected
manifest. An authorized one-shot lease carries that snapshot into a fresh
isolated realm on its own thread. Each call to `chrome.runtime.getManifest()`
parses the snapshot into a new object in that realm. There is no lookup by
caller-provided extension ID. The test checks nested content script fields,
mutates the returned name and match list, then checks a second read.
The first inline page script and the host's post-load page checks both
require the binding to be absent. The enforced CSP control blocks inline
script and checks absence after load.

Expect 17 navigations. Four authorized loads return package markers
1, 1, 2, 1 with eight native reads. The other 13 have no starts, probes
or reads, including a replacement before fresh consent. The markers
identify the observed name and version in this test only. They are not
extension IDs. This covers a synchronous content-script method on two
fixed packages. It does not test workers, concurrent extensions, a
general manifest parser, localization or a browser installation flow.
