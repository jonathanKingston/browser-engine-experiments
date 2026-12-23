# Idle callbacks, `window.find()` and Event Timing

Four stages, measured together, close three of the gaps in the [timeout triage](timeout-triage.md).

| Stage | What it adds | Preference |
|---|---|---|
| `idlecallbacks` | `requestIdleCallback()`, `cancelIdleCallback()` and `IdleDeadline` | `dom_request_idle_callback_enabled` |
| `windowfind` | `window.find()` | `dom_window_find_enabled` |
| `clicktrust` | Clicks that a label or a key press causes keep the trust and the pointer of the user's event | None |
| `eventtiming` | `PerformanceEventTiming`, `performance.eventCounts`, `performance.interactionCount` and `durationThreshold` | `dom_event_timing_enabled` |

The three preferences are off by default and on in Servo's experimental configuration, which the runs use.

## Results

The [saved comparison](../results/focused/eventtiming.json.gz) runs 3,791 pages on `svgimagesize` and on `eventtiming`. They include the scheduler, performance timeline, pointer, keyboard, selection, editing and form pages. Passing pages go from 2,397 to 2,493. That is 96 gained and none lost. Passing assertions go from 73,135 to 73,314, none lost. No page newly crashes. Both sides are release builds on Linux x86_64. The machine has no IPv6, so both ran without the WebTransport server.

| Pages | Before | After |
|---|---:|---:|
| `/requestidlecallback/` (21) | 0 | 21 |
| `/event-timing/` (77) | 4 | 71 |

These were nearly all the same gap as the listed timeouts. Eight more pages are gained elsewhere:

* `requestIdleCallback()`: `css/css-tables/crashtests/atomic-item-crash.html`
* `window.find()`:
  * `css/css-masking/clip-path/clip-path-document-element-dynamic-resource-crash.html`
  * `css/css-ui/interactivity-inert-find.html`
  * `editing/crashtests/insertimage-with-replacing-selection-in-picture-element.html`
  * `inert/inert-and-find.html`, `inert/inert-and-find-flat-tree.html` and `inert/inert-with-modal-dialog-003.html`
* Trusted clicks: `html/semantics/forms/the-label-element/label-forwarded-click-pointer-properties.html`

An earlier full run had the same result for every page. That build lacked only the fixes for four rooting mistakes that the `crown` lint found. The gained pages also ran three more times on it. All passed each time, except `event-timing/buffered-and-duration-threshold.html`, which failed once when four browsers ran at a time and passed ten runs on its own. Its first click can be reported just after the page adds its second observer. That observer asks for events from 16 ms, so it gets the entry, but the test expects 104 ms.

`pointerevents/compat/pointerevent_touch-action_two-finger_interaction.html` timed out before and finished after. That is noise. It finished in three more runs of both builds.

## Idle callbacks

The patch follows the [requestIdleCallback specification](https://w3c.github.io/requestidlecallback/) and the deadline in [HTML's event loop](https://html.spec.whatwg.org/multipage/webappapis.html#event-loop-processing-model).

* An idle period lasts at most 50 ms. It ends sooner if a timer is due or a frame is expected. `timeRemaining()` works this out again on each call, so it drops when a callback sets a timer or asks for an animation frame.
* One callback runs at a time. The event loop then looks for other work, so 20,000 callbacks do not delay a timer.
* A callback queued from a callback waits for the next idle period.
* If less than 5 ms is left, callbacks wait. The specification allows such a delay. Without it, they would run between the timers of a busy page. The `timeout` option still applies.
* Callbacks of removed frames and of pages in the back/forward cache do not run.

The queues of `scheduler.postTask()` were no help here. They are ordinary task sources and do not know when the event loop has nothing to do. The timer behind `timeout` is shared.

## `window.find()`

No specification defines `window.find()`. [MDN](https://developer.mozilla.org/en-US/docs/Web/API/Window/find) lists the arguments. Where browsers differ, Servo does this:

| Question | Servo | Other browsers |
|---|---|---|
| `wholeWord` | Honored | Chrome [has honored it since 2015](https://codereview.chromium.org/868463002/). Reports for Firefox ([481513](https://bugzilla.mozilla.org/show_bug.cgi?id=481513), [672395](https://bugzilla.mozilla.org/show_bug.cgi?id=672395)) and WebKit ([13016](https://bugs.webkit.org/show_bug.cgi?id=13016), [64761](https://bugs.webkit.org/show_bug.cgi?id=64761)) say it does nothing |
| `searchInFrames` and `showDialog` | Ignored | Chrome ignores both |
| Text typed into form controls | Does not match | Chrome matches it, from memory. Not checked |
| Default search | Ignores case, goes forward and does not wrap | The same |

These browser reports are old, and no other browser was run for this table.

The search starts after the selection, or before it when going backwards. A match becomes the selection and scrolls into view. Without a match, the selection stays. An empty string never matches.

Text does not match if it is in an element with `display: none`, `visibility: hidden`, `content-visibility: hidden` or `inert`, or in a closed `<details>`. A match can cross inline elements and shadow roots, but not blocks. White space is collapsed and soft hyphens are skipped.

The search takes time in proportion to the page, whatever the string is. On a page with 700,000 characters, the first search took about 0.4 s while the machine was busy, and later ones 3 to 7 ms. The text is kept until the next restyle. A page that changes something between searches pays about 14 ms each time.

### Sharing the search

`sharedtextsearch` and `findscroll` came later. [Text fragments](https://github.com/jonathankingston/browser-engine-experiments/pull/354) had a second copy of this search. `textsearch.rs` now has the only one, and `textdirective.rs` keeps the parsing and matching of directives. The two uses differ on purpose:

| | `window.find()` | Text fragments |
|---|---|---|
| Case | An option, folded one character at a time | Ignored, folded in full |
| Inert text and text of built-in widgets | Skipped, as it can't be selected | Searched |
| `hidden=until-found` and closed `<details>` | Skipped | Searched, then revealed |
| Images, controls and `<br>` | Separate the text around them | `<br>` counts as white space, the others are ignored |

One result of `find()` changes. `wholeWord` uses the Unicode word rules that text fragments use, so `can` is not a word in `can't`.

`findscroll` scrolls to the rectangles of the match. With a match in the middle of a paragraph of 20,000 words in a 300px column, the page stayed at the top before and shows the match after. The same goes for matches in nested, sideways, vertical and right-to-left scrolling boxes, and in a frame.

The same local pages ran in the Chromium that comes with Playwright, headless. Searching backwards, wrapping round, case, matches across lines and elements, searches after a script changes the page, `can` in `can't`, `<br>` and images all give the same result. One thing differs: Chromium scrolls the page to a match, but not a scrolling box inside it. Servo scrolls both, as it does for text fragments.

The [saved comparison](../pending/findscroll/focused.json.gz) runs 793 pages: text fragments, selection, inert, focus, CSSOM View and the pages gained above. No page and no assertion changes with either stage. WPT has no page for these scroll positions or word rules, so local pages checked them on both builds. Searching 700,000 characters still takes 2 to 8 ms after the first search.

## Trusted clicks

Pressing Enter on a link, or clicking a label, made Servo fire a `click` with `isTrusted` set to false. Other browsers report the user's own action as trusted, and WPT checks it. Event Timing only measures trusted events, so these clicks were missing.

The click now takes `isTrusted` from the event that caused it. A label also passes on the pointer. `element.click()` and events made by script are still untrusted.

An image button took its coordinates from any trusted click. These clicks have no position, so it now sends `0,0` for them, as before.

## Event Timing

The patch follows the [Event Timing specification](https://w3c.github.io/event-timing/). It covers `event` and `first-input` entries, `durationThreshold`, `interactionId`, the two counters and buffered entries.

* Durations are rounded to 8 ms, as specified. This limits what a page can learn from them.
* The default threshold is 104 ms and the lowest is 16 ms. Up to 150 `event` entries are buffered.
* `interactionId` starts at a random number and grows by 7, so that pages do not use it as a count.
* A duration ends when Servo finishes the rendering update. The specification asks for the time the frame reaches the screen, which script does not know here. Durations are therefore a little short.
* If no frame follows, or the page becomes hidden, the entry is reported with the current time.
* `paintTime` and `presentationTime` are not there yet. The pinned WPT interface file does not list them.

## What still fails

| Page | Result | Why |
|---|---|---|
| `event-timing/interactionid-keyboard-event-simulated-click-checkbox-space.html` | Times out | Servo's WebDriver sets the value of a checkbox instead of sending it keys. The triage lists the same bug for `<input type=button>` |
| `event-timing/event-click-visibilitychange.html` | Times out | Servo's WebDriver cannot minimize a window |
| `event-timing/modal-dialog-interrupt-paint.html` | Error | The test opens an `alert()` that nothing closes. The entry would also have to end when the dialog opens, which is not done |
| `event-timing/TapToStopFling.html` | Times out | It needs a touch fling, and a tap that stops it |
| `event-timing/selection-autoscroll.html` | Times out | It needs a text selection that scrolls the page as it is dragged |
| `event-timing/target-selector.tentative.html` | One failed assertion | The test uses `IMG[src=/images/green.png]` as a selector, which is not valid CSS |
| `scheduler/tentative/yield/yield-priority-idle-callbacks.html` | Times out | Servo has no `scheduler.yield()` |
| `selection/crashtests/selectall-and-find-svg-text-on-selectstart.html` | Times out | Servo does not fire `selectstart` on documents |
| `inert/inert-with-fullscreen-element.html` | Failed assertions | The page expects a fullscreen element to make the rest of the page inert. Servo only does that for modal dialogs |
| `resource-timing/tentative/initiator-url/request-idle-callback.html` | One failed assertion | Servo does not record which script started a fetch from an idle callback |

The first five finished with a failure before, because `PerformanceEventTiming` was missing. They now get far enough to wait. The scheduler page did too.
