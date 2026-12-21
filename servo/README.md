# Servo WPT experiments

[Running support table](results/progress.md) · [Scores by area](results/areas.csv) · [Source pins](pins.json) · [Browser runs](results/browsers.json)

The target is one more passing URL than Ladybird on the full shared WPT inventory. Start with the URLs that Chrome Stable and Safari Stable both pass. Within this group, try the ones Firefox Stable also passes first. The work queue uses the same ordering and scoring as Blitz.

## What counts

The pin includes all 128,648 URLs selected by the Servo WPT runner for testharness, reftest, crashtest, wdspec and test262. The public Servo and Ladybird reports contain exactly that set. Safari has the same URLs. Chrome and Firefox each have 762 more, which do not enter the comparison. Query variants count separately.

A passing URL requires a standalone `PASS`, or `OK` with at least one subtest and every subtest passing. Timeouts, errors, crashes, missing implementations and skips remain in the denominator. A focused pair never updates the full score. A lead in a single area or priority column does not meet the overall target.

The public nightly is a comparison point. The [Servo revision](https://github.com/servo/servo/tree/eeea6a92549526fd70a8550caf68e0695ec1256f) for local changes matches the Servo source used in the Blitz experiments. Compare local patches to an unpatched build of that same revision on the same machine.

## Reproduce the comparison

From the repository root, run these commands with Python 3.9 or newer.

```sh
python3 scripts/servo_score.py --check
python3 -m unittest discover -s tests
mkdir -p .runs
python3 scripts/servo_score.py --queue > .runs/servo-queue.txt
```

The [compressed reference](results/reference.tsv.gz) keeps the nightly status and each comparison browser’s pass flag per URL. The script verifies its SHA-256 and the sorted URL inventory before generating the tables. The inventory hash covers one URL including its leading slash and trailing newline per line. The queue omits tests that no stable browser passes. The full run retains them.

To rebuild the reference, download each `raw_results_url` in [browsers.json](results/browsers.json) to a directory as `servo.json`, `ladybird.json`, `chrome.json`, `safari.json` and `firefox.json`. The script accepts compressed or uncompressed reports, checks each uncompressed hash, browser version and WPT revision, and rejects duplicate or missing URLs.

```sh
python3 scripts/servo_score.py --import-reports .runs/servo-reports
python3 scripts/servo_score.py --check
```

## Patch series

[Focused results](results/focused.md) compare consecutive builds. Each [stage](pins.json) records both Git trees, including the unchanged tree when only one repository changes. These patches are local experiments against the pinned MPL-2.0 sources. Keep their upstream license and author notices when rebasing.

1. **Selectors** wires Servo's experimental preference to the existing Stylo `:has()` parser. [Jonathan Kingston’s Copse experiment](https://github.com/copse-dev/stylo/commit/8f3d7f370b3c021936e216f80aa52677ad1e2b47) identified the switch. On this pin, enabling parsing alone loses passing assertions under mutation. The patch uses existing selector flags, coalesces shared ancestor and sibling paths per restyle and marks dependencies outside a nested selector's search path. A parent flag avoids searching previous siblings on unrelated child mutations. Drop both halves when Servo handles these invalidations. Recheck nested `:is()`, `:not()`, sibling insertion and removal, and `has-complexity.html`.
2. **Canvas** uses the HTML unsigned integer parser for the aspect ratio hint. Bitmap defaults still apply to the surface. Missing or invalid attributes supply no hint. Remove this when explicit, zero, invalid and absent dimensions agree with `canvas-aspect-ratio.html` and flex sizing under containment still passes.
3. **Containment** uses the existing layout and overflow paths for `contain: layout` and `contain: paint`. It handles stacking contexts, containing blocks, clipped overflow, baseline isolation before flex layout and changes to the box tree. Remove covered pieces as Servo implements them. Check `will-change`, replaced elements and dynamic changes alongside the main CSS Containment cases. Intrinsic sizing and viewport propagation need separate work.

In the selector pair the `:modal` fullscreen-exit assertion changed from timeout to failure, and the next assertion changed from not run to timeout. Neither passed on the baseline. The separate fullscreen-removal assertion passed after a timeout. The three `contain-size-replaced-003` media cases crashed on both dummy-media builds. All remain visible in the saved evidence.

## Replay a patch

Use dedicated directories, Servo's [build prerequisites](https://book.servo.org/building/building.html) and a full WPT checkout at the revision in [pins.json](pins.json). The recorded builds used macOS arm64, Rust 1.99.1, Python 3.11, the dummy media backend and Servo's experimental WPT configuration. The runner uses the WPT project's Servo product with its temporary profile and test-only certificate settings. Use it only on a local WPT server. It leaves browser defaults alone.

```sh
out=.runs/servo-pair
wpt=.runs/servo-wpt-tests
export RUSTUP_TOOLCHAIN=1.99.1
python3 scripts/replay_servo.py --out "$out" --through base --build
python3 scripts/replay_servo.py --out "$out" --through selectors --build
python3 scripts/servo_results.py --urls selectors > "$out/urls.txt"
for stage in base selectors
do
  "$out/servo/.venv/bin/python" scripts/servo_wpt.py --out "$out" --wpt "$wpt" \
    --stage "$stage" --urls "$out/urls.txt" --report "$out/$stage.json"
done
python3 scripts/servo_results.py --compare selectors "$out/base.json" "$out/selectors.json"
python3 scripts/servo_results.py --changes selectors
python3 scripts/servo_results.py --check
```

Omit `--build` for a clean application check. Use `--sources DIR` to fetch the pinned revisions from local `DIR/servo` and `DIR/stylo` clones. The replay verifies each staged tree and rejects unstaged changes. It can resume at a verified stage. The build uses a local Cargo patch and restores the upstream lockfile on exit. Only the 11 locked Stylo source lines change for the local paths.

The `--changes` command prints saved URL and subtest changes as JSON lines. Occurrence zero is the URL. Numbered occurrences distinguish repeated assertion names. Each compressed report stores the first build’s outcomes and complete changed rows for the second, with a digest over the reconstructed result. When recording a new pair, add the stage's files and trees to `pins.json`, run `python3 scripts/servo_results.py --save STAGE BEFORE.json AFTER.json`, record the printed `focused_sha256`, then regenerate the table with `python3 scripts/servo_results.py`.

For a full run, replace `--urls` and its argument with `--shard N` for each N from 1 to 6, using a different report file for each shard. The runner partitions by WPT’s URL hash, uses six processes for focused checks and twelve per full shard, and reuses the generated manifest. Run full shards serially. Focused comparisons can use a separate checkout with non-overlapping WPT server ports.
