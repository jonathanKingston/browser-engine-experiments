---
name: servo-wpt-regressions
description: Triage Servo WPT shard losses during a run, validate fixes in batches, and review integration results before merging.
---

# Servo WPT regression workflow

## When a shard finishes

1. Preserve the raw report and logs. Record the platform, WPT revision, build options,
   binary hash and ordered patch commits for the baseline and candidate. Keep Linux
   and macOS comparisons separate. Freeze each full run's binary and resources.
2. Compare completed URLs with the same baseline URLs, including query strings.
   Use `servo_results.read` and `parity.changes` from `scripts/` on matched reports.
   Check the platform and inventory first. Flag missing or duplicate results for
   investigation. Exclude unfinished shards from totals.
3. Inspect lost passes, missing subtests, new crashes, panics, timeouts and harness
   errors even on already failing URLs. Prioritize crashes and reproducible losses.
4. Keep a ledger in the run directory, for example `.runs/<run>/regressions.tsv`.
   Use one row per platform, URL and assertion or harness issue. Include the shard,
   baseline and candidate outcomes, owner, status, suspected commit or PR, evidence
   paths, repeat counts and verification build. Reuse existing investigations.

## While the suite continues

- Assign each open case to an available investigator. Reuse idle workers when
  delegation is authorized. Check open PRs and work in progress before editing.
- Inspect logs immediately. Queue matched baseline and candidate repeats with fresh
  profiles and identical settings. Use isolated resources or wait for a runner slot.
  Preserve every attempt. A single passing retry cannot establish flakiness.
- Mark a reproducible candidate-only failure confirmed. Record baseline variability
  and compare failure rates before classifying a flake. Keep uncertain cases open.
  Separate infrastructure failures and rerun affected tests after recovery.
- Reduce the failure outside the pinned suite, check the relevant specification and
  record conflicts. Develop a narrow fix in an isolated checkout. Preserve original
  tests, expectations, timeouts and references.

## Validate and report

Send compatible fixes and a deduplicated list of affected URLs, reductions and nearby
controls to the shared build queue. Record the exact integration commits and new
binary hash. Repeat failures on the affected platform. Check for new losses and
isolate the responsible change if needed. Mark a fix verified only with linked
evidence. Keep focused results separate from the original full-run score.

From the repository root, inspect stored comparisons with these commands. Replace
`STAGE` with the corresponding recorded stage. Check that its predecessor is the
intended baseline before attributing a change.

```sh
python3 scripts/servo_results.py --changes STAGE
python3 scripts/servo_full.py --changes STAGE
```

Report completed coverage, URL gains, losses and net change, then list subtest
losses, confirmed regressions, flakes, unresolved cases and fixes awaiting validation.
Link the ledger and evidence in the private handoff. Hold affected PRs for unresolved
confirmed regressions. Preserve any additional platform or suite-specific merge checks.
