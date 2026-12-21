# Private Acid3 validation on macOS

Use the isolated stage 566 replay below. The first Linux stack passed the numbered test twice on binary `517b6e34af4fa007a2de71573d54dca7129a35f653cb7fbad3a9fe00477dfdae`. [The character counting change](https://github.com/jonathanKingston/browser-engine-experiments/pull/91) restores test 77. The separate visual comparison on Linux still differs by 635 pixels on an unvisited link. Preserve the privacy behavior, the original WPT checkout and all expectations.

This branch is for validation only. It reserves no integration numbers. Leave the ongoing 567 and later series unchanged. The [formatted baseline](https://github.com/jonathanKingston/browser-engine-experiments/tree/5117cd18ad1fe052ab57a850bff822fd4b43720e) already includes the rectangle, object URL and image work. [The ten remaining patches](at566/patches.csv) are named rather than numbered. They include the revised SVG text implementation and the zero-size font change. The new full report in [#89](https://github.com/jonathanKingston/browser-engine-experiments/pull/89) does not change engine trees.

## Prepare the exact tracker

Use a private repository clone that contains this branch and the indicated [#75](https://github.com/jonathanKingston/browser-engine-experiments/pull/75) commit. The tracker builder checks each of 653 hashes. The older unformatted helper at the top level is retained for provenance only. It predates the SVG text compilation fix.

Set `repo` to the absolute path to the clone, `run` to a new working directory, `sources` to local pinned source repositories, and `wpt` to a complete clean checkout at `c154e12b61df783fb65da501f1b414c4a35db3bb`. Keep the replay separate from active work. A separate html5ever clone at `d7232d746d3112f08926d169591576bd12fe2fdf` is required alongside xml5ever.

```sh
mkdir -p "$run"
git -C "$repo" archive origin/codex/servo-acid3-mac-validation acid3-mac | tar -xf - -C "$run"
(cd "$run/acid3-mac" && shasum -a 256 -c SHA256SUMS)
tracker="$run/tracker"
replay="$run/replay"
python3 -B "$run/acid3-mac/at566/prepare.py" --repo "$repo" --out "$tracker"
(cd "$tracker" && shasum -a 256 -c SHA256SUMS)
(cd "$wpt" && shasum -a 256 -c "$tracker/WPT-SHA256SUMS")
```

## Build once and run twice

```sh
target=$(cat "$tracker/target.txt")
python3 -B "$tracker/scripts/replay_servo.py" --out "$replay" \
  --sources "$sources" --through "$target" --build --jobs 6
python3 -B "$tracker/scripts/servo_acid3.py" --out "$replay" \
  --stage "$target" --wpt "$wpt" --evidence "$run/mac-pair"
```

Use the same queue for a [focused control batch](controls.txt). Include the object fallback and resize cases in [#84](https://github.com/jonathanKingston/browser-engine-experiments/pull/84). The full list in [controls-429.txt](controls-429.txt) is a superset. Select only one list per comparison. To compare with an unmodified baseline, first build `historyobjects` and run the chosen controls on it before advancing the replay. Keep each binary, resources and results separate.

```sh
GIT_DIR=$(git -C "$wpt" rev-parse --absolute-git-dir) GIT_WORK_TREE="$wpt" \
  "$replay/servo/.venv/bin/python" "$tracker/scripts/servo_wpt.py" \
  --out "$replay" --wpt "$wpt" --stage "$target" --processes 4 \
  --urls "$run/acid3-mac/controls.txt" --report "$run/$target.json" > "$run/$target.log" 2>&1
```

Keep `mac-pair/summary.json`, both raw reports and logs, the control comparisons, and the matching 800 × 600 screenshots. Check that every numbered assertion passed on each invocation and that the binary hashes match. Inspect the visual difference independently. Report any lost assertions and repeat each regression on the same baseline and candidate. Hold the engine patches until Linux and macOS verification is complete.
