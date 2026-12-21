# Linux source review and macOS verification after stage 823

Start with [#151 at 304af78](https://github.com/jonathanKingston/browser-engine-experiments/commit/304af78bedc92582be6097c8a137e8bb21a2ca07). Positions in this disposable replay are local. Keep 824–1005 available for the Mac work. No engine change in this bundle is cleared for merging.

## Changes that keep stage numbers unchanged

1. [#63](https://github.com/jonathanKingston/browser-engine-experiments/pull/63) corrects Rust formatting and downstream Servo, Stylo and Blitz replay identities. [The projected patch](format/01-format-and-repin.patch) maps full reports through stage 638 to their measured trees. Once the separate stage 819 score lands, include that measurement in the archive mapping before rebasing.
2. [#67](https://github.com/jonathanKingston/browser-engine-experiments/pull/67) adds the [formatting check](format/02-format-guard.patch) at each file transition, including problems hidden by later changes.
3. [#75](https://github.com/jonathanKingston/browser-engine-experiments/pull/75) adds the [two-run Acid3 verifier](format/03-acid3-validator.patch).

These three files describe a projection on the exact #151 commit. Their [tree records](format/trees.json) and all 426 Servo result files were checked. A separate trial on the proposed merge with main at `c38f2b4` also applied cleanly and preserved the same results tree. Recheck the final heads on the agreed main in dependency order.

## Engine review and testing order

[Reconstruct the scratch tracker](../linux-replay-823/README.md) with the original or formatted profile. The [review map](order.csv) records the private PR for each stage. Start with the ten Acid3 changes through `zerometrics`. Use both parser and document patches in #83 together. The SVG text count uses the existing interfaces. Skip the superseded object URL and SVG rectangle changes already covered by the parent.

The six layout changes end at `nooverflow`. Fourteen more changes reach `nameditem` in #156. Use #154 for embedded SVG root layout. The discarded stylesheet broke inherited lengths. Stop the replay here. Hold #158 until the separate weak cursor change is verified. The subsequent Streams and WebDriver changes will be tracked separately.

Use the same WPT checkout, resources and experimental settings for both sides. Keep Linux and macOS results separate. The [earlier measurements](https://github.com/jonathanKingston/browser-engine-experiments/blob/b73127113afc1309b1fdd87ae20ca6631069d9fe/linux-results/README.md) apply to the earlier Linux parent. No Mac pass is implied.

### macOS confirmations

Set `controls` to this folder. Use the scratch tracker, pinned source checkouts, empty replay directory, original WPT checkout and a new evidence directory. Run the pair before advancing the checkout.

```sh
(cd "$controls" && shasum -a 256 -c SHA256SUMS)
(cd "$wpt" && shasum -a 256 -c "$controls/WPT-SHA256SUMS")
target=zerometrics
python3 -B "$new_tracker/scripts/replay_servo.py" --out "$replay" \
  --sources "$sources" --through "$target" --build --jobs 4
python3 -B "$new_tracker/scripts/servo_acid3.py" --out "$replay" \
  --stage "$target" --wpt "$wpt" --evidence "$evidence"
```

Require two clean numbered 100/100 scores on one release binary. Inspect the visual reftest separately. Record the actual reference and test hashes, pixel count, viewport and font settings. Use [436 Acid3 and regression controls](urls/acid-all.txt) first, then the [matched layout controls](urls/layout-all.txt) or [combined selection](urls/through-nameditem.txt). Investigate passing assertions that disappear, any new crash, timeout or harness failure, and loss of full page passes even when the total improves.
