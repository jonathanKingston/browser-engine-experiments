# CSP for adopted event handlers

`cspadoption` is a pending security fix that closes the deferred-handler, getter and forwarding gaps. This page preserves the original standalone design and measurements on `unchangedtransitions`; the current integration and its remaining gates are recorded in [security-fixes.md](security-fixes.md). The active finding stays open until the integrated source and matching validation are complete.

An inert document has no applicable global CSP at attribute assignment. `cspdetails` correctly stopped borrowing its creator's policy, but left those handlers unchecked when adoption later made them executable. This patch records that skipped check on the raw handler. Immediately before compilation, it applies the current document's policy using the existing `ScriptAttribute` matcher and violation reporter. A denied handler becomes null; an allowed or report-only handler becomes a cached callback. Repeated reads and activations therefore do not repeat the same check or report.

The [HTML current-value algorithm](https://html.spec.whatwg.org/multipage/webappapis.html#getting-the-current-value-of-the-event-handler) returns null in a scripting-disabled document without clearing the raw handler. The implementation now preserves that value, including across repeated inert getter reads and attempted activations. It moves the value between rooted storage locations instead of cloning its source. Actual CSP rejection and compilation errors still clear it. Already compiled callbacks and IDL-assigned functions retain their existing behavior.

The sole raw-handler creation path is `Element::update_event_handler_attribute`. It now passes the originating element to the policy check even when a body or frameset attribute forwards to `Window`. This follows [HTML's synchronization algorithm](https://html.spec.whatwg.org/multipage/webappapis.html#synchronize-event-handlers), which checks the element rather than the handler target. Forwarded attributes assigned while their document has no browsing context remain ignored. Removal, replacement, cloning, imports and parser-created attributes continue through the existing attribute machinery. Adoption changes the owner document without reinstalling every handler.

HTML specifies the assignment-time CSP check, but does not specify this additional deferred compilation check. As required by `AGENTS.md`, `compat_csp_adopted_handler_policy_enabled` controls that deliberate difference and is enabled by default. Turning it off leaves deferred handlers unchecked; it does not undo raw-handler retention or the assignment-time checks for forwarded attributes. The difference is also listed in [specification-differences.md](specification-differences.md). This patch does not add rechecks for already compiled handlers moving between active documents, or revive handlers previously rejected by CSP.

Nonce and hash authorization use the existing CSP matcher. A nonce alone cannot authorize an event-handler attribute, and an attribute hash needs `'unsafe-hashes'`, as described by [CSP's element/source-list matching algorithm](https://www.w3.org/TR/CSP3/#match-element-to-source-list). The patch does not change source locations or violation samples; the separate reporting repair owns the known line-number failures.

The integrated `csphandlerpositions` stage changes the helper's source-line parameter to `Option<u32>`. Both `ScriptAttribute` checks pass `None`: the hardcoded handler compilation line is not an attribute source location. The compilation line and authorization timing remain unchanged.

The patch should shrink or disappear when upstream supplies equivalent checks and raw-handler lifetime behavior. A replacement must pass the same adoption, policy, mutation, forwarding and reporting tests, including the preference-off control. Browser implementations differ on adoption-time reporting, callback recompilation and attribute resurrection, so the reference-browser results are recorded as observations rather than used as the oracle for every assertion.

The [original-pin probe](../results/cspadoption/unpatched-probe.json) distinguishes attribution. That binary already loses raw handlers after an inert getter and bypasses CSP for active body's forwarded handler. It does not install the tested frameset handler even under the allowing policy. The reviewed main binary forwards both, but skips their checks. For the four inert creation paths, the original pin blocks against the creator's global policy too early, whereas main skips the check and then executes after adoption. Thus the inert-adoption bypass is attributed to the series; the getter and body forwarding defects are additional coverage gaps, not newly attributed regressions. [Each changed assertion](../results/cspadoption/unpatched-to-baseline.json) is retained; those totals are not a security or support score.

## Validation

The before Servo tree is `56ea2576f83b542ecae75f4b8aab4e14d5bffbc4`; the candidate is `ae21b4a85a16ddf7d2ebf8e5c18814efd07d5185`. The other 25 source trees are identical. [Historical standalone metadata](../results/security-integration/historical-author-packets/cspadoption/stage.json) records every tree, and [validation.json](../results/cspadoption/validation.json) ties the pending patch and binary hashes to the results.

| Check | Before | Candidate |
|---|---:|---:|
| Exact-source release build | Pass | Pass |
| Crown rooting check | Pass, reused exact-tree record | Pass |
| Custom assertions, 27 cases under six policies | 662 / 972 | 972 / 972 |
| Focused WPT pages fully passing | 46 / 50 | 46 / 50 |
| Focused WPT subtests passing | 1,105 / 1,109 | 1,105 / 1,109 |

The [custom pair](../results/cspadoption/probe-comparison.json) has 310 improved assertions, no regressions and no remaining failures. The fixture covers first use and scripted mutation, empty and one-character sources, a 128 KiB comment, all four inert creation paths, active imports and assignment, getters, removal, replacement, moves, body/frameset forwarding, IDL callbacks and report timing. Every policy completes all 27 cases. The [preference-off run](../results/cspadoption/preference-disabled-probe.json) also passes 972/972 under its explicitly different expectations; [60 preservation-control cases](../results/cspadoption/preference-control.json) have identical actual outcomes with the preference on and off. The original-pin and Firefox 162 results remain separate attribution and interoperability observations.

The [WPT pair](../results/cspadoption/wpt-comparison.json) changes no individual status. All 50 harness pages complete normally. Two existing failures expect CSP `lineNumber` zero but receive one; the reporting patch owns those. `compile-event-handler-settings-objects.html` observes the parent frame's incumbent settings object instead of the iframe's, and `event-handler-idl-attribute-realm.window.html` reports a compilation error at the wrong global. Both failures predate this patch; the original-pin run fails the realm assertion and times out on the incumbent-settings assertion. The saved [historical focused pair](../results/security-integration/historical-author-packets/cspadoption/focused.json.gz) uses the repository's encoder, pinned inventory and digest checks. Native before, candidate and original-pin WPT reports are retained compressed under `results/cspadoption`.

Both builds use Rust 1.99.1, dummy media, RTC and the same release profile. The custom pair uses this task's fresh baseline binary. The WPT baseline and baseline crown reuse the earlier exact-source validation, with matching trees, features and profile; their identities are recorded separately in [WPT provenance](../results/cspadoption/wpt-selection.json) and [evidence origins](../results/cspadoption/evidence-origins.json). Builds use a private source/cache workspace and the shared build advisory lock. The final WPT run holds the shared WPT lock through its owned-process cleanup. An initial launch using Python without `mozprocess` stopped before any tests and is excluded from engine evidence.

The repository's [borrow scan](../results/cspadoption/borrow-scan.json) reports the same 12 guards before and after, with none introduced by this patch. The new restoration assignment calls no GC-capable operation while holding its mutable borrow; crown passes without adding a lint exception.

Reproduce the custom pair and preference control with the commands in the [fixture README](../bench/cspadoption/README.md). The frozen [50 WPT URLs](../bench/cspadoption/wpt-urls.txt) use the pinned `h2flow` harness, two workers, single-process Servo, the exact tree's WPT preferences and empty expectation metadata. Use the normal [park/land workflow](../README.md#park-and-land-stages) in an isolated checkout to build both stage names. Application and formatting can be checked without landing:

```sh
RUSTUP_TOOLCHAIN=1.99.1 python3 scripts/land_servo.py --check --out .runs/servo cspadoption
python3 scripts/land_servo.py --lint --out .runs/servo cspadoption
```

These are bounded security regression and focused conformance checks. They make no full-browser security, full-WPT or performance claim. The active finding `review-20261226-1` remains open because the validated fix is still pending.
