# Manifest visibility and Web Platform Tests

These tentative tests target [execution contexts](https://w3c.github.io/webextensions/specification/index.html#execution-contexts)
and [isolated worlds](https://w3c.github.io/webextensions/specification/index.html#isolated-worlds).
They use two different WPT entry points. Keep the results separate.

| Test | What it establishes | What the runner needs |
| --- | --- | --- |
| `manifest-visibility.tentative.html` | An ordinary page and its dedicated worker cannot read an extension manifest. Vendor namespaces may exist. | Standard WPT resources, no extension setup |
| `browser.runtime.getManifest.tentative.extension.js` | The installed background package can read its own manifest and a second read is independent of local edits. | WPT extension installation, background execution and `browser.test` events |
| `check_wpt.py` | The first page stays isolated during a real, granted content-script start. A second origin gets no execution. | The separate stage 3211 test WebView adapter below |

A passing page without a running extension proves only the absence checks.
The native extension test proposes API behavior for review. The execution-context
draft alone does not specify all snapshot semantics. Neither fixture is an
upstream acceptance or interoperability claim.

## Standard WPT entry points

Use a fresh disposable WPT checkout at the `wpt` revision in `servo/pins.json`
(`c154e12b61df783fb65da501f1b414c4a35db3bb`). From the experiments root,
with `wpt` set to that checkout, copy only the candidate files.

```sh
cp -R servo/bench/webextensions/wpt/web-extensions/. "$wpt/web-extensions/"
(
  cd "$wpt"
  ./wpt lint web-extensions/browser.runtime.getManifest.tentative.extension.js \
    web-extensions/manifest-visibility.tentative.html \
    web-extensions/resources/manifest-visibility-worker.js \
    web-extensions/resources/manifest-visibility/manifest.json \
    web-extensions/resources/manifest-visibility/background.js
)
```

Select one URL at a time in a configured WPT runner.

- `/web-extensions/manifest-visibility.tentative.html` uses `test`, `promise_test`
  and worker cleanup. The HTML contains no installation commands.
- `/web-extensions/browser.runtime.getManifest.tentative.extension.html` is generated
  by WPT from the JavaScript entry point. Do not author a second HTML wrapper.
  Follow the [extension test guide](https://web-platform-tests.org/writing-tests/testharness.html#extension-tests-extension-js).
  The pinned [helper](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/resources/web-extensions-helper.js)
  installs the package with testdriver, translates `browser.test` events into
  testharness results, removes listeners and uninstalls before completion.

[WebDriver BiDi install](https://www.w3.org/TR/webdriver-bidi/#command-webExtension-install)
and [uninstall](https://www.w3.org/TR/webdriver-bidi/#command-webExtension-uninstall)
are transport operations. The pinned
[protocol interface](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/tools/wptrunner/wptrunner/executors/protocol.py#L374)
has [classic and BiDi implementations](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/tools/wptrunner/wptrunner/executors/executorwebdriver.py)
and a [Marionette implementation](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/tools/wptrunner/wptrunner/executors/executormarionette.py#L827).
The [Servo executor](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/tools/wptrunner/wptrunner/executors/executorservo.py)
inherits WebDriver plumbing. This does not implement those commands in
the browser or provide the required event API. Keep the existing
`webdriver/tests/bidi/web_extension` transport tests separate.

## Focused WebView entry point

Prepare a dedicated `navigation.patch` plus `manifest.patch` replay as in
[NAVIGATION.md](NAVIGATION.md). From the repository root run

```sh
python3 servo/bench/webextensions/check_wpt.py --out "$out" --wpt "$wpt"
```

The adapter verifies the replay, compiles a temporary integration test and
serves the same HTML and worker bytes at the bundled fixture's path on
127.0.0.1 ports 43197 and 43198. It reads the pinned harness from Git and
appends a completion callback to the reporter in memory. Rust checks the
harness and both subtests, registers the existing byte-exact package,
grants only the first origin and removes the registration on drop.
An enforcing timeout, missing result or failing subtest fails the run.

Expect six loads with two page checks each. Only the granted load may start
the bundled script and make two native manifest reads. Uninstalled,
ungranted, wrong-origin, disabled and removed loads must have zero attempts.
These are adapter scenarios for one HTML fixture. The adapter does not run
the generated background test, simulate testdriver or change any readiness
score.
