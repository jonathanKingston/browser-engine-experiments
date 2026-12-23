# The pending patches together

This run measured the 115 patches in `servo/pending` at `1a09b917a2` as one build. The series then ended at `serviceworkers`. The [saved pair](../results/combined/pending.json.xz) covers all 128,648 URLs on both builds, with Servo `875075355c`, WPT `c154e12b61`, experimental features and dummy media. It ran on Linux x86_64, so its totals don't belong with the macOS full runs. The snapshot stayed fixed while other patches landed. Of the 115 patches, 93 have landed since.

| Build | Pages passed | Chrome and Safari set | Timeouts | Crashes |
|---|---:|---:|---:|---:|
| `serviceworkers` | 102,894 | 87,657 | 1,689 | 7 |
| With 115 patches | 103,411 | 88,086 | 1,571 | 4 |

The pair gained 593 pages and lost 76. Both builds then ran all 815 pages with a changed result twice more, in opposite orders. Every repeat reproduced 581 gains and 67 losses. Of the 130 pages that stopped timing out, 124 did so every time. Neither of the two new crashes came back. One was a service worker left over from an earlier trusted-types page, which also crashes the build without the patches.

## The 67 losses

Three more runs of the combined build each switched off one suspect. A page is counted under the switch that made it pass again.

| Cause | Pages | What happens |
|---|---:|---|
| `fontconfigaliases` | 31 | Without Arial or Helvetica, SVG text drew nothing and a blank page matched a blank reference. The text now draws and shows failures that were already there. All but `word-break-break-all-005.html` also fail in the macOS full run. |
| `csszoom` | 22 | Script reads scaled values, or a zoomed frame reports the wrong viewport. See [CSS zoom](css-zoom.md). |
| `maskimage` | 6 | `mask-clip: no-clip`, block-in-inline splits, image orientation and a layer that fails to load |
| Not switchable | 8 | See below |

Four of the last eight are also false passes. The two `corner-shape` pages compare an unsupported property with a `polygon()` clip that used to be ignored. `canvas-filter-object-turbulence.html` and `edit-context-canvas-caret.tentative.html` use APIs Servo lacks. Reading their sources, the reference changed and the test did not. No build without the patch has confirmed these four.

The other four are regressions. `row-008.html` is the known cost of [`flexmincontent`](single-line-flex-min-content.md). `view-transition-name-is-backdrop-filter-root.html` and `backdrop-filter-backdrop-root-animation-in-effect.html` need more triggers for a backdrop root. `pointerevent_touch-action-span-none-test_touch.html` no longer scrolls where it should. `touchactionboxes` fixes that one and one of the two pointer event timeouts below. See [the adapted patches](patches-adapted-from-open-servo-pull-requests.md).

## Timeouts, errors and assertions

Seven pages time out only with the patches, in every run. Two wait on a mask that is still loading, two are pointer event pages, and three are WebCodecs flush pages. Another 21 pages change to `ERROR` every time. None of them passed before. Nineteen are WebCodecs pages that now reach the dummy media backend, which has no codecs.

Some pages lost assertions without losing a pass. The ones with no switch above are eight in `nested-query-containers.html`, two in `cross-origin-objects.html` and one in COEP `require-corp.https.html`. Two in `signatures/tentative/inline.html` passed only because scripts inside SVG never ran.

## The estimate

The dashboard uses only the changes that every repeat reproduced. They replace the separate results of the 115 patches in the estimate with pending patches. Later patches keep their own results.

The estimate for landed patches still adds up separate results. It includes about 165 WebCodecs pages measured with real media, which a dummy-media run cannot pass. That is why this estimate removes some pages the landed one counts.

## Combining the patches

Nine patches needed more than a clean apply. Six merged automatically: `parserregistry`, `querytransition`, `offlinesuspend`, `animationdependencies`, `maskimage` and `svgclip`. Three needed a choice, and each kept both sides:

* `pseudosibling` and `pseudosiblings` fix the same bug with separate flags in Stylo. One of them can probably go.
* `disconnecterrors` and `audiocompressor` add neighbouring code to `audionode.rs`.
* `clippolygon` conflicts in the imports of `display_list/mod.rs`.

`clippolygon` also needed the request argument that `imageurlmodifiers` adds. The landed `clippolygon` has the same fix.

To replace this run, build both trees, then save full runs and at least one repeat of every changed page:

```sh
python3 scripts/servo_combined.py --save build.json --before before-?.json --after after-?.json --repeat before-again.json after-again.json
python3 scripts/servo_combined.py --summary
```

`build.json` names the base stage, the `main` commit, the combined trees and the patches applied. Remove `servo/results/combined` after the next full run that includes these patches.
