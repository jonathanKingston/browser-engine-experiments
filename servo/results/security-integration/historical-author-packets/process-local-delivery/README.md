# Process-local delivery ownership

The original process-global registry retained shared-memory and Wasm payloads when
messages were discarded or a broadcast produced fewer returning copies than its
recorded recipient count. This candidate makes the IPC delivery own the native
value. It preserves delayed delivery and releases abandoned deliveries without
an expiry timer.

`ipc-channel.patch` adds an IPC lease shared by the values in one envelope.
Forwarding transfers a send right; dropping the last queued or received copy
releases the origin's owners. Failed encoding/sends, decode failures, dropped
opaque messages, nested operations and unwinding release their attachments.
Untaken native channel rights now have destructors on macOS, Unix and Windows.

`servo.patch` replaces copy counts with local registrations held by those leases.
It releases pending values before SpiderMonkey shutdown and holds an engine
handle while a SAB buffer or Wasm module destructor can run. The direct broadcast
path continues to share its local value; it no longer predicts returning copies.

## Source and application

[sources.json](sources.json) records exact before/after trees and patch hashes.
The original candidate applies to stage `unchangedtransitions`, Servo tree
`56ea2576f83b542ecae75f4b8aab4e14d5bffbc4`, with ipc-channel 0.23.2 at
`aba4878996068605aef5f4861c6735394d8bf343`.

Both patches replay in clean private indexes to their expected trees and introduce
no rustfmt differences across ten changed Rust files. Treat the two source patches
as one lifetime change; Servo requires the transport lease API.

[servo-current-main.patch](servo-current-main.patch) rebases only the Servo part
onto current-main tree `53a65a71ab139a364ce246f0e994597c4c656fb9`. It preserves the
new `reached` router filtering in `directbroadcast`, removing only the now-unused
copy count and `mut`. [current-main.json](current-main.json) records its separate
tree. Original-candidate build results do not establish that this rebase builds.

The experiment replay configuration must add ipc-channel to `CRATES`; the focused
change is in the isolated worktree's `scripts/replay_servo.py`. No preference is
introduced: delivery lifetime management does not change the specified API.

## Validation

Evidence is in [process-local-delivery results](../../../../results/security-review/process-local-delivery).

* Full original-candidate Servo build passes, with every source-tree postcheck.
* Identical browser fixtures pass 71/71 behavioral checks on the baseline and
  candidate across six profiles: single process, forced IPC and multiprocess,
  each with and without COOP/COEP. SharedArrayBuffer is exposed only in the
  expected isolated profile. Wasm and SAB cover worker and port delivery,
  broadcast, dropped recipients, storage rejection and agent-cluster isolation.
* All six profiles also queue 32 unstarted MessageChannels with Wasm and, when
  exposed, SAB, then request graceful engine shutdown and require exit status 0.
  Both binaries pass. The runner uses forced process cleanup only as fallback.
* The bounded native suite passes 16/16 on the candidate; baseline and
  transport-only each pass 5 and fail 11. The failures demonstrate missing
  cleanup, rather than crashes or timeouts. Cases cover zero/missing recipients,
  delayed broadcast, queue discard, failed encoding/sends, decode error, abrupt
  relay exit, serialization panic, nested sends, and idempotent shutdown.
* Native AddressSanitizer repeats the 16-case pair: candidate 16/16, baseline
  and transport-only 5/16 each, with no sanitizer errors or changed case outcomes.
  LeakSanitizer is disabled; destructor and registry assertions establish release.
* The ipc-channel macOS suite passes 586 unit tests and one integration test;
  baseline passes 585 plus one, with two ignored tests on each side.

The original-candidate crown job was canceled while waiting for the shared build
lock, before compilation; final composed current-main rooting validation remains
required. Native AddressSanitizer runs are tracked separately. These component
checks are not an instrumented whole-browser run. Linux and Windows
native backend execution and a broad structured-clone WPT run remain outside this
macOS validation. The candidate is not promoted into the active series here.

## Repeat

Use Python 3.11 or newer, a local Servo binary with matching resources, and the
original/patched source checkouts. Run the same fixture on each side:

```sh
python3 servo/bench/process-local/run.py --binary /path/to/servoshell --out /path/to/browser-results
python3 servo/bench/process-local/native.py --offline --servo /path/to/servo --ipc /path/to/ipc-channel --out /path/to/native-results
```

Omit `--ipc` for the registry baseline; retain it with the baseline Servo module
for the transport-only control. Add `--inprocess` for the native fixture's
in-process backend, which cannot run its cross-process relay cases.
