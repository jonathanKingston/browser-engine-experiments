# Window bars

`barprop` adds `window.locationbar`, `menubar`, `personalbar`, `scrollbars`, `statusbar` and `toolbar`. Popup tests read `visible` on these and reply to their opener. Without them the popup threw and the opener waited until the test timed out.

`visible` is false when the top-level window is a popup, which `window.open()` decides from its features. The constellation keeps this flag, so it survives a move to another script thread.

## Measurements

The first version of the patch ran on Linux x86_64 on top of `workerfetchbody`: 204 pages under `the-window-object`, `browsers/windows`, `browsers/sandboxing` and the initial empty document, plus `idlharness.https.html` and `no-new-global.window.html`. Ten more pages pass, eight of which used to time out. No assertion or page lost a pass. The current version is being measured again on top of `compatprefs`.

`w.location = url` on a cross-origin popup throws a `SecurityError`, with or without this patch.

## Differences from the specification

WPT disagrees with the specification in two places. By default the patch follows WPT, and Chrome and Safari pass both pages. `--pref compat_window_bars_enabled=false` follows the specification instead. [The list of differences](specification-differences.md) has the other patches like this.

- `visible` is false once the window has no browsing context, as when its frame is removed. The specification returns true. See `BarProp.window.html`.
- A window opened with `noopener` or `noreferrer` is never a popup, even with `popup`. See `window-open-popup-behavior.html`.

## What still fails

| Page | Result | Cause |
|---|---|---|
| `declarative-windowfeatures.tentative.html` | Timeout | Servo has no `windowfeatures` attribute. A link without a target then navigates the test page itself. |
| `open_fires_resize.tentative.html` | Timeout | A new window starts at the size of its opener and is never resized, so no `resize` event fires. |
| `open-features-split.tentative.html?split-basic` and `?split-hints` | Fails | The proposed `split` feature is not supported, so it counts as an ordinary feature and opens a popup. |
| `window-open-windowfeatures-values.html` | Fails | A window opened with `noreferrer=0` or another false value sends no referrer. |
| `window-reuse.tentative.html` | Fails | A window that leaves its first `about:blank` keeps its global object. |
