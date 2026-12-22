# Linux source review and macOS verification after stage 823

Start with [#151 at 304af78](https://github.com/jonathanKingston/browser-engine-experiments/commit/304af78bedc92582be6097c8a137e8bb21a2ca07). Positions in this disposable replay are local. Keep 824–1005 available for the Mac work. No engine change in this bundle is cleared for merging.

## Changes that keep stage numbers unchanged

1. [#63](https://github.com/jonathanKingston/browser-engine-experiments/pull/63) corrects Rust formatting and downstream Servo, Stylo and Blitz replay identities. [The projected patch](format/01-format-and-repin.patch) maps full reports through stage 638 to their measured trees. Once the separate stage 819 score lands, include that measurement in the archive mapping before rebasing.
2. [#67](https://github.com/jonathanKingston/browser-engine-experiments/pull/67) adds the [formatting check](format/02-format-guard.patch) at each file transition, including problems hidden by later changes.
3. [#75](https://github.com/jonathanKingston/browser-engine-experiments/pull/75) adds the [two-run Acid3 verifier](format/03-acid3-validator.patch).

These three files describe a projection on the exact #151 commit. Their [tree records](format/trees.json) and all 426 Servo result files were checked. A [separate trial](main-09369a2.txt) on the proposed merge with main at `09369a2` also applied cleanly and preserved the same results tree. Recheck the final heads on the agreed main in dependency order.

## Engine review and testing order

[Reconstruct the scratch tracker](../linux-replay-823-weak-first/README.md) with the original or formatted profile. The [review map](order.csv) records the private PR for each stage. Start with the ten Acid3 changes through `zerometrics`. Use both parser and document patches in #83 together. The SVG text count uses the existing interfaces. Skip the superseded object URL and SVG rectangle changes already covered by the parent.

The six layout changes end at `nooverflow`. Fourteen more changes reach `nameditem` in #156. Use #154 for embedded SVG root layout. The discarded stylesheet broke inherited lengths. Apply [#163](https://github.com/jonathanKingston/browser-engine-experiments/pull/163) before [#158](https://github.com/jonathanKingston/browser-engine-experiments/pull/158), then #159, #160 and #161. This lets a removed element be collected even when its collection stays alive. The earlier Linux history put the cursor change last. The [tree comparison](order.json) and [replay receipt](receipt.json) verify identical final trees in both orders. Intermediate trees require fresh measurements. This replay contains 35 steps and ends at **wdcaret**.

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

Require two clean numbered 100/100 scores on one release binary. Inspect the visual reftest separately. Record the actual reference and test hashes, pixel count, viewport and font settings.

Repeat at `wdcaret` with a new evidence directory. [The offline pixel verifier](visual-kit/README.md) checks both screenshot hashes before attributing counts to a WPT report. The Mac may use different fonts or metrics.

### Matched WPT batches

Keep the same resources, settings, clean WPT revision and original expectations throughout. Save the exact executable digest, raw results and logs for each batch.

| Checkpoint | Launch list | Matched comparisons |
| --- | ---: | --- |
| `argumentobjectroot` | [2,759](urls/run-argumentobjectroot.txt) | Parent for Acid3 and the full series |
| `zerometrics` | [2,442](urls/run-zerometrics.txt) | [436 Acid3 and regression controls](urls/acid-all.txt) and the next baseline |
| `nooverflow` | [2,284](urls/run-nooverflow.txt) | [2,026 layout checks](urls/layout-all.txt) and the next baseline |
| `wdcaret` | [2,759](urls/run-wdcaret.txt) | [2,284 focused checks](urls/features-all.txt) and [2,759 end to end](urls/combined-all.txt) |

The [additional 169 controls](urls/parent-only-controls.txt) only need the outer two endpoints. Both already include [86 collection, stream and WebDriver checks](urls/collection-plus-followup.txt). Compare every shared URL, including assertions on partially failing pages. Record crashes, lost passes, errors, missing assertions and timeouts separately from gains. For each new loss run the affected URLs twice more on both exact builds with fresh profiles before accepting the change. Keep focused results separate from full-run scores.
