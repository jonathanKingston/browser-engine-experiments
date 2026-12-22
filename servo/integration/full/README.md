# Linux full WPT run

See the [checked coverage](status.md), [shard triage](triage.md) and [crash investigations](crashes.md).

The [plan](plan.json) identifies the run started on December 21, 2026 at 22:40 UTC.
The integrated input is `11b76409a7b684064456a94c22ce340c6057dc02` on the private
test branch. [All 18 changes](../series.json) and the [actual executables](../linux/builds.json)
are frozen for this run. The ordered stages are `zerometrics` followed by
`clampbutton`, the stage 564 baseline at `bba90744e38a870e90d584217381d63a2ef18bdb`.
The earlier run used four processes. Both sides of this full comparison use 12.
No matching Linux stage 564 full report was available at launch.

## Coverage and evidence

| URL hash shard | Scheduled URLs per build |
|---|---:|
| 1 | 21,385 |
| 2 | 21,334 |
| 3 | 21,513 |
| 4 | 21,619 |
| 5 | 21,582 |
| 6 | 21,215 |
| Total | 128,648 |

These counts describe the inventory. Only a matching pair of checked shards
can contribute a comparison. No full-run data goes into the saved score trees.

The live directory is `.runs/full-11b76409`. Its `queue.sh` holds the WPT lock
across the serial run. The separate build queue uses `.runs/build.lock`.
Before starting each shard the driver verifies the recorded hashes, source
tree, resources and manifest, and refuses to replace existing files.
It rechecks the executables and resources after each run. Each stage directory
keeps the original `shard-N.json` and `shard-N.log`. See `queue.log` and
`inspection.log` for transitions. Never restart over a partial report.

The [inspector](../../../scripts/servo_linux_shard.py) runs at each completion.
It checks the stage, WPT revision, Linux release platform, all URLs including
query strings, duplicates and the scheduled and finished log counts. Only then
does it issue a `.checked` marker. The log stream interleaves workers. Associate
a crash with the URL in the report, never the most recent test start.

* `ledger/shard-N/zerometrics.json` records the binary, report and log hashes,
  status counts, panic lines and crash URLs. `observations.tsv` assigns unpaired
  severe results to integration. `screen.tsv` flags changes on the overlap with
  the 3,167 focused baseline controls. The worker count differs. Keep these
  warnings provisional and prioritize `ledger/shard-N/priority.txt` for repeats.
* Each baseline shard triggers a full comparison via `servo_results.read`
  and `parity.changes`. The per-shard `matched` folder stores the counts,
  panic locations, losses and deduplicated `repeat.txt`. The combined
  `regressions.tsv` contains paired cases only. Preserve separate notes for
  investigation and verification because the indexes regenerate on completion.
* Repeat the same URLs with fresh profiles on both binaries in a free runner
  slot. Record each attempt, including infrastructure failures. Classify by
  reproducibility and baseline rates. Retain the original failures and counts.
  Use the [regression workflow](../../../.agents/skills/servo-wpt-regressions/SKILL.md)
  and keep the [pending validation batch](../investigations/queue.json) separate.

## Reproduce the inspection

Use a new run directory with the two stage subdirectories and the paired raw
files. Copy `../series.json` and `../linux/reports.json.gz` into it as
`series.json` and `focused.json.gz`. Copy the original Linux build manifest
as `builds.json` and set its run process count to 12. From the repository
root, inspect the integrated file first, then its matched baseline. For example

```sh
python3 scripts/servo_linux_shard.py zerometrics 1 --run "$run"
python3 scripts/servo_linux_shard.py clampbutton 1 --run "$run"
```

## Normalized Linux reports

Each completed build has a JSON summary and a separate XZ archive. The
archive holds one row per pinned URL with the URL status and the ordered
assertion names and outcomes, including duplicates. It also records the
platform, WPT pin, input commit, series hash and binary digest. The raw
shard logs and reports stay in the run directory, with their hashes in
[the checked inventory](checked.json). No historical full-score index
was modified.

For a completed build, verify the archive and all URLs from the repository
root. Set the stage to `clampbutton` for the completed baseline.

```sh
PYTHONPATH=scripts python3 - <<'PY'
from collections import Counter
import hashlib, json, lzma
from pathlib import Path
from servo_score import check_inventory

stage = "zerometrics"
path = Path("servo/integration/full")
summary = json.loads((path / (stage + ".json")).read_bytes())
packed = (path / (stage + ".json.xz")).read_bytes()
assert hashlib.sha256(packed).hexdigest() == summary["archive_sha256"]
raw = lzma.decompress(packed)
assert hashlib.sha256(raw).hexdigest() == summary["json_sha256"]
data = json.loads(raw)
rows = data.pop("rows")
assert all(value == summary[key] for key, value in data.items())
check_inventory(rows)
counts = Counter(row[0] for row in rows.values())
assert counts == summary["counts"]
print(stage, len(rows), counts)
PY
```
