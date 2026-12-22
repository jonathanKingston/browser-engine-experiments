# Streams, image URLs, audio, autofocus and WebVTT

The nine entries from `streamfrom` to `areafocus` share one matched pair, saved with `areafocus`, against `webcodecsaudiodecoder` on 1,648 pages. It gained 89 page passes and 491 assertions, and lost no page pass. Safari passes 78 of the new pages, and Chrome or Firefox fails 54 of those. The pair ran on Ubuntu 24.04 x86_64 with the dummy media backend. No full run includes these entries yet.

* The one lost assertion is a summary line in `webaudio/the-audio-api/the-delaynode-interface/no-dezippering.html`. The old test runner puts the number of successful tasks in its name. The page gained 10 assertions.
* `webaudio/the-audio-api/the-offlineaudiocontext-interface/offlineaudiocontext-incremental-rendering.html` now times out. It failed before too. It needs `startRendering(length)`, which only Chrome supports.
* An earlier pair compared the same patches with `columnrepaint` on 4,458 pages, including all of the 1,648. It gained 92 page passes and lost none. Those builds are not on the current series, so that report is not saved. It also gained `streams/readable-byte-streams/crashtests/cross-realm-read.html`, which is intermittent and not credited to these entries.
* `cargo test -p servo-webvtt` passed, including a new test for region parsing.

Known gaps:

* `url()` modifiers work only for images. `@font-face`, `@import` and SVG resources reject them, because their requests would ignore them.
* WebVTT regions are parsed and linked to cues, but do not change how cues are rendered.
* Focus does not move into an iframe in time for the `document-with-fragment-*` autofocus tests.
