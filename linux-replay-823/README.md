# Linux sources through nameditem after private stage 823

Use the private [#151 commit](https://github.com/jonathanKingston/browser-engine-experiments/commit/304af78bedc92582be6097c8a137e8bb21a2ca07) through **argumentobjectroot** first. The overlay adds 30 unnumbered changes in the following order and ends at [#156](https://github.com/jonathanKingston/browser-engine-experiments/commit/86b5150a188ac89420948106797d40b80eb57bd2). It contains no test reports or new scores. Keep prior evidence separate.

1. **Acid3** — screenmedia, iteratorremoval, xmlbytes, iframesvg, htmlpop, objectchild, objectdocs, xmlmatch, textcount, zerometrics.
2. **Layout** — flexbreaks, columnrepaint, columnslice, rootgroup, areainset, nooverflow.
3. **Browser and style changes** — httpstatus, singleoption, objectname, visibleanchor, validanchor, floatcolumns, clearcolumns, flexlines, filtercss, classcss.
4. **Object sizing and DOM** — objectsize, svgobjectbox, embedname, nameditem.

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
      --sources "$sources" --through nameditem --out "$scratch/source-$profile"

The pinned runner checks each full source tree. Select an earlier endpoint by name if needed. Use separate output paths for different histories. Leave the original checkouts, existing reports, WPT revision and references intact. This step performs no engine build or browser testing.

## Verify the selected history

| Profile | Servo at argumentobjectroot | Servo at nameditem |
| --- | --- | --- |
| original | e584245a0effcc352f5a37f9e8c96312272146e9 | 0320461c4c44c684952919205e5488d17ed1161f |
| formatted | 26a1775aad6c7db894c4a30be6dab33aeb95d41e | db5d2d92eae8458ac5d23b0e8c25948e44e61832 |

The expected SHA-256 values of the generated servo/pins.json are

- **original** – 6be5e5ad90042b48bf2da3817058bdfbddd53c6ed8a11e8c0f1a9c65e51e62a9
- **formatted** – f640813e3f19aba612b664e3621d08e7b020ce2b6d99fdd6f520663e13e6fa4e

[manifest.json](manifest.json) records the private tracker tree, projected source tree and patch provenance for each profile. The formatted input matches the source subset of tracker tree 9ddbd48deb8e10f758ef9742d7c2fdf98fcee501. The partial projection only updates files needed for source replay. The projection patch is applied automatically. Each profile selects 32 Linux patches. The two profile-specific layout variants differ only in their Git headers. Inspect the generated source.json and prefixes.json for each transition and every repository tree, including the paired changes in filtercss and classcss. These local stages leave the published numbering unchanged.
