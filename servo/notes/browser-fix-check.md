# Checking recent fixes in Ladybird, Firefox and Chrome

Other engines fix bugs that Servo shares. This check took the recent fixes of three browsers, ran their tests on the patched Servo and fixed what was small enough. It ran on 25 December 2026, on the build of `firstletterfloat`. The fixes are the pending batch from `observablearrayfreeze` to `clearedbitmapclips`.

## Where the tests come from

* **Firefox and Chrome** send the tests of their fixes to WPT, so its history has them. The check ran the tests added or changed between the pin, `c154e12b`, and `078ddfbd`.
* **Ladybird** keeps most of its tests in its own repository, as pages that print text and a file with the expected text. The check used revision `cc084237`. A page there can record what Ladybird does and not what the standard says, so only the 432 pages were kept whose expected text Chromium printed too.

Start the next check from these two revisions.

No code was copied. Ladybird's tests are under the BSD 2-Clause license and stay in its repository.

## Results

| Tests | Before | After |
| --- | --- | --- |
| Ladybird pages with the expected text, of 432 | 289 | 311 |
| New or changed WPT pages that pass, of 1,012 | 594 | 597 |
| Pinned WPT pages that pass, of 9,693 in the areas that the fixes touch | 8,382 | 8,388 |

Three Ladybird pages crashed the browser before, and none do now. On the pinned WPT pages, 71 subtests passed only after and 15 only before. The second number has one real loss, in `fetch/api/response/response-consume.html`, where the pinned copy still expects a lower case type. The copy at WPT head passes. The others vary between runs of the same build: 12 in `createImageBitmap-premultiplyAlpha.html` and two in `remove-attr-unblocks-rendering.optional.html`.

One Ladybird page about an IndexedDB upgrade timed out in the last run and passed in the four before it.

Drawing inside a canvas clip was also compared with Chromium directly: eight clips with 13 compositing modes, each with and without a shadow. The old build differed in 104 of the 208 cases and the new one in none. A ninth clip, whose path is made under a transform that is then restored, still differs. `canvasrestorepath` fixes that.

## Left out on purpose

* The scope of inline event handlers, `matches` of a media query list in a frame, and slots after a removal have pending entries already.
* The tests expect the `abort` event of `AbortSignal.timeout()` before the pipe's own steps. [DOM](https://dom.spec.whatwg.org/#run-the-abort-steps) runs the steps first, as Servo does.
* A generated key of an aliased IndexedDB value follows the standard here and differs from the test.
* New features, such as `border-shape` and `link-parameters`, are not fixes.

## Still open

* Canvas: filters and shadows under a transform, and the direction of mixed text.
* WebGL 2: transform feedback objects, sized and float formats, and uploads from a buffer.
* `:lang()` and `:dir()` after a move with `moveBefore()`.
* Focus: an element in a frame that is not displayed, and focusing a shadow host that already has focus inside.
* The order of `document.fonts`, and the `resize` event of a frame that is hidden after it was resized.
* `clients.openWindow()` with an invalid URL.
