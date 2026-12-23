# 63 pending patches together at stage 1210

This run measured every patch in `servo/pending` at `fc4a71d721` as one build, on top of stage 1210, `svgimagesize`. The base is the saved [full run at that stage](../README.md#full-run-through-stage-1210). The [saved pair](../results/combined/pending.json.xz) covers all 128,648 URLs. Both runs used the same Mac, Servo `875075355c`, WPT `c154e12b61`, experimental features and dummy media. It replaces the [Linux run of 115 patches](pending-together.md).

| Build | Pages passed | Chrome and Safari set | Timeouts | Errors | Crashes |
|---|---:|---:|---:|---:|---:|
| `svgimagesize` | 104,767 (81.44%) | 88,783 (93.28%) | 1,360 | 1,779 | 1 |
| With 63 patches | 105,053 (81.66%) | 88,956 (93.46%) | 1,380 | 1,657 | 1 |

The first runs gained 300 pages and lost 14. Both builds then ran all 517 pages with a changed result twice more, in opposite orders. Every repeat reproduced 295 gains and five losses. Of the repeated gains, 179 are pages that Chrome and Safari both pass. None of the repeated losses are. The one crash is the same page on both builds.

The patches work together much as they did apart. Their own comparisons and URL lists name 296 gained pages, and 286 of those were gained here. Nine of the other ten already passed at stage 1210. `fetch/http-cache/credentials.tentative.any.html`, from the `authcache` batch, still fails. Nine repeated gains are in no comparison.

## The five losses

Pages with a lost pass or assertion also ran six times on each build, with a new browser for every page. These five passed every time without the patches and failed every time with them.

| Patch | Page | Cause |
|---|---|---|
| `capturedeviceids` | `MediaDevices-enumerateDevices-not-allowed-camera`, `MediaDevices-enumerateDevices-not-allowed-mic` | [They passed because the list was always empty](media-capture.md). |
| `locationhandling` | `scripted_click_location_assign_during_load` | It expects a scripted click to add a history entry, which the specification doesn't do. |
| `emptyselect` | `contain-layout-select-001.tentative` | It hides the arrow with `appearance`, which Servo doesn't support. |
| `emptyselect` | `webdriver/tests/classic/get_element_shadow_root/get.py` | WebDriver returns the browser's own shadow tree, see below. |

The first four were already in the patches' own comparisons. The WebDriver page was in none of them. It checks that an empty `select` reports no shadow root. The patch builds the internal tree for an empty `select`, and `handle_get_element_shadow_root` returns any shadow root without checking whether it is internal. That gap is older than the patch. No build has confirmed a fix.

Four assertions were lost in pages that failed on both builds. Three failed in every repeat with the patches: one each from `emptyselect`, `capturedeviceids` and [`indexedsetter`](media-elements.md). The fourth, in `track-active-cues.html`, [passes at random](media-elements.md).

The other nine lost pages are not repeatable losses. Six passed all six rounds on both builds. `for-await-resolution-and-error-agen.test262.html`, `send-redirect.htm` and `mousemove-between.html` are unstable on both. In 18 rounds the last one passed 8 times without the patches and 3 times with them.

## Timeouts

Of 30 new timeouts, 28 came back every time. None of those pages passed before.

| Pages | Patch | Cause |
|---:|---|---|
| 22 | `iframeallow` | The tests stopped at once without `iframe.allow`. They now wait for something that is still missing. |
| 4 | `canvascapture` batch | `picture-in-picture/mediastream.html` now has `captureStream()`. In the other three a test's cleanup failed and ended the page. The page now goes on to a later test, which times out. |
| 1 | `authcache` batch | `reporting-report-to-must-be-string.https.window.html` also timed out in the batch's own comparison. |
| 1 | Not traced | `localstorage-about-blank-3P-iframe-opens-3P-window.partitioned.html` |

The patch for the 22 pages comes from the pages' own error messages and test sources. No build without `iframeallow` has confirmed it.

## Combining the patches

62 patches applied cleanly. `markerrestyle` conflicts with `svgtransformredraw` in `components/layout/traversal.rs`. Both add code after `recalc_style_at` and change the imports. The build kept both, with the SVG check first. Whichever lands second needs the same merge.

`rtclibwebrtc` was built with its feature off, which is the default.

## Since the run

`main` moved to stage 1290 during the run. Of the 63 patches, 24 have landed, 36 are pending as measured, and `medialazy`, `svgctm` and `svgtransformredraw` have changed. Patches parked after `fc4a71d721` were not measured. The dashboard uses the changes that every repeat reproduced and keeps the separate results of the patches this run did not cover.

## Replacing this run

Build both trees, then save full runs and at least one repeat of every changed page:

```sh
python3 scripts/servo_combined.py --save build.json --before before-?.json --after after-?.json --repeat before-again.json after-again.json
python3 scripts/servo_combined.py --summary
```

`build.json` names the base stage, the `main` commit, the combined trees and the patches applied. Remove `servo/results/combined` after the next full run that includes these patches.
