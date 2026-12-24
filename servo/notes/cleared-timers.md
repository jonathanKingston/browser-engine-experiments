# Timers that run after they were cleared

A document that can't be kept for history has its timers cleared when it unloads. `OneshotTimers::clear()` only emptied the lists of timers and of script timers. Two things went wrong, both on the unpatched pin and at stage 1504 (`svgcsstransform`). `timerclear` fixes both. No earlier stage changes `timers.rs`.

## The panic

`fire_timer` ignores an event that isn't the expected one, then takes the next timer without checking that there is one. `suspend()` and `unschedule_callback()` invalidate the expected event, but `clear()` did not. An event that was already queued found no timers and panicked at `timers.rs:485`.

The event has to run after the constellation asks the document to unload and before it says that the document is inactive. The two messages are sent within about 40 µs, so the script thread nearly always receives them together. A frame that moves between two sites gives the best chance, because the old document's thread is then idle.

| Page | Pin | Stage 1504 | `reloadedframes` | `timerclear` |
|---|---:|---:|---:|---:|
| Frame with timers always due, moving between sites | RATE_A |
| The same with `--multiprocess` | RATE_B |
| Timer set in `pagehide`, one site, as in `unload/004.html` | RATE_C |

Each cell counts the runs that panicked. RUNS_TEXT

The last row is why it was seen in `004.html`. The pin throttles the frame before it fires `pagehide`, which delays a timer set there to one second. `navpagehide` fires `pagehide` earlier, so the timer is due as the document unloads. Kernel probes on both builds show this order.

RELOADED_TEXT

## The rest of the batch

Timers that are due together run in one loop. When a callback removed or replaced its own frame, the other `setTimeout()` and `setInterval()` callbacks of that batch still ran. `can_continue_running()` only stops the loop when the whole event loop closes. This happened every time. String timers, `AbortSignal.timeout()` and the XHR timeout already did nothing visible.

With the fix, function, string, interval, abort and XHR timers no longer run after `remove()` or `replaceWith()`. They still run after `document.open()`, and `clearTimeout()` in a callback still works. All nine cases match Chromium in both process modes.

## Other paths

- `AbortSignal.timeout()` has its own map and queue. A cleared entry left at the head of the queue would hold back every later timer, so `clear()` empties both. The end of a completion step removed the head of the queue, and now removes its own entry.
- Handles and event IDs keep counting up, so a timer set after the clear gets a new event.
- `suspend()`, `resume()` and `unschedule_callback()` already invalidate the event, so nothing changes for documents kept for history.
- Workers never call `clear()`. A closing worker stops the loop through `can_continue_running()`.
- A window that replaces its initial `about:blank` gets new timers under a new pipeline, and events for the old pipeline are ignored.

## Checks

2,841 pages ran on both builds: timers, navigation and history, frames, `document.open()`, workers, XHR, EventSource, abort, geolocation, `scheduler` and the Navigation API. Neither run had a crash. Eight pages differed. In eight more runs of each on both builds, seven varied on both and one stayed the same, so no change comes from the patch. The saved comparison leaves the seven out. The other 2,834 are identical.

Two tests are in `tests/wpt/mozilla/tests/mozilla`. `timers-cleared-in-callback.html` always fails without the fix. `timers-cleared-while-due-crash.html` depends on timing. TEST_TEXT
