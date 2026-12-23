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

## Results

The saved pair compares `opaqueorigins` with all five patches on Linux x86_64. It covers 2,272 entries: every page that mentions the unload events, every crash test that uses a frame, popup or object, and 1,500 other pages that do. It ran without WPT's HTTP/3 server, which needs IPv6.

These gains held in repeated runs:

* `/page-visibility/iframe-unload.html` and `/page-visibility/onvisibilitychange.html`
* `/html/browsers/the-window-object/self-et-al.window.html` and `/html/browsers/the-window-object/close-method.window.html`
* `/fetch/api/cors/cors-keepalive.any.html` and `/fetch/api/basic/keepalive.any.html`
* `/html/syntax/parsing/adoption-agency-reparenting-pagehide.tentative.html`
* `/html/semantics/embedded-content/the-object-element/object-image-style-recalc-fallback.html`

One loss is real. `/html/syntax/parsing/crashtests/adoption-agency-pagehide-reentrant-write.html` was recorded as `CRASH` in every run with the patches. The browser does not crash. The test's handler expects to run while the parent is being parsed. Here it runs later, so its `document.write()` replaces the finished parent and never closes it. The driver appears to wait for that load, as in [WebDriver hangs reported as crashes](webdriver-hangs-reported-as-crashes.md).

`no_window_open_when_term_nesting_level_nonzero.window.html` and `minimize.html` went from `OK` to `ERROR`. Both use `iframe.contentWindow` in a handler after removing the frame. Neither passed before.

The other changes come and go on both builds. `iframe_005.html` passed 32 of 48 further runs before and 34 of 48 after.

## Still timing out

| Page | Cause |
|---|---|
| `ignore-opens-during-unload.window.html`, `bailout-side-effects-ignore-opens-during-unload.window.html`, `bailout-exception-vs-return-origin.sub.window.html`, `bailout-exception-vs-return-xml.window.html` | The `beforeunload` cases never finish when the parent navigates the frame. The `unload` cases fail as well. |
| `abort.sub.window.html` | The requests that should survive `document.open()` never complete. |
| `prompt/004.html`, `unload/006.html` | Both go back in history inside a frame and wait for the first document. No frame is removed. The exact cause was not traced. |
