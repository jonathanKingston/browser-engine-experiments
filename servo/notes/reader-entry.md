# Following focus into a labeled text field

**Archived Linux trial, stage 3110 only.** With page accessibility enabled, the page received focus on Destination and the browser exited before the reader announced the field. Typing and clearing were never reached in that run. This observation has no verification on the newer series. At review time [main at f6f46ba8](https://github.com/jonathanKingston/browser-engine-experiments/blob/f6f46ba859d9045623af36caa77c71a4922ab5f0/servo/pins.json) reached stage 3211, `blankframecanvas`. The shared upstream version string cannot identify a patched build.

The [fixture](../bench/reader/entry.html) has one label and one empty text input. The window already has a browser toolbar with its own text field. A click on blank page padding first establishes a known starting point. This leaves keyboard-only entry from browser chrome untested.

| Run | Page and reader observations |
|---|---|
| [Servo, default settings](../results/reader-trial/entry-default.json) | The browser frame, button and entry appeared outside the document. No page tree arrived. DOM focus, typing and clearing worked. Orca echoed the keys. |
| [Servo, page accessibility enabled](../results/reader-trial/entry-series-on.json) | The page exposed an editable entry named Destination on load. Tab produced the DOM marker for a focused empty field with the caret at zero. The browser exited with status 101 before the trial captured native field focus or speech naming it. |
| [Firefox ESR 153.5.1](../results/reader-trial/entry-firefox.json) | AT-SPI delivered field focus. Orca requested “Destination entry.” The field retained focus and the DOM and native caret both moved from 0 to 1 and back to 0. |

A DOM focus marker and a correct initial name do not establish that a reader can use the control. The interruption bounds the observation to the focus step. Its cause is unresolved. This check is separate from the [ten-page native inventory](screen-readers.md) and does not change its score.

## Provenance

One headed trial per condition on 27 December 2026, Debian 13.7 x86-64, private Xvfb and D-Bus sessions, AT-SPI 2.56.2, Orca 48.1, Speech Dispatcher 0.12.0 with silent output. The speech records are dispatch requests. Audio, braille and other platforms were not assessed.

* [Archived series](https://github.com/jonathanKingston/browser-engine-experiments/blob/b637f7cbff325c124342eea0388ce3855772abc0/servo/pins.json) through `verticaltextareascrollbar` (3110), Servo `158dd1a9887feeb86dae5d533e8e57273a1ee848`, applied Servo tree `fdb6259bfca9400003c3e96d59cadbce690d7915`.
* Quick release, rtc WebRTC, dummy media, default process-per-site. Both Servo records use executable SHA-256 `222223ba9f1088e7571bc62ab5bbe3c3445d3c1677a0b8f8dfbfac3ed16a1c1e`. Only the enabled trial added `--pref=accessibility_enabled=true`.
* The archived harness served the fixture as `index.html` on loopback. It received only fixed event names. Each record contains the page and executable digests. `empty-start` means the field had focus with empty text and both selection offsets at zero. `one-end` means the focused field held x with both offsets at one.

## Checks

Run from the repository root.

```sh
python3 scripts/servo_reader_entry.py --check
python3 scripts/servo_reader_entry.py --servo /path/to/servoshell
```

The first command verifies the saved records offline. Success includes preserving the recorded interruption. The second exercises the local file in a fresh headless WebDriver session and keeps the markers in memory. It checks Tab, x and Backspace. A fresh load with an inert input and a following button checks that Tab skips the input and x produces no edit. These two DOM controls passed with the archived binary. Neither command starts a reader or establishes current native support.

For a new native comparison use a dedicated headed Linux test session with Orca. Record the actual build, preferences and binary digest. Open the fixture, click the blank padding, then press Tab once. Require a native focus event on the document's Destination entry, the correct role and name, empty text and caret 0. Check the announcement separately. Only after focus is established, type x and press Backspace. Check that the same field retains focus and that its text and caret agree with the DOM after each key. Record incomplete steps separately and compare with Firefox under the same conditions.
