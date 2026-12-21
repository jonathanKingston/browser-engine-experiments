# Three Blitz crash fixes after 0020

The [126 URLs](paths.txt) cover the three affected directories and nearby tests for window aliases, event dispatch, cloning, stylesheets and replaced elements. The first run matched the [0020 report](../full/0020.json.gz) on every selected URL and named assertion. Each patch changed one crashing URL. The other 123 results stayed identical.

| Cumulative stage | Passed | Failed | Timed out | Skipped | Crashed |
|---|---:|---:|---:|---:|---:|
| 0020 with the Stylo counter patch | 16 | 98 | 7 | 1 | 4 |
| [Canvas fallback](../../patches/crashes/0001-canvas-fallback.patch) | 17 | 98 | 7 | 1 | 3 |
| [Cloned stylesheets](../../patches/crashes/0002-cloned-stylesheet.patch) | 17 | 99 | 7 | 1 | 2 |
| [WindowProxy](../../patches/crashes/0003-window-extensibility.patch) | 18 | 99 | 7 | 1 | 1 |

The remaining crash, `html/semantics/embedded-content/the-img-element/remove-element-and-scroll.html`, was present at 0020. The table covers only the focused replay. The full WPT scores are unchanged.

## What the patches cover

- **Canvas fallback.** With `display: table`, laying out fallback children replaced the canvas data with a table. Keeping the canvas as a replaced box makes the rendered test and reference identical byte for byte. Drop the patch when upstream skips fallback layout in all four display cases.
- **Cloned stylesheets.** Moving a cloned style out of a template fragment removed the original node’s stylesheet from Stylo. The clone now gets its own sheet on insertion. All four scroll-timeline cases run but fail with `ReferenceError: target is not defined`. Drop the patch when cloning no longer copies the original sheet’s registration.
- **WindowProxy.** Making the window non-extensible prevented event dispatch from defining `window.event`. The Boa proxy refuses that operation. Both assertions pass. `Object.preventExtensions(window)` throws a `TypeError` and `Reflect.preventExtensions(window)` returns false. Drop the hook when the host provides that behavior directly.

## Reproduce

Run `python3 scripts/replay_crashes.py --out .runs/crashes` from the repository root with a fresh output directory. The script uses the [0020 checkout helper](../../../scripts/replay_interop.py), Vello CPU and eight Rayon threads. It needs the repository history for the original table patches and a complete checkout of the pinned WPT revision. It runs only the listed URLs before and after each patch.

[Stage trees and result digests](stages.csv) verify each build and its outcomes, including repeated subtest names. [Changes by patch](changes.csv) list each changed URL and assertion. Instance zero marks the URL. A blank starting status means the crash prevented that assertion from reporting.
