# 184 pending patches together at stage 1299

This run measured every patch in `servo/pending` at `002853d321` as one build, on top of stage 1299, `opfssync`. Both sides are new full runs on the same Mac, with Servo `875075355c`, WPT `c154e12b61`, experimental features and dummy media. The [saved pair](../results/combined/pending.json.xz) covers all 128,648 URLs. It replaces the [run of 63 patches at stage 1210](pending-together-stage-1210.md).

| Build | Pages passed | Chrome and Safari set | Timeouts | Errors | Crashes |
|---|---:|---:|---:|---:|---:|
| `opfssync` | 105,588 (82.08%) | 89,422 (93.95%) | 1,288 | 1,626 | 2 |
| With 184 patches | 106,509 (82.79%) | 90,103 (94.66%) | 1,281 | 1,608 | 2 |

The first runs gained 941 pages and lost 20. Both builds then ran all 1,161 pages with a changed result twice more, in opposite orders. Every repeat reproduced 932 gains and 11 losses. Of those, 684 gains and five losses are pages that Chrome and Safari both pass. The two crashes are the same pages on both builds.

The patches' own comparisons name 916 gained pages. This run gained 897 of them, and 11 more already passed at stage 1299. The other eight [still fail](#claimed-gains-that-still-fail). The comparisons name 26 lost pages, and nine of those were lost here. Another 35 repeated gains are in no comparison.

## The losses

Pages with a lost pass or assertion also ran six times on each build, with a new browser for every page. All 11 passed every time without the patches. With them, ten never passed and `clients-get-cross-origin` passed twice. An asterisk marks pages that Chrome and Safari both pass.

| Patch | Page | Cause |
|---|---|---|
| `navigationcorp` | Five variants of `anonymous-iframe/embedding.tentative`, two of them\* | [They expect `<iframe credentialless>`](pending-assertion-losses.md), which Servo ignores. |
| `linkheadermodulepreload` | `link_header_modulepreload_deny` | [It expects `Connection-Allowlist`](headers-modules-and-canvases.md), which these builds lack. It passed because Servo never made the request. |
| `linkheaderprefetch` | `link_header_prefetch_as_document_deny`\* | The same |
| `emptyselect` | `contain-layout-select-001.tentative` | It hides the arrow with `appearance`, which Servo doesn't support. |
| `locationhandling` | `scripted_click_location_assign_during_load` | It expects a scripted click to add a history entry, which the specification doesn't do. |
| `layoutimageload` | `service-workers/service-worker/clients-get`\*, `clients-get-cross-origin`\* | [The tests have a race](#the-service-worker-pages), which the patch makes them lose more often. |

The first nine were already in the patches' own comparisons. The two service worker pages were in none of them.

### The service worker pages

Each frame in these tests posts a message as soon as a fetch finishes. The parent starts to listen only after the frame's `load` event, so an earlier message is lost and the test times out. `layoutimageload` lays out the page once more before `load`, which gives the message more time to win. New browsers ran both pages:

| Build | Runs passed |
|---|---:|
| 184 patches | 13 of 20 |
| 184 patches without `layoutimageload` | 20 of 20 |

The race is there without the patch too. One of 24 runs failed on a build of the 132 patches before it.

`layoutimageload` landed with a fix. It skips the layout in a document without author styles, `background` attributes or inline SVG, because nothing there can ask layout for an image. The frames in these tests have none of those. At stage 1561, `quirksbodyscroll`, `clients-get` passed 23 of 24 runs and `clients-get-cross-origin` all 24. Stage 1504 also fails about one run in 20. A frame with styles can still lose the race more often.

### Other results

With `webdriverwidgetroot`, `emptyselect` no longer loses `get_element_shadow_root/get.py`.

The other nine lost pages are not repeatable losses. Five passed all six rounds on both builds. `text-transform-upperlower-103`, `dragenter-dragleave-related-target`, `execution-timing/077` and `for-await-resolution-and-error.test262` are unstable on both.

Five assertions were lost every time in pages that failed on both builds. Each is also in one comparison:

| Patch or batch | Page | Assertion |
|---|---|---|
| `gridblockside` | `grid-self-baseline-two-dimensional.html` | `.grid 7` |
| `renderedlegend` | `baseline-source-last-002.html` | `.target > * 17` |
| `indexedsetter` | [`HTMLCollection-supported-property-indices.html`](media-elements.md) | Deleting an indexed property |
| `emptyselect` | `event-propagate-disabled.tentative.html` | A click on a disabled `select` |
| `mediaduration` | `track-active-cues.html` | No active cues after unloading |

An [earlier check](media-elements.md) found that the last one passes at random. Here it passed all six rounds without the patches and none with them.

## Timeouts

Of 29 new timeouts, 28 came back every time.

| Pages | Patch or batch | Cause |
|---:|---|---|
| 10 | `mediaduration`, which includes `iframeallow` | [The tests stopped at once without `iframe.allow`](media-elements.md). They now wait for something that is still missing. |
| 12 | `iframeallow` for the one page traced, probably the rest | Other permissions policy tests. `usb-allowed-by-permissions-policy-attribute` starts to time out in the build that adds the patch. |
| 2 | `offscreentransfer` | [The canvas `paint` event is missing](headers-modules-and-canvases.md). |
| 1 | `wasmmoduleclone` | [Servo has no cross-origin isolation](headers-modules-and-canvases.md). |
| 1 | `rtctransports` | [The handover needs a second DTLS association](webrtc-data-channels.md). |
| 2 | `layoutimageload` | The two service worker pages above |

## Claimed gains that still fail

These pages pass in a comparison but fail in every run with all the patches. They also fail in every build of part of the series, so no later patch undoes them.

The `quirksbodyscroll` comparison came from Linux. A new one on macOS, on stage 1522, gains `clip-path-union-trailing-moveto`. `shapeimage` gained `shape-image-029` there too, but it left the batch because the pending `shapeoutsideimage` does the same. `plaintextalign` left for `bidiplaintext`. It did not gain `dir_auto-pre-mixed`. `text-overflow-027` differs from its reference by two pixels at the edge of the ellipsis. The other three were not looked at.

| Batch | Pages |
|---|---|
| `quirksbodyscroll` | `text-overflow-027`, `text-overflow-028`, `text-overflow-029`, `line-clamp-with-text-overflow-string-003`, `clip-path-union-trailing-moveto`, `shape-image-029`, `dir_auto-pre-mixed` |
| `adoptedstylesheets` | `CSSStyleSheet-constructable-concat`, which timed out before and now fails |

## Combining the patches

170 patches applied cleanly, five merged without a conflict and nine needed a merge by hand. Six of the nine only add code or imports at the same place as another patch, so the build keeps both sides.

| Patch | What the merge did |
|---|---|
| `gridrepeatlimits` | Kept its grid basis, with the `resolve_inline` call from `ratiolimits` |
| `svgclipshapes` | Kept its clip code. Its copy of the transform code is gone, because `svgcomputedtransform` moves it. |
| `wasmmoduleclone` | Added both sides. It no longer applied to stage 1299 alone, after the file system stages. |

Three pairs apply cleanly and then fail to compile, so `land_servo.py --check` does not find them:

| Patches | Clash |
|---|---|
| `canvaslang`, `measuredirection` | `find_anchor_point_for_line_of_text` gains a parameter, and a new call does not pass it. |
| `gridrepeatlimits`, `ratioitem` | `inline_content_sizes` in `flexbox/layout.rs` does the same. |
| `wasmmoduleclone`, `rtccertificateclone` | Both use the clone tag `0xFFFF801B`. |

`canvaslang`, `gridrepeatlimits` and `wasmmoduleclone` have landed since. `rtccertificateclone` already uses another tag. `measuredirection` and `ratioitem` still have the old calls, so they need a rebase before they compile on stage 1504.

`rtclibwebrtc` was built with its feature off, which is the default.

## Since the run

`main` had moved to stage 1504 when this note was written. Of the 184 patches, 65 have landed and 119 are pending. Of those, 103 are as measured and 16 have changed. Another 78 entries were parked after `002853d321` and were not measured. Stages 1505 to 1522 then landed 18 of the 119, on the evidence of this run. Stages 1523 to 1561 landed 39 of the 41 in the `quirksbodyscroll` batch, rebased and measured again. Stages 1563 to 1724 land another 49, refitted and measured again, which leaves 11 pending. The dashboard uses the changes that every repeat reproduced and keeps the separate results of the patches this run did not cover.

## Replacing this run

Build both trees, then save full runs and at least one repeat of every changed page:

```sh
python3 scripts/servo_combined.py --save build.json --before before-?.json --after after-?.json --repeat before-again.json after-again.json
python3 scripts/servo_combined.py --summary
```

`build.json` names the base stage, the `main` commit, the combined trees and the patches applied. Remove `servo/results/combined` after the next full run that includes these patches.
