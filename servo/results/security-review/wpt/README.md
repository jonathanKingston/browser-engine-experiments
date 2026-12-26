# Focused policy WPT comparisons

The exact final-main baseline and independent CSP/remote-close candidates ran the same 24 pinned WPT pages, using `scripts/servo_wpt.py`, the original WPT revision `c154e12b61df783fb65da501f1b414c4a35db3bb`, empty expectation metadata, two workers, single-process Servo, dummy media and RTC. The local full WPT checkout stayed clean; no corpus downloads or optional harness patches were needed. The existing build Python environment supplied runner dependencies. The selection includes 20 CSP/event-handler pages and four close pages; see [selection.json](selection.json).

Build records and verified binary hashes are in [comparison.json](comparison.json). Official reports are preserved unchanged; raw and runner logs are preserved losslessly as gzip files. Candidate binaries are labeled separately there because the standard runner reports the common `unchangedtransitions` base-stage name. WPT's saved run-info says `headless:false`, although the invocation and Servo product code pass the headless flag; do not use that field alone as launch provenance.

| Variant | Page outcomes (24) | Subtest outcomes (434) |
|---|---|---|
| Baseline | 23 OK, 1 TIMEOUT | 429 PASS, 2 FAIL, 1 TIMEOUT, 2 NOTRUN |
| CSP candidate | 23 OK, 1 TIMEOUT | 429 PASS, 2 FAIL, 1 TIMEOUT, 2 NOTRUN |
| Remote-close candidate | 23 OK, 1 TIMEOUT | 430 PASS, 2 FAIL, 1 TIMEOUT, 1 NOTRUN |

Page-level TIMEOUT is separate from the affected named subtests, not an additional failed subtest. No combined pass percentage is calculated.

CSP has no changed page or subtest statuses. The two retained failures are `targeting-for-inline-handler-in-markup.html` and `targeting-for-inline-handler-in-markup-then-disconnected.html`: each fails its line 14 assertion that `SecurityPolicyViolationEvent.lineNumber` is zero; actual is one. Other selected checks cover inert documents, windowless body handlers, invalid-handler compilation, normal event attribute behavior and authorized/blocked hashes. These tests do not replace the custom adoption fixture that exercises the actual CSP bypass.

The remote candidate changes only two named subtests of `sandbox-top-close.sub.window.html`: the denied-close case becomes PASS from TIMEOUT; the allowed-close control becomes TIMEOUT from NOTRUN. The cross-origin case remains NOTRUN. The official page remains TIMEOUT, so this is incomplete WPT validation. A newly executed timeout is not classified as a regression from a previous pass.

[allowed-close-diagnostic.json](allowed-close-diagnostic.json) isolates the allowed-close control on **both** exact binaries. It uses the unchanged pinned helper bytes and `testWithSandboxAttr` function, adding only a saved popup handle for observation. Both close the popup and fail to deliver completion within ten seconds. The baseline logs `window.parent.opener is undefined`; the remote candidate has no matching JS exception. Thus incomplete completion is not unique to the candidate, but the diagnostic neither proves identical internal cause nor converts the official timeout to a pass. It uses same-origin loopback HTTP instead of the WPT hostname and is explicitly separate from the official results.

Static tracing of line numbering finds `source_line = 1` in the event-attribute setter. Current `csppositions.patch` uses that value with a lower bound of one. The original pin also hardcodes one, then computes `max(current_line - 2, 1) + 2`, predicting three. The exact unpatched runtime now confirms that value: both tests fail with expected zero/actual three on the original pin. See [causal comparison](unpatched-causal-comparison.json). The first same-origin-URL sandbox denied-close case also times out on the original pin; its later subtests remain NOTRUN. This does not test the distinct cross-origin remote-close attribution. The pending `cspsourcefile` patch changes only source-file URL stripping and does not address these line-number assertions. No new security issue is inferred from these reporting conformance failures.

Every named subtest and its before/after status/message is retained in `csp-subtests-comparison.json` and `remote-subtests-comparison.json`; page outcomes have separate comparison files. These are focused, single-process runs, without sanitizers or a complete CSP/window test suite. Findings remain open until the reviewed fixes are promoted with the required broader checks.
