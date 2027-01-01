# Process-local delivery checks

`run.py` uses a supplied Servo binary and matching resources for 71 behavior
checks and six graceful-shutdown profiles. It covers native Wasm/SAB delivery,
workers, MessagePorts, broadcasts and isolation rules; unsupported SAB exposure
is recorded separately.

`native.py` compiles the exact supplied ProcessLocal module with the bounded
`delivery.rs` fixture. All 16 native cases run in fresh processes, including
cross-process relays. Its in-process backend explicitly omits five unsupported
cross-process cases. Keep the complete source, compiler and sanitizer configuration
with each result; this component harness is separate from a whole-browser run.

```sh
python3 servo/bench/process-local/run.py --binary /path/to/servoshell --out /path/to/new-browser-results
python3 servo/bench/process-local/native.py --offline --servo /path/to/servo --ipc /path/to/ipc-channel --out /path/to/new-native-results
```

Omit `--ipc` for the original registry-backed version. Use `--target` when the
sanitizer configuration requires an explicit host target. Both endpoints must
use the same cases, source extraction and build settings.

The recovered Rust fixture exactly matches the historical 16-case suite hash.
The Python runner was reconstructed from its recorded public edits; its hash is
newly recorded rather than asserted to have been separately pinned historically.
[Recovery proof](../../results/security-integration/recovery/native-harness/recovery.json)
and [historical source equivalence](../../results/security-integration/adjacent-3054/processlocaldelivery/native-equivalence.json)
preserve that distinction. Recovery itself ran no native tests or builds.
