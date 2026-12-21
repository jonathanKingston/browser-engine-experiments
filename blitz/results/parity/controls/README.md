# Combining CSSOM, crash and table fixes

The combined build passed **24,803 of 68,026** reported URLs, up 381 from the six coverage follow-ups. It gained 383 passes and lost two. The set shared by Chrome and Safari gained 298 net passes. The 732 table URLs reached 648 passes, compared with 663 for Ladybird. See the [running scores](../progress.md) and [individual losses](../losses.csv).

## Reproduce

Run from the repository root with the engine and full WPT caches described in the [coverage experiment](../../coverage/README.md).

```sh
python3 scripts/replay_parity.py --out .runs/combined --through controls --focused --full
```

Without the last two flags the command only builds the staged source trees. Use a fresh output directory for each replay. The [manifest](stages.csv) records the Blitz tree, tracked Stylo files, selected URL list and before and after result digests for every step. When the next selection is a subset, the previous after-result supplies its baseline. Each [compressed selection](../focus/) is a sorted list of exact URLs including query variants. The script runs the full suite once, at the end.

The [changes](changes.csv) include intermediate regressions. Instance zero is the URL. Positive numbers distinguish repeated assertions with the same name. The before and after digests include all results, including repeated assertions in their original order.

## What changed

* Retaining the original stylesheet makes detached rules usable. The local counter descriptor setter needs the same retained handle. This step gained 26 URLs and 1,029 assertions on 1,339 tests. Drop the adapter together with the local setter or once upstream supports retained sheets.
* Detached template contents no longer install document styles. Clones keep independent stylesheet ownership. Keep the clone guard until cloning an active owner cannot unload the source sheet.
* WindowProxy, event dispatch, scroll alignment and focus reuse the crash and scroll fixes. Image properties now belong to the matching HTML interfaces. Image buttons and lazy requests share source selection with the earlier embedded-image work. The lazy queue contains only deferred requests. Drop these adaptations when the crash and image stacks compose without them.
* Row sizing replaces the earlier spanning-height adjustment. The table patches reuse the original Servo-derived code and notices. The replay skips only files that conflict with earlier replaced-element, caption, first-letter or embedded-image changes. The adapters supply the merged files. The inherited zero-rowspan logic already handles growing cells.
* The orphan track patch gives empty rows and columns the current anonymous wrapper as layout parent. It resolves three intermediate crashes in the fieldset, legend and button tests. The following control patches handle shrink-wrapping and HTML display rules before anonymous box generation.
* The minus sign in the tracks step reverses the previous background-image implementation before applying track-sized backgrounds. Four references temporarily failed. The next step restores the full background color under spanning cells while retaining track-relative image sizing. Keep these patches together until the same cases pass upstream.

## Remaining differences

All seven initial crashes cleared. Three URLs pass, three report ordinary assertion failures, and the text selection test `selection-start-end.html` now times out. The full run had 3,556 timeouts, down from 3,560.

Two URLs previously passed because a style in an inert template affected the whole document. The shadow keyframes test and partial template update test now fail. The latter also accounts for one lost assertion. Both need their respective template semantics. The other lost assertion is the button in `compat/webkit-box-item-shrink-001.html`. A shrink-wrapped button has an intrinsic minimum width, and the engine does not implement the legacy flex sizing expected by that case. The earlier coverage losses are tracked separately.
