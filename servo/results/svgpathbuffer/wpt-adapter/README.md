# Retained WPT process observer

These are the executed wrapper, supervisor, sandbox and port configuration,
with machine paths replaced by `$RUN`, `$BASELINE` and `$SHORT_TMP`. `$BUILD`
names the candidate binary bundle in the setup below. The source hashes in
[wpt.json](../wpt.json) distinguish these sanitized files from the executed
files. The underlying [project runner](../../../../scripts/servo_wpt.py) was
unchanged at experiments revision `f6f46ba859d9045623af36caa77c71a4922ab5f0`.

macOS does not execute its setuid `/bin/ps` inside this file-write sandbox.
The supervisor runs `ps` outside it, keeps only the two tested binaries, and
atomically publishes their real command lines every 0.2 seconds. The wrapper
injects an observer that applies the original parent-PID, process-flag and
content-child checks to those samples, rejecting a sample older than three
seconds. It does not provide an assumed mode or synthesize a process count.

[observer.patch](observer.patch) shows the equivalent minimal change against
the committed runner for inspection. **That diff was not executed.** The
retained wrapper injects the observer at runtime; do not apply the diff when
using the wrapper. It changes neither the test executor nor result recording.

The accepted baseline used the wrapper's identical bytes under `run.py`; its
supervisor referenced that filename. For the candidate, it was renamed to
`run_stage.py` to avoid an analysis-script import collision. The sole
supervisor change was that filename. Both executed supervisor hashes are
recorded in `wpt.json`; the retained version uses `run_stage.py`.

## Recreate the isolated run

Use macOS and unused absolute `$RUN` and `$SHORT_TMP` paths. Paths must not
contain quotes, backslashes or newlines. `$SHORT_TMP` is a separate short
symlink pointing at `$RUN/wpt-validation/tmp`; keep its encoded path at most
50 bytes to leave room for multiprocessing's socket suffix. Do not substitute
the potentially long run directory directly for this alias.

Required inputs, all identified in `wpt.json`:

- `$RUN/work`: this experiment revision plus the `svgpathbuffer` pending entry.
- `$RUN/replay`: the verified candidate replay; its Servo tree equals the
  baseline's tree because only the separately selected `svgtypes` crate changes.
- `$BASELINE/target/release/blankframecanvas-optimized`: baseline binary.
- `$BASELINE/sources/servo/.venv/bin/python`: Python 3.11 with the pinned runner dependencies.
- `$BASELINE/controls/wpt`: a full local WPT clone at the recorded pin.
- `$BASELINE/controls/out/meta/MANIFEST.json`: the pinned WPT manifest used in the run.
- `$BUILD/target/release/svgpathbuffer-optimized`: candidate binary.

Set `$BASELINE` and `$BUILD` to those bundles. From `$RUN/work`, materialize
the adapter and pinned inputs (this creates a new validation directory):

```sh
export RUN=/private/tmp/svgpathbuffer-audit
export BASELINE=/path/to/baseline-bundle
export BUILD=/path/to/candidate-bundle
export SHORT_TMP=/private/tmp/svb-audit-tmp
python3 - <<'PY'
from pathlib import Path
import hashlib, json, os, shutil
values = {key: os.environ[key] for key in ("RUN", "BASELINE", "BUILD", "SHORT_TMP")}
assert all(Path(v).is_absolute() and not any(c in v for c in '\\"\n\r') for v in values.values())
assert len(values["SHORT_TMP"].encode()) <= 50
run = Path(values["RUN"]); work = run / "work"; out = run / "wpt-validation"
adapter = work / "servo/results/svgpathbuffer/wpt-adapter"
receipt = json.loads((adapter.parent / "wpt.json").read_text())
out.mkdir()
for name in ("run_stage.py", "supervise.py", "sandbox.sb"):
    text = (adapter / name).read_text()
    for key, value in values.items(): text = text.replace("$" + key, value)
    (out / name).write_text(text)
for name in ("tmp", "cache", "config", "data", "meta", "series"):
    (out / name).mkdir()
Path(values["SHORT_TMP"]).symlink_to(out / "tmp", target_is_directory=True)
engine = out / "servo"; (engine / "target/release").mkdir(parents=True)
for name in (".git", "resources", "python"):
    (engine / name).symlink_to(run / "replay/servo" / name, target_is_directory=True)
for arm, stage, bundle in (("before", "blankframecanvas", "BASELINE"), ("after", "svgpathbuffer", "BUILD")):
    binary = Path(values[bundle]) / "target/release" / (stage + "-optimized")
    assert hashlib.sha256(binary.read_bytes()).hexdigest() == receipt["binaries"][arm]["sha256"]
    (engine / "target/release" / stage).symlink_to(binary)
pins = json.loads((work / "servo/pins.json").read_text())
stage = json.loads((work / "servo/pending/svgpathbuffer/stage.json").read_text())
assert pins["patches"][-1]["name"] == "blankframecanvas"
assert pins["patches"][-1]["trees"] == stage["before"]
pins.update(stage["sources"])
pins["patches"].append({"name": "svgpathbuffer", "trees": stage["trees"],
                        "files": {"svgtypes": "pending/svgpathbuffer/svgtypes.patch"}})
(out / "series/pins.json").write_text(json.dumps(pins, indent=2) + "\n")
urls = "\n".join(receipt["wpt"]["urls"]) + "\n"
assert hashlib.sha256(urls.encode()).hexdigest() == receipt["wpt"]["inventory_sha256"]
(out / "urls.txt").write_text(urls)
manifest = Path(values["BASELINE"]) / "controls/out/meta/MANIFEST.json"
assert hashlib.sha256(manifest.read_bytes()).hexdigest() == receipt["wpt"]["manifest_sha256"]
shutil.copyfile(manifest, out / "meta/MANIFEST.json")
PY
python3 scripts/replay_servo_harness.py --out "$RUN/wpt-validation/wpt" \
  --source "$BASELINE/controls/wpt" --harness h2flow
cp servo/results/svgpathbuffer/wpt-adapter/config.json "$RUN/wpt-validation/wpt/config.json"
cd "$RUN/wpt-validation"
PYTHONDONTWRITEBYTECODE=1 "$BASELINE/sources/servo/.venv/bin/python" -B supervise.py blankframecanvas before
PYTHONDONTWRITEBYTECODE=1 "$BASELINE/sources/servo/.venv/bin/python" -B supervise.py svgpathbuffer after
```

Native graphics and read-only process-observation access are required. Browser
writes remain restricted by `sandbox.sb`. The runner refuses existing reports
and occupied private ports. A rebuilt binary needs its own new identity receipt;
do not remove the binary checks and present that run as the archived measurement.
Both runs retain raw logs and only finalize their reports after observed mode
validation succeeds. See `wpt.json` and the standard pending focused report for
the accepted results; these retained sources are not additional test evidence.
