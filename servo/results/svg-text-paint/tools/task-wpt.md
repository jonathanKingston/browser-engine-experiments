# Exact task WPT adapter

This task-local adapter is retained with the measurement evidence and is not
part of the portable benchmark. Paths below refer to the original workspace.


`wpt.py` uses the existing project `servo_wpt.py` unchanged. Its private runtime
`series/pins.json` appends the exact trees from each `*-build.json`, and aliases
each actual optimized binary as `labels-before-optimized` or
`labels-after-optimized`. This supplies the custom stage names accepted by the
runner without changing committed pins. It preserves the runner's process-mode
checks, stage-specific preferences, and per-assertion comparison.

Prepare only once, after the baseline replay is ready. This clones a private
WPT checkout from the read-only reference, reapplies/verifies the pinned h2flow
harness, uses private ports 45120–45133, and copies the reference manifest to a
private metadata cache. The private `servo` directory aliases only this
thread's own replay Git objects, Python modules and resources. Its binary aliases,
WPT checkout, reports, caches, configs and temporary storage belong to this
thread. A short symlink under `/private/tmp` avoids macOS Unix socket path limits.

```
work/replay/servo/.venv/bin/python -B work/bench-draft/wpt.py prepare --out work/wpt-validation --source /Volumes/DockDisk/browser-engine-experiments/.runs/skim-perf-20261228/wpt-validation/wpt --manifest /Volumes/DockDisk/browser-engine-experiments/.runs/skim-perf-20261228/wpt-validation/meta/MANIFEST.json
work/replay/servo/.venv/bin/python -B work/bench-draft/wpt.py run --out work/wpt-validation --stage labels-before-optimized --build work/labels-before-build.json --label before
work/replay/servo/.venv/bin/python -B work/bench-draft/wpt.py run --out work/wpt-validation --stage labels-after-optimized --build work/labels-after-build.json --label after
work/replay/servo/.venv/bin/python -B work/bench-draft/wpt.py compare --out work/wpt-validation
```

Use the own WPT-ready Python environment and native graphics/process-observation
access. `run` holds the shared native lock for the test job and checks its ports
before launching. Do not wrap it in another acquisition of the same lock. Save
the command's stdout/stderr as a separate runner log as well as its raw WPT log.
The runner verifies process-per-site mode using its existing `ps` observation;
if that is denied, stop and request native execution instead of suppressing the
check. `compare` verifies that all 31 selected URLs occurred on both sides,
checks effective settings, and retains every assertion transition and existing
failure. `focused-pair.json` is review material only; no score is written.

The wrapper, gallery and fixtures have only had Python/JavaScript syntax and
inventory validation; no clone, build, browser or WPT run was executed by the
benchmark-design task.
