# JavaScript framework coverage spike

Repository audit, 26 December 2026. No browser runs were performed. Existing
`test_libraries.py` checks passed (2 tests); those check lockfiles and registration,
not framework behavior in a browser.

## Evidence already present

`servo/libraries/steps.py` registers 43 distinct steps in 20 feature groups across
React, Vue, Svelte, Angular and jQuery. The five production apps have 189 applicable
steps; including four development variants gives 344 app-step cases. Each framework
has exact dependency versions and a lockfile.

`servo/libraries/results.json` records 278/344 patched, 262/344 unpatched and
344/344 Chromium app-step passes. This is historical evidence at experiments
`9d52e8c99d`, stage 1143, Servo `875075355c`; the current pin has 2994 stages.
The accompanying note says Linux x86-64, headless, experimental preferences and
Chromium 159. The JSON does not itself capture most of that provenance.

Existing steps cover render/update, keyed lists with identity/focus/caret checks,
form inputs and validation, events, routing/back/forward/reload, lazy modules,
async requests, portals/dialogs, transitions, custom elements and shadow styles,
layout/observers, SVG, hydration, pre-hydration input and React streamed HTML.
These should be refreshed and retained rather than recreated.

`suites.py` additionally supports jQuery's browser suite, Vue's `e2e-browser` and
Speedometer correctness/completion. The saved suite section contains failure
names, not a complete case inventory. It cannot establish a fresh denominator.
The note explicitly separates adapter limitations, common control failures,
intermittents and skipped cases. React's jsdom suite was not run and would not
establish browser coverage. Benchmark completion is separate from its score.

## First work to do

1. Re-run the existing five production apps on current unpatched/patched builds
   from the same source pin, plus Chromium with the same fixtures. Preserve the
   old result and show the new run's pin independently.
2. Save every attempted case, including successes, each repetition and the control
   result. Make missing cases and runner errors explicit; a skipped case is not a
   pass. Retain failure logs and artifacts outside temporary browser profiles.
3. Integrate historical framework evidence into the dashboard with its measured
   revision, scope and missing provenance. Replace the stale “under way” label;
   do not imply those results cover the latest patch series.
4. Add bounded lifecycle cases: repeated mount/unmount, navigation while async
   content loads, cancelled/failed requests and chunks, hydration mismatch recovery,
   state preservation after reload, and fresh-layout equivalence after mutations.
5. Add rich text selection/editing and large/empty virtualized lists. Extend real
   browser input to composition/IME and clipboard only through controlled local
   fixtures and appropriate OS tooling. Existing keyboard WebDriver checks do not
   prove those native paths.

Do not expand framework names merely to increase the count. A small app-framework
fixture (SSR routing and assets), a rich text editor, and a virtualized table/chart
can add distinct browser behavior. Select concrete dependencies only once their
unique gap is established and their versions are pinned. The current five cover
many shared DOM behaviors already.

## Suggested tiers

| Tier | Inventory | Controls and schedule |
| --- | --- | --- |
| Patch smoke | Existing render, keyed mutation, input/caret, route/reload, lazy loading, custom-element styles, geometry and hydration steps in production apps | Same pin before/after and a matching Chromium control; run when related engine paths change |
| Nightly correctness | All 344 existing app-step cases, lifecycle additions and browser-native library suites | All attempts retained; repeat successes as well as failures to estimate intermittence; default and experimental preferences separate |
| Platform/manual | Headed native input, composition/IME, clipboard, assistive technology, actual GPU drawing, repeated-session resource use | Explicit OS/device/configuration, observed result and missing cells; no claim from Linux software/headless results |

The driver currently supports Servo and Chromium only. Firefox/Safari controls,
shipping-default preferences and headed/native input require adapter work; they
are proposed coverage, not current functionality. Neither the framework runner nor
its browser suites are invoked by the checked-in GitHub workflows.

## Runner limitations affecting dashboard claims

* `run_app` repeats failures only. `--repeat 3` does not mean three complete runs.
  It retains counts and the last failure reason, not each attempt's outcome.
* A `Gone` result combines crash and hang. `stop()` deletes its temporary logs.
* Browser arguments force headless, experimental Servo preferences and software
  rendering. The suite does not represent default-shipped behavior or real GPU use.
* Output is written once after all browsers finish. An interrupted run loses its
  partial report. An empty selection can produce an empty result without a failure.
* The report contains no frozen expected inventory, source/binary digests, exact
  browser versions, date, preferences, machine, renderer, duration or artifact links.
* `tests/test_libraries.py` has only lockfile and step registration checks. Evidence
  parsing needs tests for partial/empty runs, divergent peer inventories, retries,
  crashes/timeouts and stale/missing provenance before trusting new dashboard totals.

## Evidence contract

Store a versioned run manifest with run ID/start/end, completeness, fixture revision
and lockfile digests, expected case IDs, experiments revision, source trees/patch
cutoff, browser binary digest/version, OS/architecture, renderer, headed mode,
preferences, viewport, locale, command and raw artifact links. A case ID includes
framework/version, production/development variant, feature and step.

Each attempt records browser/build, case ID, repetition, status (`pass`, `fail`,
`skip`, `timeout`, `crash`, `runner_error`), elapsed time, reason, console/errors
and artifact links. Record not-run cases against the expected inventory. Missing
peer cases are “not comparable.” An intermittent case remains intermittent even
if its final retry passes. Regressions compare identical case inventories and
configurations on the same upstream pin. Dashboard totals are case coverage, not
unique browser bugs; many app failures can share one reduced cause.

## Next run using the existing runner

After preparing matching current base/patched binaries and a Chromium/driver pair:

```sh
mkdir -p .runs/framework-refresh
node servo/libraries/build.mjs --install
python3 servo/libraries/run.py \
  --browser base=/absolute/path/to/base-servo \
  --browser patched=/absolute/path/to/patched-servo \
  --browser chromium=/absolute/path/to/chromium \
  --chromedriver /absolute/path/to/chromedriver \
  --apps react vue svelte angular jquery --jobs 1 --repeat 3 \
  --out .runs/framework-refresh/production-raw.json
```

This existing command covers 189 applicable production cases per browser and only
repeats failures. Capture a separate provenance manifest alongside its output;
do not upload it as a complete new schema until the evidence work above is done.
Omit `--apps` for all nine variants (344 cases per browser). `suites.py` source
checkout preparation and pinned tags are documented in `servo/notes/library-trial.md`.
