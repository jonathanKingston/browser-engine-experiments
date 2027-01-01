# Restored sanitizer tooling

Two original focused tooling fixes were recovered verbatim from completed public
tool outputs. Each directory preserves the original patch, recovery provenance,
and the same regression tests before and after the source change.

* `snapshot-preservation/`: changing either the Servo or WPT pin archives the
  complete previous sanitizer snapshot, including its metadata. Repeated changes
  keep a flat history; saving another build for the same pins preserves it.
  Eleven of fourteen checks passed before the fix; the three missing-history
  cases failed. All fourteen pass afterward.
* `binding-overrides/`: explicit `CLANG_PATH` and `LIBCLANG_PATH` configure
  bindgen. The native C/C++ sanitizer wrappers still select the newest supported
  paired compiler and instrument target code only. All three override combinations
  failed before the fix; all fifteen test methods pass afterward, including those
  combinations and the native wrapper checks.

The restored normal `scripts/replay_servo.py` is byte-identical to the frozen
helper already used by the private sanitizer configuration (SHA-256
`090f9a3b5ccdeb8ed9dff7b0f04af907d378afe4f7d77314057401bcc883784f`).
No engine source, active pin, private workspace or running configuration changed.

These are tooling tests using temporary repositories, fake processes/compilers
and a loopback server. They are not ASan/TSan engine results. Raw test output is
compressed without changing its bytes, with compressed and raw hashes retained
in each validation record. The separately archived repository checks include an
initial sandbox refusal to open a loopback socket; the authorized retry succeeds.
