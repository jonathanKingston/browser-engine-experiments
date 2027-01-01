# Security validation runners

Use Python 3.11 or newer. These runners require completed build records and exact
source/resource identities; an absent binary or incomplete result is an error,
not a passing check. They preserve raw outcomes and do not decide whether a
source patch should be activated.

`run.py` runs the custom CSP, remote-close/familiarity, process-local delivery and
balance suites. Its default selects all nine suites; repeat `--suite` to select
only suites supported by both endpoints. The unpatched baseline does not know
the new adopted-handler compatibility preference, so its disabled control is a
separate candidate-only supplement. Use `--allow-assertion-failures` for a
complete failing baseline and `--match` for the candidate to require identical
suite inputs and selection. `--preflight` verifies the plan without browsers.

```sh
python3 servo/bench/security-fixes/run.py --record build.json --source-repo /path/to/servo --out /path/to/new-results --preflight
python3 servo/bench/security-fixes/run.py --record candidate-build.json --source-repo /path/to/servo --out /path/to/new-candidate-results --match /path/to/baseline/summary.json
```

`focused.py` converts two actual adjacent WPT runs into the repository's normal
focused comparison. It verifies their build/source maps, binary hashes, frozen
selection, runner, preferences and manifests. Only copied reports receive stage
labels; raw reports are retained byte-for-byte. Each separately measured stage
has its own before/after source maps and comparison hash. A new dependency also
needs `--source name=revision`. Run `--help` for the explicit record arguments.

`wpt_recovery.py` is the new transparent wrapper used after path recovery. It
runs the frozen 172-page selection with either the exact stage-3054 or stage-3110
repository runner, selected by `--runner-version`. It verifies preferences from
the actual source, records input snapshots, holds the shared WPT lock and checks
binary/WPT source identity afterward. It is not the original thin wrapper;
`../close-lifecycle/wpt_pair.py` preserves that original implementation. The
initial recovery wrapper's port-wait setup failure and its correction are saved
with the evidence and are not engine results.

See [mode validation](modes-README.md) for the separate full-page/tab matrix and
[security status](../../notes/security-fixes.md) for measured results, source
boundaries and outstanding gates. A successful narrow selection does not replace
the full matrix or sanitizer checks.

The restored [sanitizer tooling](../../results/security-integration/sanitizer-tooling/README.md)
preserves historical snapshots and supports explicit bindgen compiler settings.
Its unit-test results are separate from the engine sanitizer gates.
