# Browser workflow, platform and reliability spike

Read-only audit of `c82ea399bd06e7149a651b44f07bbc2883e93da1`, 26 December 2026. No browser was launched, no new result was measured, and no tracked source was changed. This is a fixture and evidence plan, not a claim of complete coverage.

## What already exists

| Area | Existing evidence or harness | Limit that needs its own dashboard cell |
|---|---|---|
| Navigation, workers, storage | Full/focused WPT; `servo/bench/webdriver-tabs.py`; `scripts/servo_modes.py`; service-worker notes | Isolated pages and fresh profiles do not establish a whole app's offline/update/restart behavior. Known ordering effects in `service-worker-combined.md` demonstrate why both isolated and sequential trials matter. |
| Input, editing and drag | `servo/notes/library-trial.md`, `drag-and-drop.md`, `webdriver-input-sources.md` | WPT and WebDriver actions are real evidence, but do not establish native IME, OS clipboard, touch/pen, external file dragging, or assistive-technology behavior. |
| Downloads | `servo/notes/downloads.md` has WPT controls and local transfer checks | The note explicitly says no automated download-bar coverage and Windows/macOS behavior untested. Do not list the whole feature as entirely untested. |
| Screen readers | `scripts/servo_screenreader.py`, `servo/results/screenreader.json`, ten pages | Linux AT-SPI tree checks: historical tree-on result 36/155, shipping default 0/155. Nobody listened to Orca, and macOS/Windows were not tried. WPT `aamtest` is excluded from inventory and blocked by missing document URL exposure. |
| Graphics | `scripts/servo_extra.py`, saved WebGL and WebGPU tables | WebGPU already has a saved 282-variant sample, 199 passing in patched Servo versus 264 in Chromium; it is not merely planned. Driver differs between Servo lavapipe and Chromium SwiftShader. No real GPU. WebGL deqp control is weak on software rendering and stays separate. |
| Media | Media notes, backend comparisons, WebRTC component CI and focused pages | API/fake-device checks do not establish actual camera/microphone operation, echo cancellation, device loss, permission UI, or real cross-browser calls. Linux and some macOS evidence exists; do not claim all macOS coverage is missing. |
| Memory and startup | `scripts/servo_footprint.py`, `servo/notes/memory-start-up-and-size.md` | Linux `/proc`, fresh headless profiles, load plus five-second settle, software graphics. No warm-profile startup or longer repeated-session trend. |
| Mutation and relayout | `scripts/servo_fuzz.py --relayout`, saved reduced pages and historical fuzz runs | Strong targeted evidence exists; no recurring workflow invoking this runner was found. A static total of generated pages is not current-series or continuous coverage. |
| Whole-suite cadence | `.github/workflows/servo-full.yml` weekly matched WPT and repeated losses | Workflow explicitly does not save into `servo/results`; losses do not fail the workflow. Dashboard must distinguish CI artifact availability from imported saved data. |
| Real sites cadence | `.github/workflows/servo-sites.yml` | Manual/label-triggered; recordings not kept, report artifact retention seven days. No periodic long-lived user journeys. |
| macOS | Acid3 integration lane plus local historical runs and WebRTC notes | Specialized evidence exists, not a broad current configuration matrix. Dedicated lane has coordination constraints; no build or dispatch is part of this spike. |

## Smallest useful next trial

Use controlled local fixtures. Start with one matched before/after Linux pair and a Chromium control, with the same fixture revision and exact selection. Record three attempts of every selected case, including passes, before interpreting intermittent differences. This is a proposed trial, not an existing command.

1. **Navigation lifecycle:** render state, navigate to another page, back/forward, same-document state, reload, then back again. Assert state, event sequence, focus and scroll independently. Keep browser-session restart as a separate shell capability case; missing session restore is not a pass or runner failure.
2. **Persistent profile and offline:** store a small localStorage value and IndexedDB record, cleanly stop, restart with that profile, and read them. Separately install/activate a worker, cache a local route, stop the local server, navigate offline, restore the server, install an update, and verify old/new controlled clients. Test unregister and cleanup before the next case. Do not infer persistence from an in-process read.
3. **Input and dynamic layout:** reuse the library form fixture and drag controls; exercise keyboard commit/cancel, selection, focus restoration after a dialog, then script insertion/removal and resize. Compare resulting geometry with a newly constructed page. Include empty text, one-pixel geometry and a bounded large value; scale geometry tolerances with input. Native IME/clipboard needs a separate headed platform lane.
4. **Download lifecycle:** local small file plus a throttled transfer; click, observe progress, cancel, assert incomplete file removal, navigate away during another transfer and verify exact downloaded bytes. Reuse existing transfer checks. Add bar interactions only in a headed lane. Restart/resume expectations must acknowledge resume is not implemented.
5. **Repeated session:** repeat mount/update/unmount, open/close secondary tab and worker creation/termination for a fixed 100 cycles in the same browser. Save process count, handles where available, settled memory and functionality at checkpoints. Compare trends across matched builds; never declare a leak from one higher peak or force a universal byte threshold.

Keep these five fixture families small enough to diagnose each failure. Add them in sequence, starting with navigation and persistent-profile behavior. They fill dimensions that the current results cannot establish without duplicating full WPT.

## Independent platform lane

The matrix should expose cells rather than multiply a single percentage:

- Linux, macOS and Windows; exact version and architecture.
- Shipping defaults and explicit experimental preferences; each preference vector is named.
- Headed and headless; single/multiprocess; backend selections.
- Software renderer and real GPU/driver; device identity and codec availability.
- Fresh and reused profile; isolated test and sequential session.

First headed run: keyboard focus + one native IME composition/commit/cancel task, OS clipboard round trip, download cancellation, and a screen-reader task that navigates headings then fills a labelled form and hears a live update. Save platform interface assertions separately from human-observed speech outcomes. A missing hardware/AT setup is **blocked/not run**, never a fail or pass. Keep camera/mic and WebRTC tests in an explicit device lane with controlled fixtures and visible normal permission handling.

Run the current WebGPU sample on a real supported GPU before adding suite volume. Log extension availability and assertion counts to distinguish meaningful passes from pages that skip themselves. Keep deqp separate until the control reliably finishes.

## Reuse available commands

With existing binaries, the following runners already support reproducible targeted checks; `BEFORE` and `AFTER` are binary paths chosen by the coordinator, not guessed stages:

```sh
python3 servo/bench/webdriver-tabs.py BEFORE --repeat 3 --out .runs/tabs-before.json
python3 servo/bench/webdriver-tabs.py AFTER --repeat 3 --out .runs/tabs-after.json
python3 scripts/servo_fuzz.py --binary BEFORE --out .runs/relayout-before --start 0 --count 20 --relayout
python3 scripts/servo_fuzz.py --binary AFTER --out .runs/relayout-after --start 0 --count 20 --relayout
```

These commands are not executed here. Preserve identical seeds/selections and inspect individual losses, including cases that still fail overall. The fuzzer covers layout correctness only in this proposal.

## Evidence contract for the dashboard

Every run should retain:

- Suite and fixture revision; explicit case inventory/hash and selection reason; expected, attempted, completed and missing case counts.
- Timestamp, source commit and all component trees, patch cutoff, binary hash, runner revision and suite lock/hash.
- OS/architecture, hardware/driver, browser version, mode, backend, effective preferences, headed/headless and profile lifecycle.
- Per-case and per-attempt status: pass, assertion fail, crash, timeout, harness error, skip, blocked or not run; assertion counts, skip reason, expected-failure reason and duration.
- Matched baseline and control identities, raw logs/screenshots/traces/artifact hashes and retention/permanent evidence link.
- Isolated versus sequential order and seed; mutation versus fresh-copy outcome; exact repetitions.
- Known limitation, next missing test, owner/work thread, execution cadence and last attempted/result date.

Display **evidence state**, **behavior outcome**, **scope**, and **freshness** separately. A measured failure is evidence, not readiness. Do not give an overall “all browser issues covered” percentage: these suites overlap, measure different things and cannot enumerate every bug. Show required dimensions and known gaps instead.

## Priority order

1. Import historical frameworks and WebGPU honestly, and expose their pins and limitations.
2. Persist CI evidence and selection identity so regular runs can reach the dashboard.
3. Add the navigation/profile/offline fixture and a small recurring relayout selection.
4. Add headed input/accessibility and download UI checks on one platform, then expand the platform matrix.
5. Run real GPU and device lanes, and add repeated-session resource trends.

Printing/PDF, password manager, autofill/extensions and release updating should remain distinct product capabilities with their known implementation status. Do not invent test passes for unavailable capabilities or count their absence as a failure of a test harness.
