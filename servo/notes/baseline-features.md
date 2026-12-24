# Baseline features

**It can be counted from the saved runs, for about three quarters of the features.** Servo with the series passes 410 of the 489 widely available features that have results, and 63 of the 89 newly available ones. No build was needed.

A browser passes a feature here when it passes at least half of the feature's WPT pages.

| Level | Countable | Servo, with the series | Servo, unpatched | Servo nightly | Chrome | Firefox | Safari | Ladybird |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Widely available | 489 | 410 (84%) | 353 (72%) | 356 (73%) | 472 (97%) | 465 (95%) | 451 (92%) | 440 (90%) |
| Newly available | 89 | 63 (71%) | 40 (45%) | 40 (45%) | 84 (94%) | 84 (94%) | 78 (88%) | 68 (76%) |

The series is the full run at `svgimagesize`, stage 1210. "Unpatched" is the local `base` run. The nightly and the other browsers are the public runs in [`browsers.json`](../results/browsers.json).

Passing means that a feature mostly works, not that it is finished. Under a stricter rule every browser's count falls a long way.

## The rule

Every browser's count depends heavily on the share of pages asked for. These are the widely available features, of 489:

| Rule | Servo, with the series | Servo nightly | Chrome | Firefox | Safari |
|---|---:|---:|---:|---:|---:|
| 50% of pages | 410 | 356 | 472 | 465 | 451 |
| 60% of pages | 377 | 303 | 461 | 447 | 428 |
| 75% of pages | 316 | 228 | 431 | 408 | 360 |
| 90% of pages | 215 | 135 | 347 | 306 | 240 |
| 95% of pages | 161 | 102 | 273 | 239 | 172 |
| Every page | 118 | 83 | 201 | 174 | 138 |

And the newly available ones, of 89:

| Rule | Servo, with the series | Servo nightly | Chrome | Firefox | Safari |
|---|---:|---:|---:|---:|---:|
| 50% of pages | 63 | 40 | 84 | 84 | 78 |
| 60% of pages | 60 | 34 | 82 | 82 | 68 |
| 75% of pages | 48 | 22 | 75 | 76 | 59 |
| 90% of pages | 31 | 15 | 56 | 54 | 36 |
| 95% of pages | 27 | 14 | 44 | 41 | 33 |
| Every page | 27 | 14 | 38 | 39 | 31 |

"Every page" doesn't measure support. Chrome ships all of these features, yet passes every page for only 201 of 489. One failing edge case or tentative test is enough to lose a feature.

`web-features` records which browser versions support each feature, so the rule can be checked against that. This covers all 858 features with results, Baseline or not, in Chrome, Firefox and Safari: 2,116 supported pairs of feature and browser, and 458 others.

| Rule | Supported features that pass | Others that pass |
|---|---:|---:|
| 25% of pages | 97% | 21% |
| 40% of pages | 95% | 13% |
| **50% of pages** | **93%** | **10%** |
| 60% of pages | 89% | 8% |
| 75% of pages | 79% | 7% |
| 90% of pages | 58% | 5% |
| Every page | 36% | 4% |

Half separates the two groups best of the shares I tried. A stricter rule rejects many supported features and few of the others. The check has a limit: `web-features` calls a feature unsupported when any part of it is missing, so "others" includes partial support.

A second rule asks only for the pages that Chrome, Firefox and Safari all pass. Servo passes all of those for 197 of 475 widely available features and 35 of 82 newly available ones. The nightly passes 127 and 20. It is a good measure of the work left, but the three browsers score 100% by definition, so it can't stand beside them.

## Features that can't be counted

| Level | Features | Countable | No mapped page | Mapped, but no result | JavaScript, of those not countable |
|---|---:|---:|---:|---:|---:|
| Widely available | 664 | 489 | 170 | 5 | 85 |
| Newly available | 127 | 89 | 36 | 2 | 15 |

- **206 have no mapped page.** 100 are JavaScript features. The inventory has 53,891 test262 URLs, and no `WEB_FEATURES.yml` file maps any of them. Most of the rest are plain HTML elements such as `<article>`, WebGL extensions, WebAssembly and image formats.
- **Seven have only manual tests,** which are not in the inventory: `alerts`, `arianotify`, `input-file-multiple`, `input-file-webkitdirectory`, `page-breaks`, `print-events` and `title-attr`.
- 3,987 of the 60,847 mapped URLs are outside the inventory. All are kinds that the Servo runner doesn't run: 2,012 manual, 1,815 visual and 160 print tests.
- 98 countable features have three pages or fewer, so one page can decide them.
- Three names in WPT are not in `web-features` 3.51.0: `plane-detection`, `viewport` and `web-based-payment-handler`.

Don't read the uncounted features as failures. Servo uses SpiderMonkey, so it probably has most of the JavaScript ones, but this count doesn't show it.

## What Servo fails

`python3 scripts/servo_baseline.py --failing` lists all 105, 79 widely available and 26 newly available. Chrome, Firefox and Safari all pass 61 of them, and all three fail seven: `declarative-shadow-dom`, `dynamic-range`, `forced-colors`, `gamepad`, `screen-orientation`, `two-value-display` and `wasm-mutable-globals`.

- **Largest, by pages:** `view-transitions` (15 of 387), `scroll-driven-animations` (29 of 290), `webrtc` (41 of 266), `scroll-snap` (30 of 187), `webvtt` (42 of 176) and `text-emphasis` (16 of 144).
- **No page passes in 39 features,** among them `mediastream-recording`, `encrypted-media-extensions`, `audio-worklet`, `storage-access`, `device-orientation-events`, `canvas-createconicgradient`, `avif` and `request-video-frame-callback`.

The full run used the dummy media backend, which counts against the media features. It also turned experimental features on, so this is not what a default build supports. Work after stage 1210 is not in it.

The series gains 81 features over the unpatched run and loses one, `print`. I did not look into that one.

## Repeating it

```sh
python3 scripts/servo_baseline.py
```

This reads the newest full run and the reference results, so it follows each full run by itself. `count()` returns the figures for the dashboard.

[`results/baseline.json.xz`](../results/baseline.json.xz) holds each feature's level and pages. Rewrite it when the WPT pin or the reference results change. It needs a full checkout of WPT at the pin, about 1.2 GB, and takes half a minute:

```sh
git init .runs/wpt
git -C .runs/wpt fetch --depth 1 https://github.com/web-platform-tests/wpt c154e12b61df783fb65da501f1b414c4a35db3bb
git -C .runs/wpt checkout FETCH_HEAD
npm pack web-features@3.51.0
tar xzf web-features-3.51.0.tgz
python3 scripts/servo_baseline.py --save .runs/wpt package
```

- **The map** comes from WPT's own code, run on several directories at once. I compared it with `./wpt web-features-manifest`: both give the same pages for all 880 names.
- **The date matters.** Baseline status is taken on the day of the WPT pin, 13 December 2026. `web-features` 3.51.0 is from 17 December, and Safari 27.3 came out in between. That made 24 more features Baseline, which the saved Safari 27.2 run could not pass.

## Not done

- **test262.** 35,153 of its 54,122 script files at the pin have a `features:` tag. Matching those tags to `web-features` names might cover many of the 100 JavaScript features. I did not try it.
- **Assertions.** The reference results keep one pass or fail for each page, so a share of assertions would need the original reports from `storage.googleapis.com`.
- **WPT's published map.** WPT attaches one to its GitHub releases, which this environment can't reach. I built it from the source instead.
- **webstatus.dev.** I did not compare these figures with its scores.
