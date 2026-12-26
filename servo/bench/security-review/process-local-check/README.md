# Process-local payload retention probe

This is the `process_local.rs` module from final Servo tree
`56ea2576f83b542ecae75f4b8aab4e14d5bffbc4`, with its original MPL notice and
round-trip tests. The memory-accounting import, derive and field annotation were
removed so it can compile independently. Ownership and serialization are unchanged.
The two appended review tests use 1 KiB payloads and assert the currently retained
references; a passing result confirms the issue, not a fix or browser-level exploit.

Run from the repository root. Serialize the tests because they inspect a shared
global map. Keep generated build artifacts outside the source fixture:

```sh
CARGO_TARGET_DIR=.runs/security-review-2026-12-26/process-local-target cargo +1.99.1 test --locked --offline --manifest-path servo/bench/security-review/process-local-check/Cargo.toml -- --test-threads=1 --nocapture
```

The offline command requires the pinned dependencies to be cached already.
