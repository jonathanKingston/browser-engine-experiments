# SVG text paint evidence

Read the [experiment note](../../notes/svg-text-paint.md) and [portable benchmark](../../bench/svg-labels/README.md). This is a pending proposal after `paintonlystyles`. Preparation time, raster time and time to a captured screenshot are distinct measurements.

## Original records

The [original evidence directory](https://github.com/jonathanKingston/skim-engine/tree/0629cb57b51f00436e3bfde77b751609c3c360c5/servo/results/svg-text-paint) preserves all 341 files from this experiment. It includes raw paired samples and logs, screenshot hashes, run-specific helper scripts, build identities, mode checks, failed attempts and repeats. Full gallery images and native binaries were never included. The [timing table](timings/metrics.csv) and [separate nested repeat](timings/nested-repeat-metrics.csv) keep the suite and sample counts. The [two-label case](pixels/minimal.html) isolates a rounding difference shared by both builds.

## Verify and reproduce the tables

Run from the repository root with the original commit available. A shallow clone may first need `git fetch origin 0629cb57b51f00436e3bfde77b751609c3c360c5`. The commands use Bash, Python 3 and GNU coreutils. They restore into a new temporary directory and do not run a browser.

```bash
set -euo pipefail
source_commit=0629cb57b51f00436e3bfde77b751609c3c360c5
folder=servo/results/svg-text-paint
test "$(git rev-parse "$source_commit:$folder")" = 1cf0dc21d720bcd8712ff4a18e2ec569998b5152
work=$(mktemp -d)
git archive --prefix="$folder/" "$source_commit:$folder" | tar -x -C "$work"
(
  cd "$work"
  find "$folder" -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > checksums
  test "$(wc -l < checksums)" -eq 341
  echo '7381c747d094d1e6b0d915f5ff262a8c7e4ba8997695f05158215b6ede73d894  checksums' | sha256sum -c -
)
raw="$work/$folder/timings"
analyzer="$folder/tools/analyze_labels.py"
python3 "$analyzer" "$raw"/paired-{smoke,scaling,redraw,rect,bidi,nested}/comparison.json --out "$work/main"
python3 "$analyzer" "$raw/paired-nested-repeat/comparison.json" --out "$work/repeat"
# The CSV writer emits CRLF. Git stores the tables with LF.
sed 's/\r$//' "$work/main/metrics.csv" | cmp - "$folder/timings/metrics.csv"
sed 's/\r$//' "$work/repeat/metrics.csv" | cmp - "$folder/timings/nested-repeat-metrics.csv"
```

These 71 pairs and eight repeat pairs describe the recorded macOS builds only. Before advancing the proposal, replay it on the current predecessor, check rendering and repeat the slower 1,000-label text mutation and nested-span controls. Keep the repeat separate from the original sample.
