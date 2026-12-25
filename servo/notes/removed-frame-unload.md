# Unload events for removed frames

Removing an iframe fired no `pagehide`, `visibilitychange` or `unload`. Closing a blank popup fired `unload` alone. The batch ending at `visibilityhandler` fixes both.

## Timing

The specification destroys a removed frame's document without firing these events. Chrome, Firefox and Safari fire them, during the removal. WPT tests both sides:

| Page | Expects |
|---|---|
| `dom/nodes/insertion-removing-steps/insertion-removing-steps-iframe.window.html` | No script runs during removal. Only Servo and Ladybird pass. |
| `svg/struct/scripted/switch_reentrant_removal.html`, `html/semantics/scripting-1/the-template-element/template-for/template-for-invokes-pagehide-*.html` | The handlers run during removal. |

`frameunload` fires them just after the removal instead. The constellation sends `UnloadDocument` to the active documents in the removed subtree, parents first, and then closes their pipelines. This works across event loops, and removal still runs no script. `moveBefore()` does not reach this code.

What a page can notice:

* `iframe.contentWindow` is already null when a handler runs. In browsers that fire during removal it is not.
* A removed document cannot see its own child frames, because they are destroyed with it. The children still get their own events.
* A handler that calls `document.write()` on a parent that has finished parsing replaces the parent. `parserunload`, pending, keeps this from happening [while the parent is still being parsed](#writing-to-a-page-that-is-still-being-parsed).
* `message` events sent by a frame in another event loop have a null `source`.

## Writing to a page that is still being parsed

`document.write()` adds to the page while script runs from its parser. At any other time it replaces the page, which then loads forever unless something calls `document.close()`. The events used to fire in a later task, so a handler that writes to its parent replaced it, even if the parser or one of its scripts had removed the frame.

This needs two stages. `frameunload` fires the events, and `blankpagehide` fires `pagehide` in a frame that is still at its initial `about:blank`. With either preference off, `adoption-agency-pagehide-reentrant-write.html` finishes loading. `visibilityhandler`, which the full run names, is only the last stage of that batch.

`parserunload` keeps a list of the documents in frames that are removed while script can write to the parser. It unloads them, parents first, at the end of the `document.write()` or of the script, or when `document.close()` is called. The message from the constellation still comes, but the events have already fired. Documents in another event loop wait for that message as before. They cannot write to the parent, because their origin differs.

This is still not during the removal, as in Chromium 159, but the text goes into the page there too:

| Frame removed by | Chromium | Before | With `parserunload` |
|---|---|---|---|
| The parser, in `document.write()` | The text is added, before `document.write()` returns | Replaces the page, never loads | As in Chromium |
| A script in the page | The text is added, during the removal | Replaces the page, never loads | The text is added when the script ends |
| The parser, with no script running | Replaces the page, never loads | The same | The same |
| A timer, while the page loads or after it | Replaces the page, never loads if it had not | The same | The same |

The specification avoids the problem because it fires no events. Firing them during the removal would match Chromium in every row, but `insertion-removing-steps-iframe.window.html` forbids it.

`document.open()` is different. WPT `unloading-documents/002.html` expects the frames that it removes to be unloaded before it returns, and no page forbids that. `unloadorder`, pending, does so. It only covers documents of the same origin and event loop.

[removed-frame-write.html](../bench/removed-frame-write.html) covers the first two rows, nested frames, several frames, a handler that removes another frame, `document.open()` and `document.close()` in the handler, and a parser that script created. Chromium passes all of its checks.

## Turning the events off

Both preferences are on by default:

* `compat_removed_frame_unload_enabled` controls the events for removed frames.
* `compat_blank_document_pagehide_enabled` controls `pagehide` and `visibilitychange` in an initial `about:blank` document. The specification never marks that document as showing.

The specification could not be opened when the first five stages were written. It has been checked since: [destroying a child navigable](https://html.spec.whatwg.org/multipage/document-sequences.html#destroy-a-child-navigable) destroys its documents without unloading them, so no event fires.

With both off, a local page that removes frames in several ways, moves one and closes a popup gave the same output as the build before the patches, also with `--multiprocess`. So did ten WPT pages, six times each. With only the first off, `close-method.window.html` and `self-et-al.window.html` still pass, and the lost crash test below passes again.

The other entries have no switch. `closedframemessage` and `closingtarget` were not written to depart from the specification, but its text could not be opened to check them. `visibilityhandler` adds an attribute that the specification defines.

## Results

The saved pair compares `compatprefs` with all five patches on Linux x86_64. It covers 2,272 entries: every page that mentions the unload events, every crash test that uses a frame, popup or object, and 1,500 other pages that do. It ran without WPT's HTTP/3 server, which needs IPv6.

Eight entries gained, and all eight passed in six further runs:

* `/page-visibility/iframe-unload.html` and `/page-visibility/onvisibilitychange.html`
* `/html/browsers/the-window-object/self-et-al.window.html` and `/html/browsers/the-window-object/close-method.window.html`
* `/fetch/api/cors/cors-keepalive.any.html` and `/fetch/api/basic/keepalive.any.html`
* `/html/syntax/parsing/adoption-agency-reparenting-pagehide.tentative.html`
* `/html/semantics/embedded-content/the-object-element/object-image-style-recalc-fallback.html`

One loss was real, and `parserunload` [fixes it](#writing-to-a-page-that-is-still-being-parsed). `/html/syntax/parsing/crashtests/adoption-agency-pagehide-reentrant-write.html` was recorded as `CRASH` in every run with the patches. The browser does not crash. The test's handler expects to run while the parent is being parsed. Here it runs later, so its `document.write()` replaces the finished parent and never closes it. The driver appears to wait for that load, as in [WebDriver hangs reported as crashes](webdriver-hangs-reported-as-crashes.md).

`no_window_open_when_term_nesting_level_nonzero.window.html` and `minimize.html` went from `OK` to `ERROR`. Both use `iframe.contentWindow` in a handler after removing the frame. Neither passed before.

The other three losses in the saved pair come and go on both builds. `print-during-unload.html` passed 37 of 80 further runs before and 30 of 80 after. `multiple-pickers-crash.html` passed all 8 on both, and `resource-selection-source-media-env-change.html` failed all 8 on both.

## Results of `parserunload`

The saved pair compares `hyphensproperty` with `parserunload` on Linux x86_64. It covers 4,820 pages: the 2,272 above, and every page in `html/browsers`, `html/semantics/embedded-content`, `html/syntax`, `html/webappapis/dynamic-markup-insertion`, `navigation-api`, `page-visibility` and `dom/nodes`. Passing pages went from 3,843 to 3,844.

`adoption-agency-pagehide-reentrant-write.html` is the only repeatable change. It was recorded as `CRASH` in all seven runs before, and passed all seven after. The eight pages that the first batch gained still pass, and so does `insertion-removing-steps-iframe.window.html`.

Ten other pages changed. None is credited to the patch:

* `document-write-iframe.html`, `multiple-pickers-crash.html` and `cross-realm-read.html` passed all 18 further runs on both builds.
* `navigation-unload-same-origin-fragment.html`, `embedded-svg-document-fragment-does-not-scroll-parent.tentative.html`, `iframe-loading-lazy-reload-location-reload.html`, `iframe_005.html`, `unloading-documents/005.html` and `shared-workers.https.html` vary on both builds.
* `order-in-new-document-navigation-iframe.html` failed 5 of 18 further runs with the patch and 2 of 18 without, then 1 of 50 on each build. The page never removes a frame, so it does not reach the new code.

## Still timing out

At `hyphensproperty` and at `parserunload`, `abort.sub.window.html` and `unload/006.html` pass. They used to be listed here. The rest give the same result on both builds, and also with both preferences off. So none of them shares the cause of the lost crash test.

| Page | Cause |
|---|---|
| `ignore-opens-during-unload.window.html`, `bailout-side-effects-ignore-opens-during-unload.window.html`, `bailout-exception-vs-return-origin.sub.window.html`, `bailout-exception-vs-return-xml.window.html` | The `beforeunload` cases never finish when the parent navigates the frame. The `unload` cases fail as well. |
| `prompt/004.html` | It goes back in history inside a frame and waits for the first document. No frame is removed. The exact cause was not traced. |
| `multiple-append-mutated-in-unload.https.html` in `dom/nodes/crashtests`, recorded as `CRASH` | It removes and inserts a frame each time the frame loads, so it never stops loading. |
