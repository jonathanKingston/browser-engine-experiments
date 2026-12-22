#!/usr/bin/env bash
# Run only after the coordinator reserves the shared Mac build/WPT lane.
set -euo pipefail
: "${GITHUB_WORKSPACE:?}" "${RUNNER_TEMP:?}"
helper="$GITHUB_WORKSPACE/scripts/servo_mac_validation"
scratch="$RUNNER_TEMP/acid3"
tracker="$scratch/tracker"
replay="$scratch/replay"
wpt="$scratch/wpt"
visual_directory="$(python -c 'import json, sys; print(json.load(open(sys.argv[1]))["visual_directory"])' "$helper/source.json")"
visual="$GITHUB_WORKSPACE/visual-kit/$visual_directory"
evidence="$scratch/evidence"
mkdir -p "$evidence"

for stage in collectionattributes wdcaret; do
  # These floors avoid knowingly starting with insufficient scratch space;
  # they are not a claim that a cold build fits every hosted runner image.
  floor=4
  if [ "$stage" = collectionattributes ]; then floor=10; fi
  python - "$scratch" "$floor" <<'PY'
import shutil, sys
free = shutil.disk_usage(sys.argv[1]).free / (1024 ** 3)
print(f"Scratch free: {free:.2f} GiB; floor: {sys.argv[2]} GiB", flush=True)
if free < int(sys.argv[2]):
    raise SystemExit("Insufficient scratch space; preserve evidence and replan the runner")
PY
  python -B "$tracker/scripts/replay_servo.py" --out "$replay" \
    --through "$stage" --build --jobs 2 \
    2>&1 | tee "$evidence/$stage-build.log"
  python -B "$helper/build_identity.py" --tracker "$tracker" --replay "$replay" \
    --descriptor "$helper/source.json" --stage "$stage" --out "$evidence/$stage-build.json"
  python -B - "$tracker" "$replay" "$stage" "$wpt" <<'PY'
from pathlib import Path
import sys
sys.path.insert(0, str(Path(sys.argv[1]) / "scripts"))
from servo_acid3 import check_sources
check_sources(Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]))
PY
  tar -czf "$evidence/$stage-runtime.tar.gz" \
    -C "$replay/servo" resources -C "$replay/servo/target/release" "$stage"
  env GIT_DIR="$(git -C "$wpt" rev-parse --absolute-git-dir)" GIT_WORK_TREE="$wpt" \
    "$replay/servo/.venv/bin/python" -B "$tracker/scripts/servo_wpt.py" \
    --out "$replay" --wpt "$wpt" --stage "$stage" --processes 2 \
    --urls "$scratch/controls.txt" --report "$evidence/$stage-controls.json" \
    2>&1 | tee "$evidence/$stage-controls.log"
  python -B "$helper/build_identity.py" --tracker "$tracker" --replay "$replay" \
    --descriptor "$helper/source.json" --stage "$stage" --out "$evidence/$stage-after-controls.json"
  cmp "$evidence/$stage-build.json" "$evidence/$stage-after-controls.json"
  set --
  if [ "$stage" = collectionattributes ]; then set -- --baseline; fi
  "$replay/servo/.venv/bin/python" -B "$helper/run_pair.py" \
    --tracker "$tracker" --out "$replay" --wpt "$wpt" --stage "$stage" \
    --evidence "$evidence/$stage-acid3" --visual-kit "$visual" "$@" \
    2>&1 | tee "$evidence/$stage-acid3.log"
done
