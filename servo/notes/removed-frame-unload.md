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
* A handler that calls `document.write()` on a parent that has finished parsing replaces the parent.
* `message` events sent by a frame in another event loop have a null `source`.

## Turning the events off

Both preferences are on by default:

* `compat_removed_frame_unload_enabled` controls the events for removed frames.
* `compat_blank_document_pagehide_enabled` controls `pagehide` and `visibilitychange` in an initial `about:blank` document. The specification never marks that document as showing.

The specification could not be opened from the test machine. What it says here comes from comments in WPT and from the steps copied into Servo's source.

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

One loss is real. `/html/syntax/parsing/crashtests/adoption-agency-pagehide-reentrant-write.html` was recorded as `CRASH` in every run with the patches. The browser does not crash. The test's handler expects to run while the parent is being parsed. Here it runs later, so its `document.write()` replaces the finished parent and never closes it. The driver appears to wait for that load, as in [WebDriver hangs reported as crashes](webdriver-hangs-reported-as-crashes.md).

`no_window_open_when_term_nesting_level_nonzero.window.html` and `minimize.html` went from `OK` to `ERROR`. Both use `iframe.contentWindow` in a handler after removing the frame. Neither passed before.

The other three losses in the saved pair come and go on both builds. `print-during-unload.html` passed 37 of 80 further runs before and 30 of 80 after. `multiple-pickers-crash.html` passed all 8 on both, and `resource-selection-source-media-env-change.html` failed all 8 on both.

## Still timing out

| Page | Cause |
|---|---|
| `ignore-opens-during-unload.window.html`, `bailout-side-effects-ignore-opens-during-unload.window.html`, `bailout-exception-vs-return-origin.sub.window.html`, `bailout-exception-vs-return-xml.window.html` | The `beforeunload` cases never finish when the parent navigates the frame. The `unload` cases fail as well. |
| `abort.sub.window.html` | The requests that should survive `document.open()` never complete. |
| `prompt/004.html`, `unload/006.html` | Both go back in history inside a frame and wait for the first document. No frame is removed. The exact cause was not traced. |
