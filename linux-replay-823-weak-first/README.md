# Linux sources with the weak cursor before collection identity after private stage 823

Use the private [#151 commit](https://github.com/jonathanKingston/browser-engine-experiments/commit/304af78bedc92582be6097c8a137e8bb21a2ca07) through **argumentobjectroot** first. The overlay adds 35 unnumbered changes in the following order and ends at **wdcaret**. The [private Linux reference](https://github.com/jonathanKingston/browser-engine-experiments/commit/0f20f5abdbf442c0c4ea5037365003bcb099e301) places the cursor change last. It contains no test reports or new scores. Keep prior evidence separate.

1. **Acid3** — screenmedia, iteratorremoval, xmlbytes, iframesvg, htmlpop, objectchild, objectdocs, xmlmatch, textcount, zerometrics.
2. **Layout** — flexbreaks, columnrepaint, columnslice, rootgroup, areainset, nooverflow.
3. **Browser and style changes** — httpstatus, singleoption, objectname, visibleanchor, validanchor, floatcolumns, clearcolumns, flexlines, filtercss, classcss.
4. **Object sizing and DOM** — objectsize, svgobjectbox, embedname, nameditem.
5. **Collection lifetime, streams and WebDriver** — weakcursor, namedidentity, pipechunks, wdactive, wdcaret.

## Why the final five changes use this order

Apply [weakcursor](servo/linux-local/weakcursor-servo.patch) immediately after nameditem. It makes the cached element in HTMLCollection weak, avoiding retention of detached subtrees through that cursor. [namedidentity](servo/linux-local/namedidentity-servo.patch) then caches live collections by name on Document. The cursor change leaves the cache of names and collections intact. The remaining changes touch separate stream and WebDriver files.

The private reference order after nameditem is **namedidentity, pipechunks, wdactive, wdcaret, weakcursor**. Both orders reached identical final source trees in each profile. Earlier intermediate trees differ, so the previous comparisons stay with their recorded order. Measure the reordered intermediates separately if those boundaries matter. To reproduce the complete source with this package, select **wdcaret**. Selecting weakcursor here stops before collection identity.

## Create a scratch tracker

Use Python 3.10 or later and Git. Set **payload** to this directory, **private_git** to a local Git repository containing the exact #151 commit and **scratch** to an existing directory outside the repository and payload. Verify the digest of SHA256SUMS against a trusted copy first. Use **original** for a direct #151 replay or **formatted** for the matching #63, #67 and #75 source projection.

    (cd "$payload" && shasum -a 256 -c SHA256SUMS)
    profile=original
    new_tracker="$scratch/tracker-$profile"
    python3 -IB "$payload/rebase.py" --tracker "$private_git" \
      --profile "$profile" --out "$new_tracker"
    (cd "$new_tracker" && shasum -a 256 -c SHA256SUMS)
    shasum -a 256 "$new_tracker/servo/pins.json"

The tool reads Git objects at the pinned commit regardless of the current branch. It reconstructs the formatted source files in a disposable index when requested. No additional formatting checkout is needed. Both modes require a fresh destination and verify the private inputs, the selected patch files and the complete output tracker digest. Only browser metadata needed by the existing scripts accompanies the preserved private pins.

## Replay source in a fresh directory

Set **sources** to a directory of local Git repositories named servo, stylo, taffy, csp, keyboard-types, xml5ever, usvg and html5ever. Each must contain the revision in the generated servo/pins.json. Keep html5ever and xml5ever separate. The additional html5ever pin is d7232d746d3112f08926d169591576bd12fe2fdf.

    python3 -B "$new_tracker/scripts/replay_servo.py" \
      --sources "$sources" --through wdcaret --out "$scratch/source-$profile"

The pinned runner checks each full source tree. Select an earlier endpoint by name if needed. Use separate output paths for different histories. Leave the original checkouts, existing reports, WPT revision and references intact. This step performs no engine build or browser testing.

## Verify the selected history

| Profile | Servo at argumentobjectroot | Servo at wdcaret |
| --- | --- | --- |
| original | e584245a0effcc352f5a37f9e8c96312272146e9 | a383be3e31c5ba293082b2d384402813684e9e69 |
| formatted | 26a1775aad6c7db894c4a30be6dab33aeb95d41e | 026fc2d7f220fb6e530b3534e226edb80265994e |

The expected SHA-256 values of the generated servo/pins.json are

- **original** – 7c4835903fc348d7e60def97072c2d6a916e1dd4f176417be7ea2cbac3e88af6
- **formatted** – aa4c1f850a4f8521b61467a9e0f1728466c7846a61f9b6c7ea1d399b2f65f72b

[manifest.json](manifest.json) records the private tracker tree, projected source tree and patch provenance for each profile. The formatted input matches the source subset of tracker tree 9ddbd48deb8e10f758ef9742d7c2fdf98fcee501. The partial projection only updates files needed for source replay. The projection patch is applied automatically. Each profile selects 37 Linux patches. The two profile-specific layout variants differ only in their Git headers. Inspect the generated source.json and prefixes.json for each transition and every repository tree, including the paired changes in filtercss and classcss. These local stages leave the published numbering unchanged.
