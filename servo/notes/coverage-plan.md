# Browser coverage plan

The dashboard coverage map includes every readiness check and a proposed next
measurement. It is a planning inventory, not an exhaustive list of browser bugs
or a combined coverage percentage. WPT pages, app steps, native workflows,
hardware checks and benchmarks have different, overlapping denominators.

`servo/coverage.json` maps every readiness group exactly once. P0 means a proposed
first testing priority; P1 means follow-up. These are not bug severity ratings.
The four additional areas are proposed dashboard coverage, not an assertion that
no related tests exist. Readiness labels remain the existing records; the map
also exposes the historical framework and WebGPU evidence they have not imported.

## Evidence for each issue

Keep issue/reduced fixture and exact suite/version/case inventory; source
revision, stage, binary identity and preferences; measured date and platform,
process mode, graphics/media backend and driver; base/patched/peer outcomes;
every attempt and pass/fail/skip/unrun/timeout/crash status; reproduction command
and raw evidence; and the next missing check. Separate automation failures from
browser failures. Do not infer missing timestamps or successful case identities.

A saved result is not a passing result, a sample is not a full suite, and an old
result is not current. Focused estimates and framework steps stay outside WPT.

## JavaScript frameworks

Reuse `servo/libraries/build.mjs`, `run.py`, `suites.py` and `steps.py`. Refresh
paired builds with pinned dependencies and a Chromium control before expanding
framework names. Preserve production/development, hydration/streaming, keyed
updates, routing/back/reload, forms, shadow DOM, lazy loading, styles and geometry.
Keep browser-native suites, jsdom and benchmark completion separate. Add async
failure/cancellation, lifecycle repetition and editor/chart correctness where
existing cases leave gaps. Save raw attempts incrementally before summarizing.

The demo reads the historical app summary at series `9d52e8c99d`, Servo
`875075355c`. Its three configured tries repeat failures, not whole passing runs.
It lacks a measured timestamp and full successful case inventory; the display
does not claim current results. Native-suite totals are not folded into app steps.

## Browser workflows

Reuse history/tab/worker/input/download fixtures. Start with local journeys for
persistent-profile restart, back/reload, worker/cache update and offline recovery,
focus/selection after mutation, native clipboard/drag/IME, download UI and actual
assistive-technology use. Absent features remain capability gaps. Compare scripted
changes to fresh layout, exercise empty/tiny/huge values and scale tolerances.
Reduce failures and compare the unpatched pin before calling them regressions.

## Platforms and reliability

Start with a common smoke inventory on available configurations, leaving
unavailable cells unrun. Extend short fresh-profile Linux headless measurements
to warm profiles, repeated navigation/tab churn, real GPU drivers, codecs,
controlled browser-to-browser calls and native accessibility. Keep shipping
defaults separate from experimental preferences.

## Continuous validation

Validate the evidence contract before connecting runners to recurring jobs.
Proposed tiers: smoke per change; broader framework/lifecycle and bounded
relayout checks nightly; hardware and full-suite runs at a stated cadence.
Preserve identical before/after inventories and inspect individual losses.
Reuse established functional security-policy/configuration checks. This demo
does not schedule jobs or run new browser measurements.

Detailed spikes: [JavaScript frameworks](coverage-spike-frameworks.md) and
[browser workflows and platforms](coverage-spike-workflows.md). These are
repository audits and trial plans; they contain no new browser measurements.
