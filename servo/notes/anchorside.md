# Four Servo fixes at stages 895–898

Each stage addresses one of the [four reported pages](../../crashes/README.md#servo-panics). The author verified the examples on Linux. On macOS arm64 we checked the resulting CSS and DOM state for all four examples, then compared each build with its immediate predecessor after `hoverretarget`. None of these comparisons lost a passing page or introduced a crash, timeout or error.

| Stage | URLs | Passed before | Passed after |
|---|---:|---:|---:|
| [anchorside](../results/focused/anchorside.json.gz) | 706 | 395 | 395 |
| [keyframesappend](../results/focused/keyframesappend.json.gz) | 529 | 420 | 420 |
| [fontfeaturerule](../results/focused/fontfeaturerule.json.gz) | 888 | 617 | 617 |
| [toggleattribute](../results/focused/toggleattribute.json.gz) | 942 | 789 | 790 |

The one lost assertion concerned weight 400 in `at-font-face-font-matching.html`. It passed on both builds in all three [paired repeats](../results/batches/keyframesappend-fontfeaturerule-webcodecs-control-1.json.gz). The one gained page, `moveBefore-range-iframe-crash.html`, changed from TIMEOUT to PASS. It also passed on both builds in all three [repeats](../results/batches/fontfeaturerule-toggleattribute-webcodecs-control-1.json.gz). Neither change repeated in isolation. Both builds in the final pair recorded a crash on `multiple-append-mutated-in-unload.https.html`.

## Earlier comparisons

The Mac measurements before WebCodecs remain available for [anchorside](../results/batches/pre-webcodecs-anchorside.json.gz), [keyframesappend](../results/batches/pre-webcodecs-keyframesappend.json.gz), [fontfeaturerule](../results/batches/pre-webcodecs-fontfeaturerule.json.gz) and [toggleattribute](../results/batches/pre-webcodecs-toggleattribute.json.gz).

Both apparent gains varied. In the main comparisons, `font-feature-settings-descriptor-01.html` and `iframe-document-preserve.window.html` gained a pass. In three [isolated font repeats](../results/batches/keyframesappend-fontfeaturerule-control-1.json.gz), both builds passed every time. In ten [iframe repeats](../results/batches/fontfeaturerule-toggleattribute-control-1.json.gz), the page passed 9 times before and 7 times after. The cross-origin iframe assertions varied between runs. These results do not establish a gain from the patches. The last comparison recorded `CRASH` on `multiple-append-mutated-in-unload.https.html` after about 22 seconds on each build.

The [earlier Mac series](https://github.com/jonathanKingston/browser-engine-experiments/commit/58866eef3bded7e2ade4556ba7f950864bf82ebd) followed `actionsource`. It used stages 883–886. The earlier pairs are saved in `results/batches/pre-hover-228-*`. Its two apparent gains, on ligatures and an iframe move, passed on both builds in three isolated repeats. There is one copy of those identical comparisons for [fontfeaturerule](../results/batches/keyframesappend-fontfeaturerule-repeat.json.gz) and one for [toggleattribute](../results/batches/fontfeaturerule-toggleattribute-repeat.json.gz).

The original Linux x86_64 pairs used the earlier branch after `iteratorremoval` at stage 848. The links below preserve those reports.

| Stage | Compared with | URLs | Changed |
|---|---|---:|---|
| [`anchorside`](../results/batches/linux-228-anchorside.json.gz) | `iteratorremoval` | 706 | `anchor-inline-box-vrl.html` lost five assertions |
| [`keyframesappend`](../results/batches/linux-228-keyframesappend.json.gz) | [`anchorside`](../results/batches/linux-228-anchorside.json.gz) | 529 | `getComputedStyle-inset-inline-containing-block-vertical.html` lost one |
| [`fontfeaturerule`](../results/batches/linux-228-fontfeaturerule.json.gz) | [`keyframesappend`](../results/batches/linux-228-keyframesappend.json.gz) | 888 | `at-font-face-font-matching.html` lost five and gained five. `font-feature-settings-descriptor-01.html` failed. |
| [`toggleattribute`](../results/batches/linux-228-toggleattribute.json.gz) | [`fontfeaturerule`](../results/batches/linux-228-fontfeaturerule.json.gz) | 942 | `iframe-document-preserve.window.html` gained one |

* The anchor page depends on the rest of the directory. In three more runs of all 564 anchor position URLs, it lost all five assertions once on each build.
* We repeated the other pages six times on each build. The computed style, font matching and iframe pages varied on both. The descriptor page passed every time.
