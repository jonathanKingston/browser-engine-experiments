# Four Blitz crash fixes after 0020

The [127 URLs](paths.txt) cover four crashes and nearby tests for window aliases, event dispatch, cloning, stylesheets and replaced elements. The first run matched the [0020 report](../full/0020.json.gz) on every selected URL and named assertion. Eight URLs changed across the five patches. The other 119 kept identical results. No patch lost a passing URL or assertion.

| Cumulative stage | Passed | Failed | Timed out | Skipped | Crashed |
|---|---:|---:|---:|---:|---:|
| 0020 with the Stylo counter patch | 17 | 98 | 7 | 1 | 4 |
| [Canvas fallback](../../patches/crashes/0001-canvas-fallback.patch) | 18 | 98 | 7 | 1 | 3 |
| [Cloned stylesheets](../../patches/crashes/0002-cloned-stylesheet.patch) | 18 | 99 | 7 | 1 | 2 |
| [WindowProxy](../../patches/crashes/0003-window-extensibility.patch) | 20 | 98 | 7 | 1 | 1 |
| [Event dispatch](../../patches/crashes/0004-event-target-layout.patch) | 20 | 99 | 7 | 1 | 0 |
| [Lazy images](../../patches/crashes/0005-lazy-images.patch) | 24 | 95 | 7 | 1 | 0 |

In `remove-element-and-scroll.html`, the test removes a lazy image below the viewport before scrolling. The event patch stops the crash and exposes the failing assertion that the image must never load. Deferring the request makes that test pass, along with `move-element-and-scroll.html`, `image-loading-lazy-relevant-mutations.html` and `update-the-image-data/src-then-lazy-load.html`. The table covers only the focused replay. The full WPT scores are unchanged.

Both scroll tests reference a `common.js` file missing from the pinned WPT revision. The runner logs a warning at every stage. Each test defines its assertion inline and reports one pass after the fixes.

As a separate check, we ran the other 0020 URLs under `html/semantics/embedded-content/the-img-element/` containing `lazy` or `loading-` before and after each of the two image fixes. All 46 kept the same URL and assertion results, with 11 passes, 22 failures and 13 timeouts.

## What the patches cover

- **Canvas fallback.** With `display: table`, laying out fallback children replaced the canvas data with a table. Keeping the canvas as a replaced box makes the rendered test and reference identical byte for byte. Drop the patch when upstream skips fallback layout in all four display cases.
- **Cloned stylesheets.** Moving a cloned style out of a template fragment removed the original node’s stylesheet from Stylo. The clone now gets its own sheet on insertion. All four scroll-timeline cases run but fail with `ReferenceError: target is not defined`. Drop the patch when cloning no longer copies the original sheet’s registration.
- **WindowProxy.** Making the window non-extensible prevented event dispatch from defining `window.event`. The Boa proxy refuses that operation. Both assertions pass. `Object.preventExtensions(window)` throws a `TypeError` and `Reflect.preventExtensions(window)` returns false. The earlier proxy still let scripts replace its prototype. The standard [Window prototype test](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/js/behaviours/SetPrototypeOf-window.html) then aborted the full run during property lookup. Install the Window prototype before wrapping the object and accept only the existing prototype. All four assertions in that control stay green throughout the series. The same-origin WindowProxy test now passes too. Drop the hook when the host handles both operations directly.
- **Event dispatch.** A late load event on a detached image looked up a layout ancestor that no longer existed. Only subdocument and custom widget forwarding need target coordinates. Drop this patch when upstream can dispatch events on detached elements without walking stale layout parents.
- **Lazy images.** Defer requests, including cache hits, until layout places the image within one viewport of the visible area. Removing the node clears the pending request. Switching to eager loading resumes it. The viewport check does not account for every ancestor clip. Drop this patch when upstream handles these lazy image cases directly.

## Reproduce

Run `python3 scripts/replay_crashes.py --out .runs/crashes` from the repository root with a fresh output directory. The script uses the [0020 checkout helper](../../../scripts/replay_interop.py), Vello CPU and eight Rayon threads. It needs the repository history for the original table patches and a complete checkout of the pinned WPT revision. It runs only the listed URLs before and after each patch.

[Stage trees and result digests](stages.csv) verify each build and its outcomes, including repeated subtest names. [Changes by patch](changes.csv) list each changed URL and assertion. Instance zero marks the URL. A blank starting status means the crash prevented that assertion from reporting.
