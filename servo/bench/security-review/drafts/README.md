# Security review patch snapshots

These copies are review artifacts, outside the active and pending series. Their source
trees, application results and validation limits are recorded in
[the review](../../../notes/security-review.md) and
[structured findings](../../../results/security-review.json).

The first three snapshots belong to the original audit. Later acceptance tests
and replacement candidates are listed separately below.

| Draft | Scope | Evidence at the original audit |
|---|---|---|
| [CSP handlers](csp-inert-handler.patch) | Complete the deferred policy check before an inert handler compiles | Exact-source build and rooting check pass; paired probes improve 47/60 to 60/60 |
| [Balancing work](servo-balance-work.patch) | Bound work for paragraphs with more than 1,024 measured segments | Exact-source build; paired component assertions, 8 relayout cases and 16 frozen fuzz cases |
| [Counter bytes](blitz-counter-bytes.patch) | Bound counter representation bytes before symbol expansion | Applies to composed Blitz followup tree; paired component assertions and full-source typechecks |

The [archived remote-close candidate](remote-close-historical.patch) preserves
the exact bytes used by the original paired test. Newer main contains that change;
its authorization and lifecycle follow-ups still require integrated validation.
The original audit did not produce a shared-message lifetime candidate.

| Follow-up snapshot | Verified scope and remaining work |
|---|---|
| [CSP adoption](csp-adoption-validated.patch) | Standalone build/Crown pass; 662/972 to 972/972 assertions; 50 WPT pages complete with unchanged 1105/1109 passing subtests. Newer-main integration is pending. |
| [Signed-width balancing](balancework-signed-widths.patch) | Standalone build passes; 31 layout and 16 relayout cases pass with unchanged WPT outcomes. Corrects the original draft's three hanging-indent quality failures. Newer-main integration pending. |
| [Current Blitz counter bytes](blitz-counter-bytes-current.patch) | Standalone native tests improve 11/26 to 26/26; all 727 WPT outcomes unchanged, including 378 failing pages. Integration pending. |
| [CSP reporting positions](csp-handler-positions-validated.patch) | Separate conformance follow-up: standalone build passes, WPT 435/441 to 437/441, functional 274/274 and observer 96/96. Newer-main composition pending. |

Keep findings open until the fix is in the active series and matching engine
builds pass the same regression tests before and after each patch. Application and component checks are insufficient
for promotion. Check individual failures, dynamic relayout, tiny/empty/huge
inputs, and any specification departure and its disabling preference.

Bounded component checks, from the repository root:

```sh
CARGO_TARGET_DIR=.runs/security-review-2026-12-26/balance-target cargo +1.99.1 run --locked --offline --release --manifest-path servo/bench/security-review/balance-component/Cargo.toml
rustc +1.99.1 --edition 2024 -O servo/bench/security-review/counter-check.rs -o .runs/security-review-2026-12-26/counter-check
.runs/security-review-2026-12-26/counter-check
```

The balance fixture extracts the exact `Paragraph` code with real `app_units`;
surrounding engine types are simplified and both sides have identical work
instrumentation. The counter fixture extracts symbol formatting and the
additive/padding arms with simplified descriptor and fallback types. Original
source notices are retained. Neither fixture validates parser, DOM, shaping or
full-engine integration. The CSP browser fixture has run on exact-source
baseline and candidate binaries; the structured findings record each candidate's
remaining integration checks separately.
