# Bounded relayout comparison

**The exact final-main baseline and the standalone balance candidate each passed all 16 frozen cases.** No case reported stale layout, a panic, a signal, or a timeout. There were no individual failures to classify as pre-existing or introduced.

The unchanged `scripts/servo_fuzz.py` runner was invoked with `--relayout --replay` through a logging adapter. Its relayout oracle applies scripted mutations, measures the resulting layout, hides and restores the root to force fresh layout, and compares element rectangles with its existing tolerance. Each binary ran the same saved HTML bytes with `--pref=layout_css_text_wrap_style_enabled=true`, `--single-process`, headless mode, one case at a time, and a 12-second case timeout. Production generator and patch files were not edited.

The frozen corpus contains:

* Eight unmodified-generator layout pages, selected deterministically from seed 2600 upward using the recorded size/value screening rules: **2788, 5434, 10804, 12413, 16175, 20646, 38592, 41649**. The generator does not emit text-wrap balance, so these cases are only generic mutation/relayout coverage.
* Five short balance mutation pages, seeds **20261226–20261230**, covering text replacement, container width changes, font and letter-spacing changes, inline/block transitions, and switching balancing off and back on. Both binaries logged computed `text-wrap-style: balance` and estimated line counts of **8, 7, 9, 6, and 7**.
* Three bounded large balance mutation pages, seeds **20261231–20261233**, initially containing **1,025, 2,048, and 4,096 wrap opportunities**. They use 1px monospace text with 2px line height and explicit widths, then mutate text and width. Both binaries logged computed balance style and estimated final line counts of **2, 3, and 3**, within the balancer's 12-line limit. These cases cover inputs beyond the candidate's intended 1,024-segment cutoff; the marker observes style and line count rather than instrumenting the internal branch.

The largest page is **10,525 bytes**. The generic corpus excludes large numeric literals and expansion patterns before execution; screening rules and rejected-seed counts are in `corpus.json`. All HTML, per-case logs, outcomes, and hashes are saved; per-case logs in this evidence package are losslessly gzip-compressed. `comparison.json` verifies identical per-case HTML hashes, preferences, and process flags, and matches each tested binary's hash against its successful build manifest and source postcheck.

| Binary | Servo source tree | Binary SHA-256 | Result |
| --- | --- | --- | --- |
| Final-main baseline | `56ea2576f83b542ecae75f4b8aab4e14d5bffbc4` | `1dc14befb33719a43fcc3f8d8fb4b98c635dd1fcb8c650657b9aa65bb42dc20c` | 16/16 OK |
| Balance candidate | `08823f0fefba7e20d9dc057f71314d4442085166` | `5c243b3bc10a132624b99984298218893d62edcc3ab6a992c417361daecb76c2` | 16/16 OK |

Copy `run_corpus.py`, `corpus.json`, and the `pages` directory together. Reproduce the saved corpus from any location with:

```sh
python3 servo/bench/security-review/relayout-corpus/run_corpus.py \
  --experiment-repo /path/to/browser-engine-experiments \
  --corpus servo/bench/security-review/relayout-corpus/corpus.json --out /tmp/fuzz-baseline \
  --binary /path/to/baseline --label baseline
python3 servo/bench/security-review/relayout-corpus/run_corpus.py \
  --experiment-repo /path/to/browser-engine-experiments \
  --corpus servo/bench/security-review/relayout-corpus/corpus.json --out /tmp/fuzz-balance \
  --binary /path/to/balance --label balance
```

The binaries need their runtime resources beside them. The complete frozen HTML corpus is retained under `servo/bench/security-review/relayout-corpus/pages`; the portable logging adapter verifies the unmodified replay oracle hash before running. A localhost test server is required. The first sandboxed attempt was blocked from binding localhost; the completed runs used the authorized execution path that permits that local server.

This is a small deterministic regression check, not exhaustive fuzzing or sanitizer coverage. The tested build uses the dummy media backend and single-process mode. No upstream-pin browser run was performed by this worker, and no new defect is attributed to the series. Per-case elapsed times include startup and settling; concurrent builds make them unsuitable for performance conclusions. The optional larger timing probe was not needed for this correctness comparison.
