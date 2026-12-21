# Loading inline frames

Blitz already parses and lays out `srcdoc`. A page waiting for the frame's load event can keep displaying its initial state. That includes [a table that reveals a column in its load handler](https://wpt.live/css/css-display/invisibility/visibility-collapse-invalidation-001.html). A passing first frame can hide a missing invalidation.

## What changed

1. Queue one user-agent load event when an inline document has resolved its critical resources, images and child frames. Use the existing subdocument pass and bounded event queue. Detaching or navigating cancels stale loads. This exposes no document or window handles and leaves network navigation policy in place.
2. Defer lazy frames through the image loader's existing visibility check. Store the element ID and read the current source when resuming. Changing or removing the loading attribute can resume the request without another layout pass.

The [two patches](../../../patches/frames/) can go away as the pinned engine implements the corresponding inline completion and lazy navigation. Retest detach, navigation and attribute changes together with eager and lazy images before removing them.

## Full run

On 68,026 URLs Blitz gained one pass and lost no passing URL or assertion. There were 3,138 timeouts, down by 418. Of the URLs that previously timed out, 417 now fail and one passes. The number of skips stayed at 2,115 and there were no crashes.

Ten other URLs outside the focused selection changed at least one result. A separate replay before and after both patches reproduced the full-run statuses. Seven more pages completed with failures. The named-window test gained the “Ghost name” assertion. In `editing/run/undo-redo.html` the first paragraph insertion now fails and the second times out. The URL still times out. Fourteen additional assertions reported failures.

## Verification

On the same [2,762 URLs](../focus/fload.txt.gz) before and after each step, inline loads changed 411 timeouts to assertion failures. The lazy step fixed the [case-insensitive loading test](https://wpt.live/html/semantics/embedded-content/the-iframe-element/iframe-loading-lazy-case-insensitive.html). The group went from 1,111 to 1,112 passes and from 607 to 196 timeouts. No passing URL or assertion regressed.

An earlier trial dispatched every queued event before window load. That stalled the full run in the editing controls. The two patches here leave script event dispatch unchanged. The selection now covers the editing crash tests.

The 410 newly reported failures include 408 referrer-policy variants and two CSS tests. Frame handlers can now run and encounter further missing features such as access to a child window. No credit is given for completing a failing test.

See [per-step counts and digests](stages.csv), [changed results](changes.csv) and [full runs](../progress.md). Use the [coverage caches](../../coverage/README.md) and a fresh output directory.

```sh
python3 scripts/replay_parity.py --out .runs/frames --through inlineframes --focused --full
```
