# Long display lists in shared memory

A small change on a large page still sends the whole display list to the browser's own process, for every frame. This is part of [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139). With 8,000 sections and one text changed per frame, building the list took 31% of the time and handing it over about 33%: the page writes it to a socket in pieces, and the browser reads them.

The pending entry `shareddisplaylists` puts display list data of 4 MiB and more in shared memory. The message then only holds a handle to it. Smaller data goes in the message, as before. It builds on [`sealedmemory`](sealed-shared-memory.md), and on three entries that make [broken data from a page](broken-data-from-pages.md) harmless.

## What it depends on

Nothing is kept from one frame to the next, so there is nothing to invalidate. These have to stay as they were:

| What | How |
|---|---|
| The contents | The browser gets the same bytes. A test sends lists of six sizes, below, at and above the limit. |
| The order of messages | Unchanged: the list still follows its message on the same channel. |
| A list that never arrives | Still an error at the receiver, which logs it and goes on. |
| Pages in the browser's own process | The list moves without a copy, as before. The test checks that. |
| The other place that receives lists, for `foreignObject` in SVG images | It uses the same conversion. |

## A page that has been taken over

- **Changing the list while it is read.** The page can still write to the memory after sending it. So the browser always copies the list first, and WebRender only reads the copy. This is the same on Linux and macOS.
- **Making the memory shorter.** The seal prevents that on Linux. On macOS the browser gets its own copy of the memory, judging from the code. It wasn't tested there.
- **Wrong sizes.** The page sends no size or offset. The size comes from the kernel, and always covers the whole memory. Memory without the seal, or that can't be mapped, counts as empty. So do lists of more than 2 GiB, which would be almost a million bordered paragraphs. The page then isn't painted.
- **Broken lists.** A local build made a page send them. Each was sent in both ways, with the same result:

| List | Result, in shared memory and in a message |
|---|---|
| Empty, or without its spatial tree | The page isn't painted. The browser goes on. |
| Cut in half, or with the second half overwritten | WebRender's thread that builds scenes panics. |
| The page's process ends before it sends the list | The browser logs an error, shows the crash page and goes on. |

So a page can already stop painting in the whole browser by sending a broken list. This entry neither causes nor fixes that.

## Pages that close or crash

[`killed-pages.py`](../bench/killed-pages.py) replaces a frame on another site every 0.7 seconds, while the frame sends lists of 4,000 sections. It also kills the processes of frames at random times. In 75 seconds:

| | Before | After |
|---|---:|---:|
| Processes killed | 58 | 49 |
| Browser still running | yes | yes |
| Shared memory left | 0 MB | 0 MB |
| Most memory of all processes together | 586 MB | 566 MB |
| Open files of the browser at the end | 163 | 158 |

Before has the three entries for broken data. The peak varies from run to run, by up to 28 MB on the same kind of build. The open files grow with each process that ends, before and after. Nobody has looked into that yet.

In 40 seconds of changes on one page, open files and memory stay level.

## Why 4 MiB

The first version used 1 MiB. Total processor time is about even at that size. But a page with 1,000 sections, whose list is about 3 MB, took longer for each frame. Medians over 12 rounds:

| Sections | Before | Limit of 1 MiB | Before/after (95% interval) |
|---:|---:|---:|---|
| 500 | 9.47 ms | 9.04 ms | 1.06 (1.01–1.44) |
| 1,000 | 8.86 ms | 12.1 ms | 0.781 (0.701–0.913) |
| 2,000 | 19 ms | 14.7 ms | 1.25 (1.13–1.36) |

A copy of the old build stayed at 8.93 ms with 1,000 sections. In a message, the browser may start to read while the page still writes, which could explain the difference, but this wasn't traced. On this page, 4 MiB are about 1,430 sections.

## Checks

Before is the series through `blankframecanvas`, or that with `sealedmemory`. The rows that say so ran again on top of the three entries for broken data, and compare with the last of them. The WPT pages are the 14,356 of `css/CSS2`, `css-flexbox`, `css-grid`, `css-tables`, `css-position`, `css-overflow`, `css-contain`, `css-lists`, `cssom-view` and `dom`.

| Check | Limit | Result |
|---|---|---|
| WPT, one process | 4 MiB | Two pages differ once: `scroll-marker-in-display-none-column-crash.html` and `insertBefore-iframe-crash.html`. Both pass in 12 more runs on each build. |
| WPT, one process, on top of the three entries | 4 MiB | Four differ once. They vary on both builds or pass in every one of 12 repeats. |
| WPT, separate processes, on top of the three entries | 4 MiB | Seven differ once. All of them vary on both builds or pass in every repeat. |
| WPT, separate processes | 1 MiB | Five differ once. |
| WPT, separate processes | 1 byte | Three differ once. |
| `servo_fuzz.py --relayout` with separate processes, 3,600 pages from seed 24000 | 4 MiB, 1 MiB | The same five fail as before: `edit-24116`, `canvas-24270`, `layout-24297`, `svg-24329` and `canvas-24396`. `mixed-24085` also ran into the limit of 15 seconds with 4 MiB. It does so now and then on both builds, and passes 10 of 10 times on each with a longer limit, in about 16 seconds. |
| The same, on top of the three entries | 4 MiB | The same five fail. |
| The same, without the three entries | 1 byte | The same five, and `dom-24291` once. It passes 40 more times on each build. |
| WPT for images, canvases, fonts and requests, 4,065 pages with separate processes, on top of the three entries | 4 MiB | Two differ. `at-font-face-font-matching.html` fails 12 of 12 times on each build, and `initial_color_alpha_false.html` passes in every repeat. |
| [`long-display-lists.html`](../bench/long-display-lists.html), seven cases | 4 MiB, and 1 byte | Changed and fresh pages give the same picture as before, with separate processes, with one, and with `--force-ipc`. |
| `webdriver-tabs.py` | 4 MiB | All 52 runs give the expected result. |
| `servo_modes.py` | 4 MiB | 404 pages have no difference between one process and several, in two runs each. |

The pages that differed with separate processes ran 12 more times on each build:

| Page | Fails before | 1 byte | 1 MiB |
|---|---:|---:|---:|
| `inline-block-baseline-with-block-in-inline-001.html` | 10 | 8 | 8 |
| `scroll-marker-in-display-none-column-crash.html` | 4 | 4 | 4 |
| `event-listener-not-fully-active-navigated.html` | 4 | 3 | 5 |
| `caption-orthogonal-margin-in-table-block-axis.html` | 2 | 4 | 3 |
| `moveBefore-range-iframe-crash.html` | 2 | 1 | 5 |
| `scroll-marker-focus-scroll-crash.html` | 0 | 0 | 0 |
| `flexbox-align-self-baseline-horiz-001b.xhtml` | 0 | 0 | 0 |

`moveBefore-range-iframe-crash.html` then ran 36 more times alone, and passed each time on both builds. It and `scroll-marker-in-display-none-column-crash.html` hang depending on [the page before them](broken-data-from-pages.md#checks). In one order that is 10 of 10 times on every build, also before these entries.

**The sandbox can't be tested.** With `--sandbox` no page loads on Linux, before or after. See [site isolation](site-isolation.md).

## Timings

Medians over 12 rounds on a 4-core Linux container, with [`inv-frame.html`](../bench/compare/pages/inv-frame.html). Before has the three entries for broken data. The last column compares the build with `sealedmemory` to a copy of itself, to show what differs by chance. The [results](../bench/compare/shareddisplaylists) have every round.

| Sections | Change in each frame | Before | After | Before/after (95% interval) | Before/copy |
|---:|---|---:|---:|---|---:|
| 100 | Text | 8.73 ms | 9 ms | 0.976 (0.944–0.999) | 0.959 |
| 100 | Color | 8.42 ms | 8.43 ms | 0.996 (0.991–1.01) | 1 |
| 500 | Text | 10.7 ms | 10.5 ms | 1.05 (0.937–1.11) | 1 |
| 500 | Color | 9.12 ms | 9.21 ms | 0.997 (0.98–1.01) | 1.01 |
| 1,000 | Text | 13 ms | 11.8 ms | 1.04 (0.953–1.14) | 1.04 |
| 1,000 | Color | 15.5 ms | 14.9 ms | 1.04 (0.99–1.07) | 1.03 |
| 2,000 | Text | 19.8 ms | 17 ms | 1.18 (1.09–1.27) | 1 |
| 2,000 | Color | 27.8 ms | 26.6 ms | 1.04 (1–1.07) | 1.01 |
| 8,000 | Text | 97.8 ms | 69.7 ms | 1.44 (1.39–1.52) | 0.985 |
| 8,000 | Color | 111 ms | 87.5 ms | 1.27 (1.25–1.28) | 1.01 |

An earlier run, on top of `sealedmemory` alone and on a slower machine, also has 4,000 sections. A change of text took 44.9 ms there instead of 62.5, and one of color 47.8 instead of 82.9.

Text with 100 sections is at 0.976, with an interval that ends at 0.999. The copy is at 0.959 there, and nothing changes for such a list but a comparison, so this should be chance. Memory is within 2%.

Speedometer 3 over five rounds has a geometric mean of 1.00 for before/after across 32 suites, and 1.03 for the copy. Four suites had an interval below 1, so they ran for 24 more rounds. `TodoMVC-Lit` stayed at 0.962 (0.95–0.986), and the others were at 0.976 to 0.99. Three of them ran for another 24 rounds, with two fresh copies of each build:

| Suite | Before/after, both copies together (95% interval) |
|---|---|
| `TodoMVC-Lit` | 0.987 (0.968–1) |
| `Editor-TipTap` | 0.991 (0.955–1.02) |
| `TodoMVC-React-Redux-Complex-DOM` | 1 (0.964–1.03) |

So most of the difference came with the one file of the build, and not with the change. A cost of about 1% can't be ruled out by these runs.

## What is left

Most of the rest of a frame is building the display list and WebRender's scene from scratch. About 9% goes to growing the list's buffer step by step, which [`keptlistbuilder`](kept-display-list-builder.md) avoids for lists of 8 MiB and more.
