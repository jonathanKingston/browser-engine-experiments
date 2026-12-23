# scheduler.postTask

Notes for `tasksignal` and `posttask`, which add `scheduler.postTask()`, `TaskController` and `TaskSignal` behind `dom_scheduler_enabled`. Upstream Servo had no work on this API when they were written.

## Event loop

Posted tasks do not get a new place among Servo's task queues. Each scheduler keeps its own queues and has at most one task on the event loop, on a task source that the script thread treats like any other. That task runs the best posted task, by priority and then age, across the schedulers of the fully active windows that share the event loop, and goes to the back of the queue. A flood of `user-blocking` tasks therefore gets one turn for each turn of other work.

These checks used the release build on Linux x86_64. A click or key press came from WebDriver, and the times are medians.

| Page is running | Click | Key press | Animation frames in 3 s |
|---|---:|---:|---:|
| Nothing | 16 ms | 7 ms | 357 |
| Endless `user-blocking` tasks | 24 ms | 11 ms | 358 |
| Endless `background` tasks | 25 ms | 11 ms | 357 |
| Endless `MessageChannel` messages | 404 ms | 238 ms | 28 |

Without these stages the last row takes 403 and 240 ms. No input was missed. Timers fired 568 times in 3 seconds during a flood of posted tasks and 718 times when idle.

## Matched pair

The pair compares `rtcdatachannels` and `posttask` on 1,267 pages: all of `scheduler` and `web-locks`, the IDL harness pages, and controls that include `workers`, `dom/abort` and `html/webappapis`. It ran three times. The saved comparison is the second round.

In every round `scheduler` went from no passing pages to 99 of 118: 27 window pages and 24 each in dedicated, shared and service workers. It gained 272 assertions.

No other page or assertion changed in every round. `/html/webappapis/dynamic-markup-insertion/document-write/iframe_005.html` and `/html/webappapis/user-prompts/print-during-unload.html` failed in the first round only. Both are unstable without these stages. In 24 more runs of each build the first passed 16 times with them and 18 without. The second passed 27 of 61 with them and 26 without. Servo has no `window.print()`, so that page passes only when a navigation beats the error message.

## Still failing

The other 19 pages are all in `scheduler/tentative/yield` and need `scheduler.yield()`. Chrome and Firefox pass 17 of them. A continuation must inherit the priority and signal of the task that awaited it, so the engine has to carry that state through promise jobs, which Servo does not do yet. Eight of these pages now time out or stop with an error, because the page gets past its first check and then calls `yield()`.

## Values

| Check | Result |
|---|---|
| 20,000 tasks with mixed priorities | In order, 0.16 seconds |
| 3,000 signals, 20,000 aborts | 0.23 and 0.05 seconds |
| Delay of -1, 2^53, `NaN` or `Infinity` | `TypeError` |
| Delay of 0.4 | Runs without a delay |
| Very long delay | Does not run early |

## Landing beside other stages

These stages conflict with `weblocks` in `abortsignal.rs`, where both add an import, an abort algorithm and the same `AbortSignal::remove`. Keep both additions and one copy of `remove`. A Linux build with both sets gave the same page results on all 209 `web-locks` and `scheduler` pages as the separate builds.
