# Three Blitz crashes after the scroll and image fixes

**All three crashes stopped.** Two URLs now pass. The scroll-timeline test reports four failures. The other 123 URLs kept their exact statuses and named assertion results, including all seven [previous gains](../recovery/README.md).

| Stage | Passed | Failed | Timed out | Skipped | Crashed | Passing checks |
|---|---:|---:|---:|---:|---:|---:|
| [Recovered baseline](../recovered.json.gz) | 23 | 93 | 6 | 1 | 3 | 149 / 869 |
| [Canvas fallback](../../../patches/crashes/0001-canvas-fallback.patch) | 24 | 93 | 6 | 1 | 2 | 150 / 869 |
| [Cloned stylesheets](../../../patches/crashes/0002-cloned-stylesheet.patch) | 24 | 94 | 6 | 1 | 1 | 150 / 872 |
| [WindowProxy](../../../patches/crashes/0003-window-extensibility.patch) | 25 | 94 | 6 | 1 | 0 | 152 / 873 |

The [126 URLs](paths.txt) include the three test directories, nearby DOM, CSSOM and HTML tests, and the seven recovered URLs. The same six timeouts and one skip remain. The number of checks grew because two previously crashing files now report named assertions. The [full burndown](../../../../README.md#wpt-burndown) still reflects the last full run.

## What changed

- **Canvas fallback** — With `display: table`, constructing the fallback children of a canvas replaced its canvas data with a table. Keeping the canvas as a replaced box makes the test image match the reference byte for byte. Retire this patch when upstream keeps fallback children out of canvas layout for all four display cases.
- **Cloned stylesheets** — Removing a cloned style from a template fragment unregistered the original node’s sheet. The clone now gets its own sheet on insertion. All four cases in `play-state-unresolved-timeline.tentative.html` reach JavaScript and fail with `ReferenceError: target is not defined`. Blitz does not expose the newly inserted element as a named global in time for the script. Retire this patch when upstream ties stylesheet registration to the owning node.
- **WindowProxy** — Making the window non-extensible prevented event dispatch from defining `window.event`. Boa’s proxy trap now refuses the operation. Both assertions pass. `Object.preventExtensions(window)` throws a `TypeError` and `Reflect.preventExtensions(window)` returns false. Retire the hook when the engine provides that behavior directly.

## Reproduce

Run `python3 scripts/replay_recovery.py --crashes`. The script applies the [previous series](../recovery/stages.csv) to a clean checkout and verifies the starting tree. It runs the same selection with Vello CPU and eight Rayon threads before and after each new patch. The starting outcomes matched the full report individually. The 191 Rust tests for `blitz-dom` and `blitz-vibey-script` also passed at all four stages.

[Stage totals and Git trees](stages.csv) · [Changed URLs and assertions by patch](replay.csv) · [Final focused report](fixed.json.gz)
