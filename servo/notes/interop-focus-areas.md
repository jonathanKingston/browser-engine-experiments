# Interop focus areas and W3C implementation reports

Should the interop reports become another list of work for Servo? Two different things go by that name:

- **The yearly Interop project** picks focus areas and scores browsers on them at wpt.fyi. It is part of the WPT project and is run by people from Apple, Bocoup, Google, Igalia, Microsoft and Mozilla. It is not a W3C project.
- **W3C implementation reports** are what a specification uses to show that its features have implementations.

## Recommendation

**Show the Interop areas on the dashboard as a small table and a filter. Don't build a separate burndown, and don't use the W3C reports as a list of work.**

- Servo is expected to fail 2,021 of the 10,376 Interop tests. 1,729 of those (86%) are already on the dashboard's priority list, the pages that Chrome and Safari both pass.
- Another 155 are passed by two of Chrome, Firefox and Safari, so the dashboard already counts them there. The remaining 137 are passed by one of the three or by none, which makes them weak targets.
- For 2026, 772 tests are left and open pull requests claim 645. A burndown of the other 127 would be short, and 57 of them are WebRTC.
- The areas do add something: a name and a reason for a group of pages. 1,729 of the 6,767 pages left on the priority list are in one.

The dashboard now has this as “Interop focus areas”: a table by area with a filter by year, and a list of the pages left with filters by area, browser support and name. It reads the areas and their tests from `servo/results/interop.json.xz`. Refresh that file when the WPT pin moves and when a new year starts. Claims from open pull requests are only in this note, because the page reads only files in this repository.

## Where the work is

- **Finished or nearly so (2026):** `contrast-color()`, IndexedDB, JSPI for WASM and web compat have nothing left. `attr()`, `shape()` and container style queries have one test each, and dialogs and popovers has two. CSS zoom, fetch, scoped registries and WebTransport have four each.
- **Large, but claimed (2026):** view transitions, scroll-driven animations, custom highlights, anchor positioning and scroll snap. Open pull requests claim 86% to 100% of what is left in each.
- **Large and unclaimed:** layout (176, although 92% of its tests pass), transforms (94), masking (75), Core Web Vitals (64), WebRTC 2026 (57), offscreen canvas (55), WebCodecs (51) and containment (47). Only WebRTC is a 2026 area.
- **Small and unclaimed, with most tests failing:** accessibility (35 of 42), `requestVideoFrameCallback` (6 of 6) and media pseudo-classes (5 of 5).

## The areas

"Servo passes" is the dashboard's estimate, which includes the pending entries on `main`. Those entries gain 11 Interop tests. "Claimed" means that an open pull request measured or listed the page as a gain. "Scored" gives the first and last year that an area counted. An area whose tests all moved into a wider one has no row, so flexbox, grid and subgrid are in Layout. A test can be in several areas, and the totals count it once.

| Focus area | Scored | Tests | No result (not at the pin) | Servo passes | Left | On the priority list | Not on it | Claimed | Unclaimed |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| WebRTC | 2026 | 88 | 0 (0) | 19 | 69 | 61 | 8 | 12 | 57 |
| Custom highlights | 2026 | 104 | 0 (0) | 6 | 98 | 64 | 34 | 84 | 14 |
| View transitions | 2026 | 389 | 0 (0) | 73 | 316 | 311 | 5 | 305 | 11 |
| Navigation API | 2026 | 433 | 0 (0) | 415 | 18 | 16 | 2 | 9 | 9 |
| Scroll-driven animations | 2026 | 146 | 0 (0) | 9 | 137 | 122 | 15 | 129 | 8 |
| Media pseudo-classes | 2026 | 5 | 0 (0) | 0 | 5 | 5 | 0 | 0 | 5 |
| CSS zoom | 2026 | 33 | 0 (0) | 29 | 4 | 4 | 0 | 0 | 4 |
| Fetch uploads and ranges | 2026 | 23 | 0 (0) | 19 | 4 | 2 | 2 | 0 | 4 |
| Scoped custom element registries | 2026 | 29 | 0 (0) | 25 | 4 | 3 | 1 | 0 | 4 |
| WebTransport | 2026 | 58 | 0 (0) | 54 | 4 | 0 | 4 | 0 | 4 |
| CSS anchor positioning | 2025–2026 | 234 | 0 (0) | 155 | 79 | 77 | 2 | 77 | 2 |
| Dialogs and popovers | 2026 | 18 | 0 (0) | 16 | 2 | 0 | 2 | 0 | 2 |
| CSS attr() | 2026 | 19 | 0 (0) | 18 | 1 | 0 | 1 | 0 | 1 |
| CSS shape() | 2026 | 24 | 0 (0) | 23 | 1 | 0 | 1 | 0 | 1 |
| Container style queries | 2026 | 19 | 0 (0) | 18 | 1 | 0 | 1 | 0 | 1 |
| CSS contrast-color() | 2026 | 5 | 0 (0) | 5 | 0 | 0 | 0 | 0 | 0 |
| IndexedDB | 2026 | 24 | 0 (0) | 24 | 0 | 0 | 0 | 0 | 0 |
| JSPI for WASM | 2026 | 6 | 0 (0) | 6 | 0 | 0 | 0 | 0 | 0 |
| Scroll snap | 2026 | 39 | 0 (0) | 10 | 29 | 19 | 10 | 29 | 0 |
| Web compat | 2026 | 9 | 0 (0) | 9 | 0 | 0 | 0 | 0 | 0 |
| Layout | 2024–2025 | 2,252 | 0 (0) | 2,071 | 181 | 131 | 50 | 5 | 176 |
| Core Web Vitals | 2025 | 117 | 0 (0) | 5 | 112 | 108 | 4 | 48 | 64 |
| backdrop-filter | 2025 | 69 | 0 (0) | 44 | 25 | 24 | 1 | 0 | 25 |
| Pointer and mouse events | 2023–2025 | 42 | 0 (0) | 21 | 21 | 18 | 3 | 2 | 19 |
| Writing modes | 2025 | 167 | 0 (0) | 150 | 17 | 17 | 0 | 1 | 16 |
| Storage Access API | 2025 | 22 | 0 (0) | 0 | 22 | 21 | 1 | 7 | 15 |
| Web compat | 2025 | 82 | 0 (0) | 68 | 14 | 13 | 1 | 0 | 14 |
| WebRTC | 2025 | 11 | 0 (0) | 0 | 11 | 8 | 3 | 1 | 10 |
| View Transition API | 2025 | 263 | 1 (1) | 17 | 245 | 240 | 5 | 236 | 9 |
| URLPattern | 2025 | 12 | 0 (0) | 4 | 8 | 8 | 0 | 0 | 8 |
| Navigation API | 2025 | 378 | 0 (0) | 361 | 17 | 14 | 3 | 10 | 7 |
| @scope | 2025 | 29 | 0 (0) | 26 | 3 | 2 | 1 | 0 | 3 |
| text-decoration | 2025 | 16 | 0 (0) | 13 | 3 | 3 | 0 | 0 | 3 |
| <details> element | 2025 | 46 | 0 (0) | 27 | 19 | 19 | 0 | 18 | 1 |
| Modules | 2025 | 30 | 0 (0) | 30 | 0 | 0 | 0 | 0 | 0 |
| Remove mutation events | 2025 | 1 | 0 (0) | 1 | 0 | 0 | 0 | 0 | 0 |
| WebAssembly | 2025 | 12 | 0 (0) | 10 | 2 | 2 | 0 | 2 | 0 |
| scrollend event | 2025 | 28 | 0 (0) | 26 | 2 | 2 | 0 | 2 | 0 |
| Accessibility | 2024 | 42 | 0 (0) | 7 | 35 | 31 | 4 | 0 | 35 |
| Scrollbar Styling | 2024 | 49 | 0 (0) | 22 | 27 | 27 | 0 | 0 | 27 |
| font-size-adjust | 2024 | 25 | 0 (0) | 9 | 16 | 13 | 3 | 0 | 16 |
| URL | 2023–2024 | 25 | 0 (0) | 12 | 13 | 1 | 12 | 0 | 13 |
| Popover | 2024 | 43 | 0 (0) | 36 | 7 | 1 | 6 | 0 | 7 |
| text-wrap: balance | 2024 | 17 | 0 (0) | 10 | 7 | 7 | 0 | 0 | 7 |
| Text Directionality | 2024 | 100 | 0 (0) | 94 | 6 | 6 | 0 | 0 | 6 |
| requestVideoFrameCallback | 2024 | 6 | 0 (0) | 0 | 6 | 6 | 0 | 0 | 6 |
| IndexedDB | 2024 | 192 | 0 (0) | 187 | 5 | 4 | 1 | 0 | 5 |
| @starting-style & transition-behavior | 2024 | 12 | 0 (0) | 8 | 4 | 3 | 1 | 0 | 4 |
| Custom Properties | 2023–2024 | 15 | 0 (0) | 11 | 4 | 0 | 4 | 0 | 4 |
| Relative Color Syntax | 2024 | 20 | 0 (0) | 17 | 3 | 0 | 3 | 0 | 3 |
| CSS Nesting | 2024 | 39 | 0 (0) | 38 | 1 | 1 | 0 | 0 | 1 |
| Declarative Shadow DOM | 2024 | 11 | 0 (0) | 10 | 1 | 0 | 1 | 0 | 1 |
| HTTPS URLs for WebSocket | 2024 | 7 | 0 (0) | 7 | 0 | 0 | 0 | 0 | 0 |
| Transforms | 2021–2023 | 751 | 0 (0) | 657 | 94 | 93 | 1 | 0 | 94 |
| Masking | 2023 | 352 | 0 (0) | 275 | 77 | 51 | 26 | 2 | 75 |
| Offscreen Canvas | 2023 | 1,711 | 0 (0) | 1,656 | 55 | 40 | 15 | 0 | 55 |
| Web Codecs (video) | 2023 | 66 | 0 (0) | 15 | 51 | 35 | 16 | 0 | 51 |
| Containment | 2023 | 474 | 0 (0) | 421 | 53 | 51 | 2 | 6 | 47 |
| Web Components | 2023 | 89 | 0 (0) | 60 | 29 | 27 | 2 | 1 | 28 |
| Forms | 2023 | 230 | 0 (0) | 195 | 35 | 30 | 5 | 8 | 27 |
| Font Feature Detection and Palettes | 2023 | 55 | 0 (0) | 30 | 25 | 23 | 2 | 0 | 25 |
| Motion Path | 2023 | 94 | 0 (0) | 74 | 20 | 18 | 2 | 0 | 20 |
| Border Image | 2023 | 76 | 0 (0) | 59 | 17 | 17 | 0 | 0 | 17 |
| Container Queries | 2023 | 121 | 0 (0) | 106 | 15 | 12 | 3 | 1 | 14 |
| Color Spaces and Functions | 2023 | 210 | 0 (0) | 197 | 13 | 4 | 9 | 0 | 13 |
| Scrolling | 2022–2023 | 109 | 0 (0) | 24 | 85 | 73 | 12 | 76 | 9 |
| Inert | 2023 | 19 | 0 (0) | 13 | 6 | 5 | 1 | 0 | 6 |
| Media Queries 4 | 2023 | 49 | 0 (0) | 44 | 5 | 5 | 0 | 0 | 5 |
| :has() | 2023 | 38 | 0 (0) | 35 | 3 | 3 | 0 | 0 | 3 |
| CSS Math Functions | 2023 | 39 | 0 (0) | 36 | 3 | 0 | 3 | 0 | 3 |
| CSS Pseudo-classes | 2023 | 92 | 0 (0) | 89 | 3 | 3 | 0 | 0 | 3 |
| Web Compat 2023 | 2023 | 88 | 0 (0) | 86 | 2 | 2 | 0 | 1 | 1 |
| Modules | 2023 | 48 | 0 (0) | 48 | 0 | 0 | 0 | 0 | 0 |
| Aspect Ratio | 2021–2022 | 158 | 0 (0) | 123 | 35 | 33 | 2 | 0 | 35 |
| Sticky Positioning | 2021–2022 | 42 | 0 (0) | 28 | 14 | 14 | 0 | 1 | 13 |
| Typography and Encodings | 2022 | 114 | 0 (0) | 102 | 12 | 12 | 0 | 0 | 12 |
| Dialog Element | 2022 | 87 | 0 (0) | 74 | 13 | 11 | 2 | 6 | 7 |
| Web Compat 2022 | 2022 | 7 | 0 (0) | 2 | 5 | 4 | 1 | 1 | 4 |
| Cascade Layers | 2022 | 38 | 0 (0) | 37 | 1 | 1 | 0 | 0 | 1 |
| Viewport Units | 2022 | 7 | 0 (0) | 7 | 0 | 0 | 0 | 0 | 0 |
| **Every area** |  | 10,376 | 1 (1) | 8,354 | 2,021 | 1,729 | 292 | 844 | 1,177 |
| **Interop 2026** |  | 1,705 | 0 (0) | 933 | 772 | 684 | 88 | 645 | 127 |

[Every test left](interop-focus-areas.tsv) has a row with the browsers that pass it, the pull requests that claim it and its areas.

One test has no result: `css/css-view-transitions/finished-promise-defers-cleanup-after-timeout.tentative.html` was added to WPT after the pin.

**Exclusions.** The features left out of [the oldest pages](oldest-platform.md) are left out here too: `unload` handlers, setting `document.domain`, synchronous XHR, XSLT and mutation events. No Interop test that is left depends on one, so nothing was removed. I searched the source of each page left, but not the scripts it loads. Two pages mention `unload` without testing it. "Remove mutation events" has one test, which checks that they are gone, and Servo passes it.

## W3C implementation reports

I read the 433 specifications under `www.w3.org/TR/` in the W3C's list of browser specifications. 164 link to an implementation report or to test results. A specification can link to more than one kind.

| What the link leads to | Specifications | Use as a list of work |
|---|---:|---|
| Live results for a WPT directory on wpt.fyi | 59 | None. It is a directory, and we already have newer results for it. |
| A page that names WPT tests | 14 | Little, see below. |
| Another page: features, documents, other test suites, or an index of results | 79 | None. Many are for data formats that Servo doesn't implement. |
| The old CSS test harness, `test.csswg.org` and similar | 13 | None. The three `test.csswg.org` links I followed redirect to the home page of the CSS wiki. |
| A page that I couldn't open | 5 | Unknown, see below. |

Another 94 mention an implementation report without a link that I recognized. Most are CSS drafts with standard wording.

These are the reports that name tests. Two specifications share the Web Authentication one. "Matched" counts URLs in our inventory with the same file name, so it is approximate. "Left" counts those on the priority list that Servo is expected to fail.

| Report | Date in the report | Matched | Left |
|---|---|---:|---:|
| [CSS Writing Modes 3](https://drafts.csswg.org/css-writing-modes-3/implementation-report-2019-08) | October 2019 | 1,086 | 70 |
| [CSS Color 4](https://drafts.csswg.org/css-color-4/test-coverage) | February 2024 | 299 | 20 |
| [Pointer Events 3](https://w3c.github.io/pointereventswg/implementation-reports/wpt-pointerevents-2026-05-06.html) | May 2026 | 244 | 41 |
| [WebVTT](https://www.w3.org/wiki/TimedText/WebVTT_Implementation_Report) | June 2019 | 218 | 55 |
| [CSS Values 3](https://drafts.csswg.org/css-values-3/implementation-report.html) | April 2021 | 128 | 3 |
| [CSS UI 3](https://drafts.csswg.org/css-ui-3/implementation-report) | October 2017 | 111 | 32 |
| [CSS Containment 1](https://drafts.csswg.org/css-contain-1/implementation-report-2022-09) | September 2022 | 109 | 8 |
| [Geolocation](https://w3c.github.io/geolocation/reports/implementation.html) | February 2026 | 91 | 8 |
| [HTML Ruby](https://w3c.github.io/html-ruby/implementation-report-2026-03) | March 2026, from its address | 90 | 23 |
| [Encrypted Media Extensions](https://w3c.github.io/test-results/encrypted-media/all.html) | April 2017, from its last commit | 85 | 24 |
| [Web Authentication 3 and 4](https://www.w3.org/2026/06/wpt-webauthn-2026-06-26.html) | June 2026 | 70 | 12 |
| [WebRTC amendments](https://www.w3.org/2024/10/webrtc-amendments-interop.html) | October 2024 | 41 | 17 |
| [Payment Request](https://w3c.github.io/test-results/payment-request/all.html) | September 2021, from its last commit | 32 | 14 |

Together they lead to about 318 pages, and all of those are on the priority list by definition. The reports give no result that wpt.fyi doesn't have in a newer form.

`w3c/test-results` is mostly old. 81 of its 85 directories last changed in 2018 or earlier, including DOM (2016) and IndexedDB (2017).

**What they add beyond results.** Some reports explain a failing test, which can save time before working on it. I searched them for test names and only skimmed the rest.

- [CSS Writing Modes 3](https://drafts.csswg.org/css-writing-modes-3/implementation-report-2019-08) groups the tests without two implementations by cause. It also lists tests that aren't required because they depend on less mature specifications, and includes two engines that aren't browsers.
- [CSS UI 3](https://drafts.csswg.org/css-ui-3/implementation-report) separates mandatory tests from optional ones, and explains the optional ones that fail.
- Web Audio 1.0 lists the missing parts of the API by browser. WebAssembly shows which features need a flag.

These explanations are as old as the report, so check them against current results.

**As a ranking.** A report shows that a specification is trying to advance, not that its pages matter more. The status of the specification says the same thing more directly, and every specification has one. If we want to rank by maturity, use that status.

**Read from their source.** Two sites were blocked, but they publish from GitHub:

- **WebAssembly** (three specifications): a table of features by engine, last changed on 21 December 2026. It doesn't mention WPT.
- **Web Audio 1.0:** a report from February 2021. Its detailed results name only two WPT tests, and neither is on the list of priority pages left.

**DOM Parsing** has only a placeholder from 2014, which says that the test suite isn't complete.

**Still not read:**

- XML entity names: the link goes to a W3C member list that needs a login.
- RDF 1.2 Concepts and Semantics, and one of the two reports for content negotiation by profile: the pages don't exist.
- Links to `dev.w3.org` and `w3c-test.org`: the names did not resolve.

## Method and limits

```sh
python3 scripts/servo_interop.py --wpt .runs/wpt origin/BRANCH... > areas.md
python3 scripts/servo_interop.py --pages origin/BRANCH... > servo/notes/interop-focus-areas.tsv
```

Everything was fetched on 23 December 2026. The counts are from 09:50 UTC, and the reports read from source or on a second try came later that day.

| Source | Revision |
|---|---|
| WPT pin, for the results here | `c154e12b61`, 13 December 2026 |
| WPT when the labels were read | `a44356fd50`, 23 December 2026 |
| Labels, from the wpt.fyi metadata API | `web-platform-tests/wpt-metadata` at `0c38bc70aa` |
| Areas, from `interop-data.json` | `web-platform-tests/wpt.fyi` at `bfe1f73c69` |
| Saved W3C results | `w3c/test-results` at `c5a7e69dc2`, 27 September 2024 |
| Open pull requests | 41 |

- **Labels.** All 88 labels in use sit on single test URLs, some with a query, so nothing needs expanding. Every area has tests. Two tests carry a misspelled label, `label:interop-2023-events`. No area uses it, so they aren't counted.
- **Pages, not assertions.** Interop scores average the assertions in each test. This counts whole pages, so the two numbers can't be compared. In the latest stable scores for 2026, from 17 December, Chrome, Firefox and Safari score at least 92.9% in every area.
- **Estimate.** Servo's results come from the last full run on macOS, with later changes added. No test was run for this note.
- **Claims.** Rebasing removed the saved comparison from some branches, so the script uses the last one in their history. That matters for view transitions, scroll snap and scroll-driven animations. Those claims were measured on an older base. An entry that never saved a comparison claims nothing, so claims are a lower bound. #332, for WebRTC, is one of these. The same method finds 1,085 claimed pages on the list in [the oldest pages](oldest-platform.md), which reported 1,067 earlier the same day.
