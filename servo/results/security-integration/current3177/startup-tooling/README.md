# Post-measurement startup cleanup

Commit `156e4b09` changes only tabs-harness constructor ownership and diagnostics.
A failed constructor now stops its owned process group and retains startup output;
a cleanup failure remains explicit even if closing the diagnostic log also fails.
All 26 case bodies/decorators and `KNOWN` remain unchanged.

The same ten controlled-process probes pass 1/10 before and 10/10 after; five
existing judging checks pass. No browser or engine was launched. The original
51/52 baseline result and measured `b40fcacf…` helper are preserved. The current
helper is `644bb824…`; it was not used to produce either endpoint's mode results.
[provenance.json](provenance.json), [handoff.json](handoff.json), and the
[independent source review](independent-review.json) distinguish those scopes.
The archive also retains earlier invalid test setup and the reviewed intermediate
version, without counting either as final validation.
