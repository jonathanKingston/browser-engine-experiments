# Repeat Acid3 on one Servo build

Use the [replay instructions](README.md#replay-a-patch) to build the selected stage once on Linux or macOS. Keep the replay at that stage and use a clean, full WPT checkout at the revision in [pins.json](pins.json). Stop other jobs using the same WPT ports.

From the tracking repository root, set `STAGE` to the built stage and adjust the two checkout paths if needed.

```sh
out=.runs/servo-pair
wpt=.runs/servo-wpt-tests
python3 scripts/servo_acid3.py --out "$out" --wpt "$wpt" \
  --stage "${STAGE:?Set STAGE to the built stage}" --evidence ".runs/acid3-$STAGE"
```

Use a new evidence directory for each pair. The script checks the staged source trees and runs [the Servo WPT runner](../scripts/servo_wpt.py) twice in sequence. The invocations share one newly generated WPT manifest. Each starts a new browser with [experimental features and temporary storage](https://github.com/web-platform-tests/wpt/blob/c154e12b61df783fb65da501f1b414c4a35db3bb/tools/wptrunner/wptrunner/browsers/servo.py#L99-L122). The script checks the binary's SHA-256 before and after each invocation and verifies the numbered page, visual page and reference against the pinned WPT files.

Read `summary.json` alongside the two raw reports and logs. Each `.sha256` file identifies the executable. The summary records the platform, report hashes, failed test numbers and separate visual outcomes. Numbered confirmation requires two completed harnesses, each passing exactly one instance of every test from `Test 0` through `Test 99`, on the same platform and binary. A visual failure remains a failure even with two perfect numbered runs. Each `.raw.log` holds the screenshots of a failed comparison: `python3 scripts/servo_pictures.py LOG --out DIR` writes the test picture, the reference and their difference, and counts the pixels that differ. [Why the pictures fail](notes/acid-reference-pictures.md) gives the cause on stage 1210. An incomplete or mismatched report invalidates the pair. Keep results from different platforms separate. These focused checks do not change the full WPT scores.

## Citing a saved pair in a review

For a pull request that refers to earlier measurements, you can adapt this example. Keep the review revisions separate from the commit holding the reports.

> **Retained Acid3 evidence for [#75](https://github.com/jonathanKingston/browser-engine-experiments/pull/75)** · [base `3cad71f129b0`](https://github.com/jonathanKingston/browser-engine-experiments/commit/3cad71f129b008868a32e205628fb19e1a3785ed) → [head `0154b4310360`](https://github.com/jonathanKingston/browser-engine-experiments/commit/0154b43103606cbdd7791fad48a1460af8f4dadf)
>
> [Saved pair at `181f897b7009`](https://github.com/jonathanKingston/browser-engine-experiments/blob/181f897b7009425b709e29fe68b672e023bbeb97/linux-results/pair/summary.json) · `zerometrics` · Linux x86-64 · WPT `c154e12b61df` · binary SHA-256 starts with `245484f83275`.
>
> [First run](https://github.com/jonathanKingston/browser-engine-experiments/blob/181f897b7009425b709e29fe68b672e023bbeb97/linux-results/pair/first.json) and [second run](https://github.com/jonathanKingston/browser-engine-experiments/blob/181f897b7009425b709e29fe68b672e023bbeb97/linux-results/pair/second.json) each passed 100/100 numbered tests. Both visual checks **failed**. [Test](https://github.com/jonathanKingston/browser-engine-experiments/blob/181f897b7009425b709e29fe68b672e023bbeb97/linux-results/wpt/acid3.png) and [reference](https://github.com/jonathanKingston/browser-engine-experiments/blob/181f897b7009425b709e29fe68b672e023bbeb97/linux-results/wpt/acid3-ref.png) differed at [635 of 480,000 pixels](https://github.com/jonathanKingston/browser-engine-experiments/blob/181f897b7009425b709e29fe68b672e023bbeb97/linux-results/wpt/comparison.json). The comparison is JSON. No difference image was saved with this pair.
>
> Historical focused result only. No fresh run or change to full WPT scores.

Use full commit IDs in links. Recheck the base and head before sharing. If either moves, or the source trees, WPT pin, executable, platform or run settings change, mark the result **needs revalidation** even if the images match. Check report and image hashes against the saved summary. Mark missing files **missing** and leave unsupported outcomes unverified. For full comparisons use `scripts/servo_full.py --compare` with the recorded process mode and reports. Its checks for matching settings and isolated repeats still apply.
