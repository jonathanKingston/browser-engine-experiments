# Speedometer 3 baseline

Through stage 1143, `querytransition`, the series takes about 9% longer than unpatched Servo on Speedometer 3. The entries of #325 don't slow it down further. 
[Later timings](#which-patches-cause-it) of stage 1299 trace most of the four largest slowdowns to five patches. [Later timings still](#siblinginvalidation) compare stage 1504 with a fix for the largest. [The latest](#four-fixes-together) time four fixes together on stage 1562, where the 32 suites take about 11% longer than unpatched Servo.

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
* **`Editor-CodeMirror` is a newer slowdown.** It takes 1.553 (1.480–1.635) of the unpatched time. It took 0.972 at stage 1143 and about 1.6 at stage 1504, so a stage between those causes it. These patches don't. Nobody has traced it.
* **`React-Stockcharts-SVG`** takes 2.131 (1.994–2.284). Panning and zooming are the slow steps. It is in the figures for all 32, but not in the 31 at the top of this note.
* **WebComponents** still takes 38% longer over the whole run, though only 8% longer in suite time. That is loading, and it isn't explained.
* The method is [the same](#how-it-was-measured), in a random browser order each round. No run failed. [The rounds](../bench/compare/combinedfixes) are saved.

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
