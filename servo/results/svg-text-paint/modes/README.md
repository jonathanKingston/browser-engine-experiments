# Process-mode validation for SVG text paint reuse

The same 404-page batch produced 3,663 identical results in two single-process
and two multiprocess runs. No result varied within a mode or differed between
modes. The final serialized tab check passed all 26 cases in both modes (52
mode-runs), with no known failures or panics. These focused checks do not change
the full support score.

The first tab check used the unchanged harness's default two concurrent jobs.
Its single-process clipboard case read `text` after closing, where `text 2` was
expected; 51/52 mode-runs passed. The failure is preserved in
[`original/tabs.json`](original/tabs.json). The test launches two browsers that
write to the same system clipboard. Three bounded focused rounds reproduced
other test-step payloads overwriting expected values on both binaries:

| Build | Concurrent (`--jobs 2`) | Serialized (`--jobs 1`) |
|---|---:|---:|
| Baseline | 4/6 exact | 6/6 exact |
| Candidate | 5/6 exact | 6/6 exact |

The original native clipboard-operation ordering was not traced. The source
path and repeated cross-step payload collisions establish the concurrency
problem; the initial failure remains a failure in its original report. The
final full tab run changes only the existing `--jobs` option to `1`. Neither
test expectations nor `KNOWN` were changed. See the retained
[diagnosis](clipboard-diagnosis.md), [repeat summary](clipboard-repeats-summary.json),
and [full serialized result](serial-tabs.json).

## Binary and stage mapping

The measured runtime label was `labels-after-optimized`. The final validated
build was named `labels-validated-optimized`; both binaries have SHA-256
`0ee30fa347e45bcb309b93d4aaf2af01775bcffca8d36d97fdbe168efb9d532b`.
The only difference between their recorded source trees is the usvg gradient
test fixture in `crates/usvg/tests/text_fill.rs`, retained as
[`validated-test-fixture.diff`](validated-test-fixture.diff). The Servo tree,
runtime code and binary bytes are unchanged, so no mode rerun was needed for
that test-fixture correction.

The [canonical batch record](../../multiprocess/batch-svgtextpaint.json) was
generated with the repository's unchanged `servo_modes.read`, `compare` and
`record(kind="batch")` functions. Derived reports change only
`run_info.browser_version` from `labels-after-optimized` to `svgtextpaint`, and
the derived final tab report changes only `build` to `svgtextpaint`. No assertion,
status, timing, mode flag or other report field changes. The original concurrent
tab report is never used as a passing report.

[`mapping.json`](mapping.json) records the exact original, compressed and
derived hashes, field mapping, generator hash, source-tree difference and binary
identity. Raw original WPT JSON bytes are gzip-compressed with a fixed timestamp;
the derived JSON is compactly serialized and gzip-compressed. Source paths and
commands inside retained identities and the diagnosis refer to the original
workspace. They are provenance, not required installed paths.

## Retained evidence

| Files | Contents |
|---|---|
| `original/{single1,single2,multi1,multi2}.json.gz` | Exact original WPT reports, including every assertion |
| `original/*.console.log.gz` | Original WPT runner console output |
| `original/mode-identity.json` | Exact commands, build, harness and original report hashes |
| `original/tabs.json`, `original/tabs.console.log` | Original 51/52 concurrent result and failure output |
| `original/batch-labels-after-optimized.json` | Original batch record retaining the tab failure |
| `serial-tabs*` | Final 52/52 result, command, build/resource identity and console output |
| `clipboard-repeats-*` | All 24 focused mode-run outcomes, commands, identities and summary |
| `build-{before,measured,validated}.json` | Full source-tree and build identities |
| `derived/*` | Explicit label-only copies used for the canonical record |
| `multiprocess-urls.txt` | Unchanged 404-page inventory used by all four runs |

From the repository root, the existing comparator can reread the derived WPT
reports without modifying any saved result:

```sh
python - <<'PY'
import gzip
from pathlib import Path
import subprocess
import sys
import tempfile
source = Path('servo/results/svg-text-paint/modes/derived')
with tempfile.TemporaryDirectory() as folder:
    target = Path(folder)
    for name in ('single1', 'single2', 'multi1', 'multi2'):
        (target / (name + '.json')).write_bytes(gzip.decompress((source / (name + '.json.gz')).read_bytes()))
    subprocess.run([sys.executable, 'scripts/servo_modes.py',
                    '--single', str(target / 'single1.json'), str(target / 'single2.json'),
                    '--multi', str(target / 'multi1.json'), str(target / 'multi2.json')], check=True)
PY
```
