# CSP handler reporting positions

The standalone `csphandlerpositions` candidate fixes the two parsed-handler line-number failures. Both were already present on the original upstream pin; this is reporting conformance, not a newly introduced security finding. The [prior controls](original-pin-controls.json) retain their original-pin result of line three, versus line one on the reviewed main tree.

The [standalone patch snapshot](../../bench/security-review/drafts/csp-handler-positions-validated.patch) makes the fallback line optional. Handler compilation's default line is not a known attribute location, so handler reporting passes `None`. Known scripted callers still take precedence, and script/style callers preserve their existing fallback lines. Authorization, nonce/hash matching, event targets, compilation lines and reporting timing are unchanged.

## Verified pair

The repository base is `c82ea399bd06e7149a651b44f07bbc2883e93da1`, stage 2994 `unchangedtransitions`. This pair does not include the separate adoption fix or later integration work on newer main.

| Variant | Servo tree | Binary SHA-256 |
|---|---|---|
| Reviewed baseline | `56ea2576f83b542ecae75f4b8aab4e14d5bffbc4` | `1dc14befb33719a43fcc3f8d8fb4b98c635dd1fcb8c650657b9aa65bb42dc20c` |
| Standalone candidate | `543912046a3417b03cb66b23a8838466b8f8c4ad` | `c1ef185ae801378b94532f8f899a6d0b56637ec6957ee27eafca614761331475` |

Patch SHA-256: `3b1da718f30595b229d00c7e60667ea8cc12a65ded0d3b6095ad82b929bbc01c`.

[Build records](candidate-build.json) and [baseline provenance](baseline-build.json) identify all 26 source trees, Rust 1.99.1, dummy media/RTC, build flags and postchecks. The new full engine build passed, with all source postchecks passing. It used isolated source, target and dependency caches. [Clean replay](clean-replay.json) reproduces the candidate tree with whitespace errors rejected; [resources](resources-validation.json) match the baseline byte for byte. The changed lines also survive the same formatter applied to both source variants; unrelated existing formatting was preserved.

## Tests

The same 28 pages from WPT revision `c154e12b61df783fb65da501f1b414c4a35db3bb` ran with empty expectations, two workers, single-process Servo and the same stage preferences. All 28 pages completed with harness status `OK` on both binaries. Page completion is separate from passing all subtests.

| Measurement | Baseline | Candidate |
|---|---:|---:|
| WPT passing subtests | 435 / 441 | 437 / 441 |
| WPT failing subtests | 6 | 4 |
| Fully passing WPT URLs | 22 / 28 | 24 / 28 |
| Handler-position probe assertions | 270 / 274 | 274 / 274 |
| ReportingObserver probe assertions | 86 / 96 | 96 / 96 |

Only these two named WPT subtests change status, both from `FAIL` to `PASS`:

- `targeting-for-inline-handler-in-markup.html`
- `targeting-for-inline-handler-in-markup-then-disconnected.html`

No page or subtest regresses. [Every subtest](subtests.json), [page outcomes](pages.json), unchanged official reports and lossless compressed runner/raw logs are retained. The official reports retain the runner's common `unchangedtransitions` label; verified build records and hashes identify the candidate. Only the derived pending comparison uses the `csphandlerpositions` stage label.

The [functional probe](../../bench/csp-handler-positions/README.md) covers parser handlers on different lines; external-script setters, `innerHTML`, `insertAdjacentHTML` and `document.write`; replacement/removal; repeated clicks; empty, tiny, multiline and 8 KiB sources; and function assignment. Enforcing and HTTP report-only policies use fresh browsers. Both sides use identical saved fixtures. Known locations remain identical after normalizing only the ephemeral loopback authority; [case comparisons](probe-case-comparison.json) retain every observed-field change.

The separate [ReportingObserver probe](../../bench/csp-handler-positions/REPORTING-OBSERVER.md) checks the report-to body and matching DOM event. Unknown parser metadata becomes null in the observer body, while known external-script locations remain intact. It does not claim endpoint delivery.

| Unknown parser position surface | Baseline | Candidate |
|---|---|---|
| DOM event | Document URL, line 1, column 1 | Document URL, line 0, column 0 |
| Legacy report-uri body | Document URL, line 1, column 1 | Document URL, line 0, column 0 |
| ReportingObserver body | Document URL, line 1, column 1 | Null source file, line and column |

Legacy report-uri counts stay at 12 per policy on each binary; both parser reports now carry 0/0. The probe JSON retains raw reports and all assertions. The repository's pending/results tooling suite also passed all 24 tests, and the resulting pending comparison loads through the normal metadata/inventory checks.

## Retained failures and integration

Four WPT failures remain unchanged and outside this patch:

- `blockeduri-inline.html`: parser-script column is one rather than nine. Correct parser columns need separate source-position plumbing.
- `linenumber.tentative.html`: a later JavaScript-navigation task has lost the initiating script's location, yielding zero rather than 18. This uses a different CSP entry point.
- `source-file-data-scheme.html` and `source-file-blob-scheme.html`: event source URLs are not stripped to their schemes. The existing pending `cspsourcefile` patch addresses that path and applies textually to this candidate; its results are not included here.

The separate inert-handler/adoption fix needs `None` at every `ScriptAttribute` check when composed with this API, including its deferred/adopted path. Preserve handler compilation lines. [Saved-draft applicability](inert-composition-check.json) is only a textual check against the review draft; newer-main composition and combined runtime validation belong to the integration task.

This is an unlanded pending patch. Its measured two-URL gain can appear as pending conformance work; it must not replace active WPT totals, close the adoption security finding, or add a new security finding. No shared security dashboard or historical review records were changed.

The first WPT attempt was blocked by the execution sandbox; a later attempt collided with existing standard-port WPT servers. Both were excluded. Retained setup-attempt files and the complete collided run are under `.runs/csp-lines/wpt/`; the valid pair was rerun with the shared WPT lock. A source-derived column expectation was corrected before the final identical functional fixtures were run on both binaries. The initial build stopped before compilation on a dependency-cache permission error; the successful build used private caches. These are harness/setup attempts, not engine regressions.

These focused, single-process runs are not a complete CSP suite, an ASan/TSan result or a combined-fix validation. Re-run the saved URL list and both probe commands against the exact intended integration binaries before promotion.
