# Speedometer 3 baseline

Through stage 1143, `querytransition`, the series takes about 9% longer than unpatched Servo on Speedometer 3. The entries of #325 don't slow it down further. 
[Later timings](#which-patches-cause-it) of stage 1299 trace most of the four largest slowdowns to five patches. [Later timings still](#siblinginvalidation) compare stage 1504 with a fix for the largest. [The latest](#four-fixes-together) time four fixes together on stage 1562, where the 32 suites take about 11% longer than unpatched Servo. [Stage 1605](#stage-1605-against-stage-1522) takes 5 to 6% less time than stage 1522, but two suites take 12 to 14% longer. Both are traced to one stage each, and [two later stages](#svgclipinline-and-capsgroupcheck) undo the causes. [Three more suites](#three-more-suites) were then traced. `Editor-CodeMirror` can't be compared, and without it the figure is about 10%.

| Build | Median time per suite, geometric mean of 31 |
|---|---:|
| Unpatched Servo | 258 ms |
| Series through `querytransition` | 282 ms |
| The same series with #325 | 280 ms |
| Chromium 159 | 69 ms |

| Comparison | Time | 95% interval |
|---|---:|---|
| Series against unpatched | 1.090 | 1.081–1.098 |
| Series with #325 against the series | 0.990 | 0.985–0.995 |
| The same binary under two names | 1.000 | 0.985–1.015 |

The last row is the noise. #325 falls inside it, so its 1% is not an improvement.

[The table](../bench/compare/speedometer-baseline.csv) has every suite, and [the rounds](../bench/compare/speedometer-baseline-rounds.csv) have every time. `css2` is the series with #325, and `series2` is the second copy of the series. A suite counts as slower when the low end of its interval is above the difference between the two copies. By that rule 15 suites are slower and none is faster.

## Suites that take at least 10% longer

Each has one profile on the unpatched build and one on the series, sampled every 2 ms. The profiles include some work outside the measured steps. They are leads, and [the next section](#which-patches-cause-it) tests some of them. A change of 40 ms or less is only a few samples.

| Suite | Time | What takes longer |
|---|---:|---|
| `TodoMVC-Backbone-Complex-DOM` | 1.71 | Restyling, 144 to 574 ms. About 185 ms of it compares custom properties in `compute_style_difference`. Inline SVG, 26 to 40 ms. Adding items is the slow step |
| `Charts-observable-plot` | 1.27 | Serialising inline SVG, 34 to 70 ms, and restyling, 8 to 42 ms |
| `TodoMVC-jQuery-Complex-DOM` | 1.19 | Restyling, 160 to 524 ms. Form validity, 536 to 778 ms. Removing nodes, without the validity work it causes, 1,104 to 1,264 ms. Inline SVG, 34 to 46 ms |
| `TodoMVC-Preact-Complex-DOM` | 1.13 | Resolving styles, 66 to 114 ms. Inline SVG, 6 to 48 ms |
| `TodoMVC-WebComponents-Complex-DOM` | 1.13 | Inline SVG, 22 to 48 ms |
| `TodoMVC-Preact` | 1.12 | Too short to tell |
| `TodoMVC-Lit-Complex-DOM` | 1.12 | Inline SVG, 30 to 36 ms |
| `NewsSite-Nuxt` | 1.12 | Starting transitions, 28 to 66 ms. Stacking contexts, 210 to 254 ms |
| `TodoMVC-Svelte-Complex-DOM` | 1.11 | Inline SVG, 24 to 58 ms. Computing styles, 122 to 176 ms |
| `TodoMVC-Angular-Complex-DOM` | 1.11 | Inline SVG, 24 to 42 ms. Computing styles, 92 to 116 ms |

Where to look first:

* **Restyling.** It explains most of the Backbone suite and about a third of the extra time in the jQuery one. Unpatched Servo compares custom properties too, so the question is why more elements get that far.
* **Inline SVG.** Serialising it takes 6 to 42 ms longer in eight of the ten, so it is not a main cause. Stages 352 `svgcsssize`, 597 `svgtimeline`, 603 `svganimatedpaint` and 604 `svgframeclockrunner` change that code or code around it.
* **Form validity.** `update_validity_of_form_owner_and_fieldsets` comes from stage 899, `formvalidity`.

An earlier version of this note gave the unpatched times for inline SVG and form validity as 0 ms, because it looked for single function names. Unpatched Servo does both kinds of work. In the SVG case the compiler had merged the function into its caller. The figures now count all such work in both builds.

## Which patches cause it

A build of stage 1299, `opfssync`, had a temporary switch for each of seven suspects. Nine suites ran for 20 rounds on 23 December 2026. jQuery ran for 10, and the figures below come from 12 more that were run to settle it. Ratios are suite times unless they say otherwise. Differences under about 4% are noise.

| Suite | Series against unpatched | 95% interval | With all seven off, against unpatched |
|---|---:|---|---:|
| `TodoMVC-Backbone-Complex-DOM` | 1.673 | 1.614–1.719 | 1.068 |
| `Charts-observable-plot` | 1.301 | 1.261–1.339 | 1.035 |
| `TodoMVC-Preact-Complex-DOM` | 1.295 | 1.258–1.335 | 1.066 |
| `TodoMVC-jQuery-Complex-DOM` | 1.193 | 1.141–1.252 | 1.050 |
| `TodoMVC-WebComponents-Complex-DOM` | 1.157 | | 1.120 |
| `TodoMVC-Lit-Complex-DOM` | 1.147 | | 1.139 |
| `NewsSite-Nuxt` | 1.124 | | 1.095 |
| `TodoMVC-Angular-Complex-DOM` | 1.113 | | 1.040 |
| `TodoMVC-Svelte-Complex-DOM` | 1.053 | | 1.050 |

| Stage | Result | Time with it off, against the series |
|---|---|---|
| 394 `siblingsubtree` | Confirmed for Backbone and jQuery | Backbone 0.646, about 86% of its slowdown. jQuery 0.896 (0.849–0.942) |
| 349 `svgdisplay` | Confirmed for observable-plot only | 0.800, about 85% of its slowdown. [No fix can save this much](#svgdisplay-has-no-fix), because the switch left out styles that drawing needs |
| 1022 `fontloadevent` | Confirmed for Preact | 0.839, about 70% of its slowdown. The whole run is no shorter (0.987), so it probably moves layout into the timed step |
| 169 `svgstyle` | Confirmed, mainly while loading | Whole run 0.827 to 0.841 in Lit, Svelte, Angular, Preact and WebComponents, 0.949 in Backbone. Suite time changes only in Preact (0.889) and Angular (0.939) |
| 899 `formvalidity` | Confirmed for jQuery | 0.900 (0.854–0.944). It overlaps with 394: the two together save 12%, not 20% |
| 1063 `touchactions` | Small at most | Whole run 0.983 |
| 1137 `motioncoordbox` | No measurable cost | |

* **`siblingsubtree`** restyles every descendant of a sibling when a child is added or removed. The styling is what costs time: leaving out only the forced rebuild of the boxes saves nothing.
* **Not explained:** most of the slowdown in Lit, WebComponents and Nuxt remains with all seven off.
* The times for each round are not saved in this repository.

## `siblinginvalidation`

This [pending patch](../pending/siblinginvalidation/note.md) restyles only the descendants that a sibling change can affect. Stage 1504, `svgcsstransform`, was timed with and without it on 24 December 2026.

| Suite | Rounds | With the patch, against 1504 | 1504 against unpatched | With the patch, against unpatched |
|---|---:|---|---|---|
| `TodoMVC-Backbone-Complex-DOM` | 16 | 0.619 (0.601–0.638) | 1.772 (1.702–1.845) | 1.096 (1.056–1.137) |
| `TodoMVC-jQuery-Complex-DOM` | 16 | 0.934 (0.896–0.973) | 1.205 (1.170–1.245) | 1.126 (1.078–1.174) |
| All 32, geometric mean | 5 | 0.987 (0.978–0.996) | 1.163 (1.149–1.179) | 1.149 (1.141–1.155) |

* **Other suites:** none is measurably slower. In five rounds `Charts-observable-plot` took 1.028 (1.007–1.047) of its time. It and six more suites then ran for 16 rounds. Their ratios were 0.978 to 1.006, and every interval includes 1.
* **The selector:** `.filter-group>div>div>:first-child label` causes the Backbone cost. Removing that rule alone from Speedometer's stylesheet has about the same effect as the patch.
* **What is left:** Backbone still takes about 10% longer than unpatched Servo, and jQuery about 13%. These include `formvalidity` and `svgstyle`, which this patch doesn't touch.
* The machine, build settings and Speedometer version are [the same kind](#how-it-was-measured) as before, in a random browser order each round. [The rounds](../bench/compare/siblinginvalidation) are saved.

## `layoutimageload`

Stage 1532 lays out some documents once more before their `load` event. This moves work out of the timed step of `TodoMVC-Preact-Complex-DOM`, so **the better time of that suite is not a speed-up**. The two Preact suites were timed with and without the patch on 24 December 2026, for 30 rounds. The build was stage 1504 with the 39 patches that later landed as stages 1523 to 1561.

| Suite | Suite time | Whole run | Noise, whole run |
|---|---|---|---|
| `TodoMVC-Preact-Complex-DOM` | 0.833 (0.813–0.853) | 1.015 (1.004–1.027) | 1.009 (0.996–1.021) |
| `TodoMVC-Preact` | 0.993 (0.970–1.016) | 0.997 (0.984–1.011) | 1.015 (0.997–1.034) |

* **Whole run** is the time until the page reports its results. The patch makes it at most slightly longer.
* **Noise** compares two copies of the build without the patch.
* The machine and flags are [the same kind](#how-it-was-measured) as before. The times for each round are not saved, and the other suites weren't timed.

## Four fixes together

Stage 1562, `columnflexswitch`, was timed with and without four pending patches on 24 December 2026: [`linkparse`](../pending/linkparse/note.md), [`sheetorder`](../pending/sheetorder/note.md), [`siblinginvalidation`](../pending/siblinginvalidation/note.md) and [`neverinvalid`](../pending/neverinvalid/note.md). The affected suites ran for 16 rounds and the rest for five.

The first table has the time Speedometer reports. The second has the whole run, from starting the browser to the result, so it includes loading.

| Suite time | 1562 against unpatched | With the fixes, against 1562 | With the fixes, against unpatched |
|---|---|---|---|
| `TodoMVC-Backbone-Complex-DOM` | 1.682 (1.619–1.745) | 0.663 (0.636–0.691) | 1.115 (1.075–1.155) |
| `Charts-observable-plot` | 1.319 (1.298–1.343) | 1.004 (0.981–1.028) | 1.325 (1.294–1.358) |
| `TodoMVC-jQuery-Complex-DOM` | 1.177 (1.142–1.214) | 0.896 (0.854–0.937) | 1.055 (0.998–1.115) |
| `TodoMVC-Svelte-Complex-DOM` | 1.072 (1.028–1.120) | 0.992 (0.959–1.022) | 1.063 (1.026–1.101) |
| `TodoMVC-Angular-Complex-DOM` | 1.054 (1.018–1.090) | 0.994 (0.964–1.024) | 1.048 (1.023–1.075) |
| `TodoMVC-Preact-Complex-DOM` | 1.054 (1.024–1.081) | 0.959 (0.923–0.998) | 1.011 (0.960–1.064) |
| `TodoMVC-WebComponents-Complex-DOM` | 1.045 (1.004–1.088) | 1.031 (0.989–1.082) | 1.078 (1.037–1.117) |
| `TodoMVC-Lit-Complex-DOM` | 1.016 (0.987–1.048) | 1.010 (0.978–1.044) | 1.026 (0.995–1.061) |
| All 32, geometric mean | 1.130 (1.111–1.146) | 0.982 (0.966–0.997) | 1.110 (1.084–1.137) |

| Whole run | 1562 against unpatched | With the fixes, against 1562 | With the fixes, against unpatched |
|---|---|---|---|
| `TodoMVC-Backbone-Complex-DOM` | 1.428 (1.405–1.452) | 0.770 (0.753–0.787) | 1.100 (1.084–1.116) |
| `Charts-observable-plot` | 1.163 (1.128–1.198) | 1.002 (0.983–1.021) | 1.164 (1.126–1.206) |
| `TodoMVC-jQuery-Complex-DOM` | 1.229 (1.194–1.265) | 0.868 (0.835–0.904) | 1.066 (1.015–1.123) |
| `TodoMVC-Svelte-Complex-DOM` | 1.536 (1.512–1.561) | 0.771 (0.758–0.784) | 1.184 (1.163–1.204) |
| `TodoMVC-Angular-Complex-DOM` | 1.294 (1.271–1.320) | 0.851 (0.839–0.863) | 1.101 (1.082–1.120) |
| `TodoMVC-Preact-Complex-DOM` | 1.387 (1.354–1.414) | 0.829 (0.818–0.839) | 1.149 (1.121–1.177) |
| `TodoMVC-WebComponents-Complex-DOM` | 1.602 (1.571–1.635) | 0.859 (0.844–0.875) | 1.377 (1.347–1.404) |
| `TodoMVC-Lit-Complex-DOM` | 1.400 (1.383–1.418) | 0.819 (0.807–0.830) | 1.146 (1.128–1.169) |
| All 32, geometric mean | 1.138 (1.091–1.188) | 0.938 (0.935–0.942) | 1.068 (1.024–1.114) |

* **Against the earlier 1.149:** that was stage 1504 with `siblinginvalidation` alone, in other rounds. Part of the difference comes from `layoutimageload`, stage 1532, which makes Preact's suite time look better by moving a layout to before `load`. It doesn't shorten the whole run. Leaving Preact out gives 1.114 (1.090–1.138) for the other 31.
* **`Editor-CodeMirror`** takes 1.553 (1.480–1.635) of the unpatched time, but unpatched Servo fails in this suite and skips most of the work. [It isn't a slowdown](#editor-codemirror-cant-be-compared). Leaving it out of the same five rounds gives these means for the other 31:

    | 31 suites, without CodeMirror | 1562 against unpatched | With the fixes, against 1562 | With the fixes, against unpatched |
    |---|---|---|---|
    | Suite time | 1.120 (1.104–1.134) | 0.981 (0.964–0.996) | 1.098 (1.072–1.125) |
    | Whole run | 1.137 (1.088–1.189) | 0.938 (0.934–0.942) | 1.066 (1.020–1.115) |
    | Whole run, also without Perf-Dashboard | 1.189 (1.172–1.208) | 0.933 (0.925–0.940) | 1.109 (1.084–1.131) |

* **The means for the whole run are too low.** In two of the five rounds unpatched Servo stalled in `Perf-Dashboard`, for 84 and 163 seconds instead of about four. Its suite times were normal. Leaving out only that suite gives 1.188 (1.172–1.207), 0.933 (0.926–0.940) and 1.109 (1.085–1.133) for the other 31. Use these for the whole run. The stall wasn't traced.

* **`React-Stockcharts-SVG`** takes 2.131 (1.994–2.284). [Panning and zooming](#react-stockcharts-svg) are the slow steps. It is in the figures for all 32, but not in the 31 at the top of this note.
* **WebComponents** still takes 38% longer over the whole run, though only 8% longer in suite time. That is [loading](#webcomponents-loading).
* The method is [the same](#how-it-was-measured), in a random browser order each round. No run failed. [The rounds](../bench/compare/combinedfixes) are saved.

## Three more suites

These were traced on 24 December 2026, on the same machine as the four fixes. Each run started a fresh browser. The ratios are of medians over the iterations of a run, so they don't match the tables above exactly.

### `Editor-CodeMirror` can't be compared

In unpatched Servo, `Range.getClientRects()` on part of a text node returns rectangles of zero width. CodeMirror divides by that width, throws in both timed steps, and never shows the long document. Stage 1321, `rangerects`, fixed the rectangles. The editor now shows 71 lines and 293 elements, as in Chromium.

An override of `getClientRects` in the page confirmed it, in eight runs of 12 iterations each:

| Comparison | Suite time |
|---|---|
| 1562 against unpatched | 1.545 (1.489–1.595) |
| 1562 with zero-width rectangles, which brings the error back, against unpatched | 1.026 (0.995–1.053) |
| 1562 against unpatched with working rectangles, so that both do the work | 0.967 (0.951–0.984) |

No other suite reported an error of its own in unpatched Servo, in one iteration of each.

One difference from Chromium remains. For one unbroken line of text, `getClientRects()` returns a rectangle for each word, where Chromium returns one. CodeMirror reads only the first, and works out a character width of 1.19 pixels instead of 8.

Stage 1588, `rangetextrects`, fixes that. In stage 1605 the line has one rectangle, and the character width is 8 pixels.

### `React-Stockcharts-SVG`

Servo draws an inline SVG by serialising it into an image. Every forced layout after a change serialises the whole chart again, even when a script only wants a measurement and nothing is painted. Unpatched Servo does this only when the `<svg>` element itself or its child list changes, so it never redraws this chart after a pan or a zoom. Stage 351, `svgmutation`, is part of the cause. With that stage's extra invalidation switched off, an iteration serialises 17 times instead of 27 and takes 0.797 (0.788–0.806) of the time. What causes the other repeats wasn't traced.

A trial build kept the serialising until the next rendering update. It cut 27 serialisations in an iteration to 4. Five runs of six iterations gave:

| Comparison | Suite time |
|---|---|
| 1562 against unpatched | 2.393 (2.370–2.418) |
| Trial against 1562 | 0.574 (0.562–0.583) |
| Trial against unpatched | 1.373 (1.350–1.395) |

Some of the last figure is the redrawing that unpatched Servo leaves out. The rest wasn't split up.

Stage 1875, `svgserializelate`, is the patch that came out of the trial. It also serialises 4 times in an iteration. Against stage 1562:

| Suite | Rounds × iterations | Suite time |
|---|---|---|
| `React-Stockcharts-SVG` | 5 × 6 | 0.578 (0.566–0.588) |
| `React-Stockcharts-SVG`, again | 7 × 6 | 0.590 (0.556–0.640) |
| `Charts-observable-plot` | 5 × 5 | 0.992 (0.980–1.003) |
| `TodoMVC-Backbone` | 7 × 5 | 1.008 (0.991–1.025) |
| `TodoMVC-jQuery` | 7 × 2 | 0.978 (0.966–0.990) |

The patch shouldn't affect the two TodoMVC suites, so the jQuery figure is probably noise.

On stage 1605 the gain is the same: 0.580 (0.550–0.609) in five rounds of six iterations.

[`svg-changes.py`](../bench/svg-changes.py) compares inline SVG in two builds after changes from script. It loads named cases and pages of random changes, and compares what script measured and the final pictures. Some seeds, such as 1, 10 and 33, give two different pictures without the patch as well. The script repeats a page that differs and reports those as unstable.

### WebComponents loading

No single stage explains it. In ten runs of eight iterations, the median time from starting to load the page to the end of the last step was:

| Build | Against unpatched |
|---|---|
| 1299 | 1.521 (1.501–1.542) |
| 1299 with the seven suspects off | 1.129 (1.109–1.150) |
| 1562 | 1.612 (1.587–1.634) |
| 1562 with the four fixes | 1.240 (1.219–1.266) |

One profile of each build has the script thread busy for 182 ms while loading in unpatched Servo, and 269 ms in 1562 with the fixes. The difference is spread out: styling 17 ms, stacking contexts 16, serialising SVG about 14, layout 11, the box tree 8, display lists 6, parsing 5 and other work 10.

Two layouts now run just before `load`, for web fonts (1022 `fontloadevent`) and for images (1532 `layoutimageload`). Skipping both gives 0.995 (0.979–1.012) of the whole run, so they only move work. Keeping SVG serialising until the next rendering update gives 0.991 (0.980–1.004).

## Stage 1605 against stage 1522

Stages 1523 to 1605 landed together overnight. Stage 1605, `timerclear`, was timed against stage 1522, `mediarecorder`, on 24 December 2026, with a second copy of 1522 for the noise. Both are on Servo `875075355c13`, the pin before `158dd1a988`. Nothing here was timed on the newer pin.

| 1605 against 1522 | Suite time | Whole run | Noise, suite time | Rounds |
|---|---|---|---|---:|
| All 32, geometric mean | 0.949 (0.945–0.953) | 0.916 (0.910–0.923) | 1.006 (0.997–1.017) | 10 |
| Without `Editor-CodeMirror` and `NewsSite-Nuxt` | 0.947 (0.943–0.950) | 0.906 (0.903–0.910) | 1.002 (0.995–1.011) | 12 |
| `React-Stockcharts-SVG` | 1.127 (1.114–1.145) | 1.115 (1.104–1.128) | 0.987 (0.958–1.004) | 12 |
| `Editor-TipTap` | 1.122 (1.113–1.130) | 1.038 (0.987–1.083) | 0.994 (0.985–1.003) | 12 |
| `NewsSite-Next` | 1.009 (0.999–1.016) | 1.074 (1.055–1.099) | 1.005 (0.992–1.018) | 12 |
| `TodoMVC-Backbone-Complex-DOM` | 0.445 (0.435–0.455) | 0.625 (0.603–0.650) | 1.017 (0.982–1.062) | 12 |
| `TodoMVC-jQuery-Complex-DOM` | 0.864 (0.850–0.879) | 0.842 (0.829–0.857) | 0.992 (0.969–1.016) | 12 |

* **Faster:** all twelve suites with a complex DOM, by 3% to 55% in suite time. [The four fixes](#four-fixes-together) are among these stages.
* **Slower:** `React-Stockcharts-SVG` and `Editor-TipTap`, in all of their timed steps but the first render of the chart. `NewsSite-Next` takes longer only over the whole run.
* **Timeouts:** seven of the 1,152 runs did not finish, all in `Editor-CodeMirror` and `NewsSite-Nuxt`. Five were on stage 1522 and two on 1605. In each, a module script failed to load from the local test server, with `client error (SendRequest)`. They are left out. The noise for all 32 suites has only the seven rounds in which both copies finished every suite.
* **How:** each ratio is against the geometric mean of the two copies of 1522. The six browser orders ran twice each. The first round overlapped other work on the machine, so another in the same order replaced it.
* **Machine:** an Apple M5 Max with macOS 27.0.1, so the times can't be compared with the ones above. The [build settings, Servo flags and Speedometer revision](#how-it-was-measured) are the same as before, except for the [release builds](#release-builds). [The rounds](../bench/compare/stage1605) are saved.

### Release builds

The table above has quick builds, like the rest of this note. The same stages were also built with `--optimized`, Servo's own release settings, and ran for eight rounds. The two slower suites ran for 16 more.

| Release builds, 1605 against 1522 | Suite time | Whole run | Noise, suite time | Rounds |
|---|---|---|---|---:|
| All 32, geometric mean | 0.941 (0.937–0.945) | 0.976 (0.968–0.984) | 1.000 (0.992–1.008) | 6 |
| Without `Editor-CodeMirror` and `NewsSite-Nuxt` | 0.935 (0.931–0.939) | 0.975 (0.968–0.981) | 0.999 (0.994–1.005) | 8 |
| `React-Stockcharts-SVG` | 1.117 (1.111–1.123) | 1.088 (1.080–1.097) | 0.999 (0.995–1.003) | 16 |
| `Editor-TipTap` | 1.140 (1.130–1.151) | 1.150 (1.117–1.193) | 1.001 (0.984–1.017) | 16 |
| `NewsSite-Next` | 1.011 (1.004–1.018) | 1.058 (1.026–1.105) | 1.007 (0.997–1.017) | 8 |

Six runs failed to load a module script and are left out, as above. Two each were on 1522 and 1605, and two on a trial build.

### The two slower suites

Quick builds of the stages in between, ten or twelve rounds each, show where the time changes. The ratios are of suite time.

| Suite | Before | After |
|---|---|---|
| `React-Stockcharts-SVG`, against 1522 | 1524 `attachmentlocal`, 1.002 | 1525 `svgclipshapes`, 1.118 |
| `Editor-TipTap`, against 1522 | 1554 `smallcapssize`, 1.015 | 1555 `fontvariantcaps`, 1.129 |

* **`svgclipshapes`** looks for `clip-path` in the CSS of the whole chart. If any inline style has it, every element without a clip gets a new `style` attribute, each time the chart is serialised. This chart's library sets `clip-path` inline. An inline style only affects its own element, so the others don't need this.
* **`fontvariantcaps`** checks for small capitals once or more for each character, and reads `font-variant-caps` from each font it tries. Before, it read the copy in the font group. Layout threads share the fonts, so they probably contend for that memory.

A trial of both changes on stage 1605, in release builds and 16 rounds:

| Suite | Trial against 1605 | Trial against 1522 |
|---|---|---|
| `React-Stockcharts-SVG` | 0.904 (0.899–0.909) | 1.012 (1.005–1.019) |
| `Editor-TipTap` | 0.896 (0.888–0.906) | 1.026 (1.017–1.036) |

* An earlier trial only left out the lookup of each character's script, which `fontvariantcaps` also added. It still read from the font, and TipTap was no faster (1.002).
* [The trial](../bench/compare/stage1605/trial.patch) is not a stage. Its two changes landed later as [`svgclipinline` and `capsgroupcheck`](#svgclipinline-and-capsgroupcheck).
* The longer whole run of `NewsSite-Next` wasn't traced.

### `svgclipinline` and `capsgroupcheck`

These two stages are the trial's changes, refitted to the end of the series on Servo `158dd1a988`. The new end was timed against the one before it, `hyphensproperty`, on 25 December 2026, with a second copy of `hyphensproperty` for the noise. Both are release builds with the `rtc` WebRTC backend, on the same M5 Max, with nothing else running. The six browser orders ran twice each.

| Suite | Suite time, after against before | Noise | Before | After | Rounds |
|---|---|---|---:|---:|---:|
| `Editor-TipTap` | 0.892 (0.881–0.903) | 0.998 (0.992–1.003) | 96 ms | 86 ms | 12 |
| `React-Stockcharts-SVG` | 0.985 (0.974–0.998) | 1.008 (0.998–1.022) | 69 ms | 68 ms | 12 |

* **TipTap** gains as much as in the trial.
* **The chart** gains about 1.5%, close to the noise, where the trial gained 10%. The chart already takes 69 ms before the change, against 110 ms at stage 1605. Since then `svgserializelate` has stopped layout queries from serializing a changed SVG, which is the work that `svgclipshapes` had made slower. That is the likely reason, but the stages in between weren't timed.
* The other suites weren't timed. [The rounds](../bench/compare/stage2010) are saved.
* On 3,512 pages, one page and one subtest changed, and both vary without the patches. `old-content-captures-clip-path.html` failed 2 of 20 repeats on each build. `at-font-face-font-matching.html` lost one assertion. It passed in 20 repeats of the page alone and in six runs of all the `css-fonts` pages, on both builds. In those six runs another assertion of the page failed once, on the build before.

## `svgdisplay` has no fix

Stage 349 styles every element inside an `<svg>`. The switch above left those styles out, and so did a later timing that took the whole of observable-plot to 0.858. Neither figure can be reached. What was tried:

* **Styling later** only moves the work. Each of the three charts is serialised for drawing once inside the timed steps, and that reads `clip-path`, `transform` and geometry from the style of every descendant.
* **Reusing styles** saves nothing measurable. A trial let an element reuse a finished style when the same rules matched and both parents passed down equal values. It covered 1,874 of the 4,735 elements in an iteration. The whole run was 1.018 (0.994–1.054) over 12 rounds. Most of the rest have their own position or path, so they can't share.
* **Not styling `<title>`**, 947 of the 2,428 elements in the finished charts, made the test page and the suite fail in the trial build. The cause wasn't traced. A `<title>` without a style could also miss changes that affect its siblings.

One idea is untried: skip the styles only while nothing on the page sets a property the serialiser reads. It has to follow stylesheets, inline styles and animations. [SVG hit testing](https://github.com/jonathanKingston/browser-engine-experiments/pull/554) also takes a missing style to mean the element isn't drawn, so a mistake would lose clicks without an error.

## A suite that did not finish

`React-Stockcharts-SVG` finishes in unpatched Servo and in Chromium, and timed out from stage 419 to stage 1300. Stage 419, `svgfactory`, adds `createSVGPoint`. The charting library takes that as a sign that `getScreenCTM` exists too. [`svgctm`](../patches/svgctm.patch), stage 1301, adds it. With it, the suite finished in three out of three runs, in about three seconds each. Stage 1299 timed out after 300 seconds. The suite is left out of the figures above.

## How it was measured

* Ten rounds. Each ran every suite once in each browser, with three iterations and a fresh browser. The browser order changed every round. No run failed.
* Each ratio is the geometric mean of the ten ratios within a round. "Series" is the geometric mean of its two copies. The intervals resample the ten rounds 4,000 times. They cover variation between rounds, and aren't corrected for testing 31 suites.
* An Intel Xeon at 2.10 GHz with four cores and 15 GB of memory, in the cloud, with nothing else running.
* Servo from `replay_servo.py --build`: a release build with `opt-level=1` and 64 codegen units, so times are longer than in a full release build. The pin is `875075355c13`.
* #325 at `1a7ba98c`, before it was rebased.
* Speedometer at `a9ba16a2` and Chromium 159.0.8154.112.
* Servo flags: `--headless --window-size=1024x768 --temporary-storage --enable-experimental-web-platform-features`.

To run one round:

```sh
python3 servo/bench/compare/perfrun.py --jobs servo/bench/compare/jobs-speedometer.json \
    --only '^sp3-(?!React-Stockcharts)' --rounds 1 --out .runs/sp/round1.jsonl \
    --browser unpatched=UNPATCHED --browser series=SERIES --browser series2=SERIES \
    --browser css2=CSS2 --browser chrome=CHROMIUM \
    --browsers series,css2,series2,chrome,unpatched
```

Start the `--browsers` list one place later each round.

Headless Servo paints in software on such a machine. Compare these times with each other, not with scores from other machines.
