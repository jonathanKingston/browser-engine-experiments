# Private follow-up replay through objectsize

This package contains the first eleven Linux follow-up changes, through [private #153](https://github.com/jonathanKingston/browser-engine-experiments/pull/153). It includes all twelve patch files from the preceding classcss package unchanged and adds one Servo patch. It requires the sixteen changes in linux-replay-819 through nooverflow.

The [object sizing change](servo/linux-local/objectsize-servo.patch) publishes the natural size of an SVG child without duplicating the root binding and imports from private stage 597. It retains the existing animation clock and the matching tracing arm. The original Servo patch and the reconciled patch have separate SHA-256 values in the manifest.

| Parent at stage 819 | Servo after objectsize |
| --- | --- |
| Original | d61691a5452333fa31c48131208d98cecd55fe12 |
| Formatted | 44b2d9e61e2a57d5d6f74cd31a0db01380a759b9 |

Use the [manifest](manifest.json) for the exact source hashes. Earlier Linux sources through **objectsize** were checked against [the private review commit](https://github.com/jonathanKingston/browser-engine-experiments/commit/d6f68a7dd952d61f5cdbec6d897769419d3db32f). This package adapts them to the original and corrected 819 histories. The new trees require fresh measurements on the chosen host.

The selectable endpoints in order are httpstatus, singleoption, objectname, visibleanchor, validanchor, floatcolumns, clearcolumns, flexlines, filtercss, classcss, objectsize.

## Replay one prefix offline

Set absolute paths for **payload** (this directory), **manifest16** (linux-replay-819), **tracker** (the separate output of that package through nooverflow), **sources** (the pinned local Git repositories, including html5ever) and **proposed** (a new directory outside the inputs).

    (cd "$manifest16" && shasum -a 256 -c SHA256SUMS)
    (cd "$payload" && shasum -a 256 -c SHA256SUMS)
    python3 -I -B "$payload/extend.py" --linux-replay "$manifest16" \
      --tracker "$tracker" --sources "$sources" \
      --through objectsize --out "$proposed"
    (cd "$proposed" && shasum -a 256 -c SHA256SUMS)

Choose any named endpoint above. Each run requires a fresh output path and explicit endpoint. Replace the sources option with --replay "$staged" to use clean repositories already staged at the input tracker tip. To continue from a previous selection, supply its generated tracker and corresponding sources.

Use the matching 819 parent package first on a later private series. The first 819 stages must match a known source profile. Before adding features, the tool verifies subsequent private changes and all sixteen Linux prerequisites. It checks earlier matches against their original positions and verifies that the changes remain present. Any overlapping, ambiguous or incomplete change stops replay. It exports exact Git headers on the new parent and verifies each adjacent tree by reversing and applying the changes.

The private SVG presentation mapping already supplies four filter attributes. The filter step relies on that source and updates only Stylo and usvg. A change to the shared SVG mapping source needs a new review. The Linux priority-hint duplication is excluded. The private parent already implements that support.

Inspect source.json, prefixes.json, target.txt and servo/pins.json. The output keeps earlier pin records, excludes archived reports and adds no browser results. Keep existing evidence, WPT, preferences and reference files fixed for the comparison. Run a separate formatting check and fresh matched build and measurements before attributing any result.
