# Private integration order and macOS verification

Keep the macOS series first and maintain a separate Linux replay. The source basis is [private #151](https://github.com/jonathanKingston/browser-engine-experiments/pull/151), commit `159eaad61d31901a6f107fb841e1b863a9fe7460`, with 819 numbered stages. No Linux numbers are reserved on main. Local Linux numbers above 566 identify a different replay. Coordinate the exact updated parent and sequence before landing.

## Private review order

* Reapply the formatting correction [#63](https://github.com/jonathanKingston/browser-engine-experiments/pull/63), the Rust guard [#67](https://github.com/jonathanKingston/browser-engine-experiments/pull/67), then the verifier [#75](https://github.com/jonathanKingston/browser-engine-experiments/pull/75). The formatting change needs updated Servo and Stylo pins through 819 and an archive mapping for stage 638. The verifier and guard apply unchanged after that. Regenerate the extension if the base advances.
* Use the [Acid3 and layout manifest](../linux-replay-819/manifest.json) in order. The first ten changes end at `zerometrics`. Both parts of #83 belong together. Omit the superseded #76. Object URL reflection and SVG rectangles are already present. The six layout changes end at `nooverflow`.
* The [optional extension](../linux-followup-819/README.md) adds eleven changes through [#153](https://github.com/jonathanKingston/browser-engine-experiments/pull/153). Select any prefix. The [review map](order.csv) lists each source in dependency order. Rebase each PR on the agreed latest dependency and wait for the final Servo CI on its exact head.
* Linux evidence for the earlier parent remains [separate](../linux-results/README.md). Replaying the changes verifies source trees only. Keep every new result attached to its own platform, patches, WPT revision, binary and resource hashes.

## Overlapping changes

The SVG text adjustment retains the interfaces introduced by stage 658. The natural sizing patch reuses the clock hook from stage 597. The filter change relies on stage 612 for presentation hints. The flex line change reads the updated number type from stage 801. Fetch priority is already in 810 and is excluded. The experimental SVG viewport stylesheet was retired after losing CSS inheritance checks. This package stops before the viewport changes.

## Platform checks

Prepare a fresh tracker using the [offline instructions](../linux-replay-819/README.md). Use a separate candidate directory for each selected endpoint. Set `proposed` to that tracker, `controls` to this directory, `sources` to the pinned repositories, `replay` to the build directory, `wpt` to the clean WPT checkout and `evidence` to a fresh path outside both checkouts. Use absolute paths.

```sh
(cd "$controls" && shasum -a 256 -c SHA256SUMS)
(cd "$wpt" && shasum -a 256 -c "$controls/WPT-SHA256SUMS")
target=$(cat "$proposed/target.txt")
python3 -B "$proposed/scripts/replay_servo.py" --out "$replay" \
  --sources "$sources" --through "$target" --build --jobs 4
python3 -B "$proposed/scripts/servo_acid3.py" --out "$replay" \
  --stage "$target" --wpt "$wpt" --evidence "$evidence"
```

Run both confirmations before advancing the source checkout. Require 100/100 twice in fresh sessions on the same binary with unchanged resources. Run the visual page independently against its own reference and keep both screenshots, viewport size and the count of pixels that differ. Preserve test files, expectations, references and timeouts.

Use [2,511 distinct controls](urls/matched-all.txt) for matched before and after comparisons. This includes the [429 Acid3 controls](urls/acid-controls.txt), layout and feature cases. The [732-page subset](urls/matched-smoke.txt) is included in the larger list. Reuse completed results from the same binary, profile and suite. Check lost page and assertion passes, missing subtests, errors and crashes. Repeat losses twice more per side and retain the initial measurement. Report Mac results separately from Linux before considering an engine merge.
