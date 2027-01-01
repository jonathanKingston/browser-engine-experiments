# Close-lifecycle WPT validation

The [saved official WPT evidence](../../results/close-lifecycle/wpt/summary.json) is **before-only**. It uses reviewed repository commit `c82ea399bd06e7149a651b44f07bbc2883e93da1` plus the existing combined `remotewindowclose` patch, Servo tree `0e45cb6d0fec33a1d28311c528a64cbd24caacf0`. It is not a measurement of newer main or the proposed lifecycle patch. The lifecycle candidate build was cancelled while waiting for its build lock; it never compiled or ran these tests.

The unchanged 20-page selection produced 19 `OK` pages and one `TIMEOUT`. Its 63 named subtests produced 57 `PASS`, four `FAIL`, one `TIMEOUT` and one `NOTRUN`. The allowed-close subtest timed out, leaving the final cross-origin denied-close subtest unrun. The four failures in `noopener-popup-cross-origin-isolation.https.html` occur at the `crossOriginIsolated` prerequisite in this single-process build; they do not exercise the later popup assertions. Page and subtest outcomes are separate.

The [artifact manifest](../../results/close-lifecycle/wpt/manifest.json) pins the report, run record, exact preferences, selection, compressed raw/runner logs and executed `servo_wpt.py` bytes. Official reports and the original launch command are preserved unchanged. No hash is invented for the surrounding orchestration wrapper at the historical run time: that wrapper was not hashed then. The executed repository runner was hashed and is archived byte-for-byte.

Two infrastructure attempts are explicitly [excluded](../../results/close-lifecycle/wpt/excluded-attempts.json): a sandbox socket denial before tests ran, and a collision with pre-existing WPT listeners. Their original files remain under `.runs/close-lifecycle/wpt-sandbox-attempt` and `.runs/close-lifecycle/wpt-port-collision-attempt`. Neither contributes test outcomes or dashboard totals.

## Run a fresh current-main pair

Use [wpt_pair.py](wpt_pair.py) for both sides in a **fresh output directory**. The default stage remains `unchangedtransitions` for the saved historical setup. For current main, pass the current stage explicitly (for example, `quietprocessexit`) and use that checkout's repository runner so its `servo_score` pins recognize the stage. Keep the pinned WPT corpus at `c154e12b61df783fb65da501f1b414c4a35db3bb`, clean and read-only.

```sh
python3.11 servo/bench/close-lifecycle/wpt_pair.py before \
  --record /path/to/current-baseline-build.json \
  --source-repo /path/to/current-baseline/servo \
  --runner /path/to/current-checkout/scripts/servo_wpt.py \
  --stage quietprocessexit \
  --out /path/to/fresh-close-comparison \
  --wpt /path/to/clean-pinned-wpt \
  --python /path/to/wpt-venv/bin/python \
  --manifest /path/to/pinned/MANIFEST.json

python3.11 servo/bench/close-lifecycle/wpt_pair.py candidate \
  --record /path/to/current-lifecycle-candidate-build.json \
  --source-repo /path/to/current-candidate/servo \
  --runner /path/to/current-checkout/scripts/servo_wpt.py \
  --stage quietprocessexit \
  --out /path/to/fresh-close-comparison \
  --wpt /path/to/clean-pinned-wpt \
  --python /path/to/wpt-venv/bin/python \
  --manifest /path/to/pinned/MANIFEST.json

python3.11 servo/bench/close-lifecycle/wpt_pair.py compare \
  --out /path/to/fresh-close-comparison
```

Add `--prepare-only` to either run command to validate inputs and prepare the isolated runner layout without launching a browser. This was checked for the historical defaults; a new current-main pair remains pending.

For a combined validation selection, pass `--selection /path/to/combined-urls.txt` to both run commands. The file contains one exact, leading-slash WPT URL per line; query variants are part of the name. Blank lines are ignored. Empty lists, duplicate names and URLs outside the pinned inventory are rejected. Omitting this option preserves the historical 20 URLs byte-for-byte. Use a fresh output directory for a different selection. The `compare` command always reads that directory's saved `urls.txt`; do not pass `--selection` to it.

Each build record must contain `exit_code: 0`, `source_postcheck: "pass"`, the binary path and SHA-256, and its exact `source_trees` mapping. Optional `features.media_stack` and `features.webrtc` select the matching binary name and backend; absent values default to `dummy` and `rtc`. The source object repository must contain the exact build tree and the stage tree identified by the selected runner's `source_pins()`. The wrapper compares their `resources/wpt-prefs.json` bytes and refuses a mismatch. It snapshots those exact preferences and derives the binary name with `replay_servo.binary_name`; it does not substitute the old baseline tree or override the runner's preferences.

Runs use the same selected URLs, two WPT workers, empty expectation metadata, single-process mode and the same unmodified pinned harness. Each run holds `/tmp/browser-engine-experiments-security-wpt.lock` for the entire subprocess/server lifetime, checks for older standard-port listeners first, and never removes the lock file or stops another owner's process. Socket access may require the normal local execution permission. A startup collision invalidates the attempt even if a report is produced.

The comparison checks the persisted selection's SHA-256 and ordered URL list against both run records, requires exactly one result for every selected page on each side, and checks preferences, corpus, runner, manifest and execution settings. It retains every named subtest status/message, including names present on only one side. `all_original_close_pages_pass` is `null` unless all four original close pages were selected; passing also requires their candidate pages and named subtests to pass, without losing a name present in the before report. A new current-main baseline must not be compared against the saved historical before result. Passing this focused selection would still not establish sanitizer coverage, multiprocess coverage or complete lifecycle conformance.

## Runner checks

Run `python3.11 servo/bench/close-lifecycle/test_wpt_pair.py -v` for the synthetic runner checks. These exercise unchanged default bytes, a custom selection, altered selection hashes, incomplete or duplicate page coverage, duplicate subtest names, and preservation of added/removed named cases. These fixtures are **not engine or WPT results**. Preparation-only CLI checks also verify the default and a custom selection against the real pinned inventory without launching a browser.
