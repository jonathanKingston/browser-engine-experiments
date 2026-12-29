# SVG text paint evidence

Read [the experiment note](../../notes/svg-text-paint.md) for conclusions and limits. Stage: `svgtextpaint`, after `paintonlystyles`.

- `timings/`: paired samples, raw engine logs, screenshot hashes and separate aggregate tables. Smoke and repeats are not pooled with main suites.
- `builds/`: exact source/build records and final test-only binary equivalence.
- `focused/`: original/canonical-label WPT reports, deltas and provenance; outcomes are unchanged.
- `gallery/`, `font/`: mutation/fresh/baseline comparisons and font checks. Full gallery PNGs remain local; hashes are retained.
- `pixels/`: minimized existing overlap rounding differences.
- `modes/`: 404-page checks, original clipboard failure, repeats and full serialized tabs.
- `validation/`: rooting, borrow, replay, formatting and crate checks; diagnostic attempts remain distinguished.
- `tools/`: exact task-specific orchestration for provenance. Original private paths are not portable defaults; use the [portable benchmark](../../bench/svg-labels/README.md) and canonical repository build/WPT commands for new runs.

No binaries, dependency caches or full checkouts are committed. Absolute paths describe the original run. Test durations are not browser performance measurements.
